"""2D electrostatic field solver for PCB cross-sections: capacitance matrix per unit length, Z0, effective er, Zdiff.

Finite volumes on a non-uniform rectilinear grid with grid lines on every dielectric and copper boundary. Conductors
are rectangles held at fixed potential; planes are full-width conductor rectangles. Side walls are Neumann; an open
top or bottom is a far conductor at 0 V (distance >= 12 x the trace-to-plane height). L follows from the air-filled
solve (L = mu0 eps0 C0^-1), so the result is quasi-TEM: no loss, no dispersion.

Generalised from the solver in Reports/GO-v3-layout-2026-11-04/power-path-2026-11-06/xtalk.py (uniform grid, one
dielectric, one plane) for the six-layer stack-up (several dielectrics, planes above and below, solder mask)."""
import math

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

EPS0 = 8.854187817e-12
C0 = 299792458.0


def _axis(breaks, fine, coarse, refine_pts=(), growth=0.35):
    """Grid lines through every break point; spacing 'fine' within a few cells of a refine point, growing linearly
    with the distance to it (slope 'growth') up to 'coarse'."""
    breaks = sorted(set(round(b, 7) for b in breaks))
    lines = [breaks[0]]
    for a, b in zip(breaks, breaks[1:]):
        x = a
        while True:
            dmin = min([abs(x - r) for r in refine_pts], default=1e9)
            h = min(coarse, fine + growth * max(0.0, dmin - 3 * fine))
            h = min(h, fine + growth * max(0.0, min(abs(x - a), abs(b - x))))  # also fine next to every break
            if x + 1.5 * h >= b:
                break
            x += h
            lines.append(x)
        lines.append(b)
    return np.array(lines)


def solve(layers, conductors, x_span, fine=0.004, coarse=0.06, top_open=True, bottom_open=False, refine_x=()):
    """layers: list of (y0, y1, er) dielectric slabs, y upwards (anything outside is air).
    conductors: list of (x0, x1, y0, y1, k): k = 0 ground, 1..N signal conductors.
    Returns (C, Ca) in F/m: Maxwell capacitance matrices with dielectric and in air (N x N)."""
    ys = [y for l in layers for y in l[:2]] + [y for c in conductors for y in c[2:4]]
    ylo, yhi = min(ys), max(ys)
    h_ref = max(1e-3, min(abs(c[3] - c[2]) for c in conductors if c[4] == 0) if any(c[4] == 0 for c in conductors) else 0.1)
    span_y = max(1.5, 12 * 0.12)
    if top_open:
        yhi += span_y
    if bottom_open:
        ylo -= span_y
    xb = [-x_span, x_span] + [x for c in conductors for x in c[:2] if -x_span <= x <= x_span]
    xb = [min(max(x, -x_span), x_span) for x in xb]
    yb = [ylo, yhi] + [y for y in ys]
    sig_x = [x for c in conductors if c[4] > 0 for x in c[:2]]
    sig_y = [y for c in conductors if c[4] > 0 for y in c[2:4]]
    X = _axis(xb, fine, coarse, refine_pts=sig_x)
    Y = _axis(yb, fine, coarse, refine_pts=sig_y + [y for l in layers for y in l[:2]])
    nx, ny = len(X), len(Y)
    # permittivity per cell (between lines)
    xc, yc = (X[:-1] + X[1:]) / 2, (Y[:-1] + Y[1:]) / 2
    er_cell = np.ones((ny - 1, nx - 1))
    for y0, y1, er in layers:
        m = (yc > min(y0, y1)) & (yc < max(y0, y1))
        er_cell[m, :] = er
    # conductor label per node: -1 free, k fixed
    lab = -np.ones((ny, nx), int)
    for x0, x1, y0, y1, k in conductors:
        mx = (X >= min(x0, x1) - 1e-9) & (X <= max(x0, x1) + 1e-9)
        my = (Y >= min(y0, y1) - 1e-9) & (Y <= max(y0, y1) + 1e-9)
        lab[np.ix_(my, mx)] = k
    if top_open:
        lab[-1, :] = 0
    if bottom_open:
        lab[0, :] = 0
    nsig = max(c[4] for c in conductors)
    dx, dy = np.diff(X), np.diff(Y)

    def run(er):
        # edge conductances: horizontal edge (j, i)-(j, i+1): flux area = half cells above and below
        e = er
        gh = np.zeros((ny, nx - 1))
        up = np.vstack([e, np.zeros((1, nx - 1))]) * np.r_[dy, 0][:, None] / 2
        dn = np.vstack([np.zeros((1, nx - 1)), e]) * np.r_[0, dy][:, None] / 2
        gh = (up + dn) / dx[None, :]
        gv = np.zeros((ny - 1, nx))
        rt = np.hstack([e, np.zeros((ny - 1, 1))]) * np.r_[dx, 0][None, :] / 2
        lt = np.hstack([np.zeros((ny - 1, 1)), e]) * np.r_[0, dx][None, :] / 2
        gv = (rt + lt) / dy[:, None]
        free = lab < 0
        idx = -np.ones((ny, nx), int)
        idx[free] = np.arange(free.sum())
        N = int(free.sum())
        rows, cols, vals = [], [], []
        diag = np.zeros(N)
        rhs = np.zeros((N, nsig + 1))
        J, I = np.mgrid[0:ny, 0:nx]
        edges = [(J[:, :-1], I[:, :-1], J[:, 1:], I[:, 1:], gh), (J[:-1, :], I[:-1, :], J[1:, :], I[1:, :], gv)]
        for ja, ia, jb, ib, g in edges:
            ja, ia, jb, ib, g = ja.ravel(), ia.ravel(), jb.ravel(), ib.ravel(), g.ravel()
            for (j1, i1, j2, i2) in ((ja, ia, jb, ib), (jb, ib, ja, ia)):
                a = idx[j1, i1]
                b = idx[j2, i2]
                m = a >= 0
                np.add.at(diag, a[m], g[m])
                mm = m & (b >= 0)
                rows.append(a[mm]); cols.append(b[mm]); vals.append(-g[mm])
                mf = m & (b < 0)
                k = lab[j2[mf], i2[mf]]
                np.add.at(rhs, (a[mf], k), g[mf])
        A = sp.csc_matrix((np.concatenate(vals + [diag]), (np.concatenate(rows + [np.arange(N)]), np.concatenate(cols + [np.arange(N)]))), shape=(N, N))
        lu = spl.splu(A)
        C = np.zeros((nsig, nsig))
        for v in range(1, nsig + 1):
            phi = np.zeros((ny, nx))
            phi[free] = lu.solve(rhs[:, v])
            phi[lab == v] = 1.0
            # charge on conductor c = sum of flux leaving its nodes
            for c in range(1, nsig + 1):
                q = 0.0
                for ja, ia, jb, ib, g in edges:
                    pa, pb = phi[ja, ia], phi[jb, ib]
                    la, lb = lab[ja, ia], lab[jb, ib]
                    q += (g * (pa - pb) * ((la == c) & (lb != c))).sum()
                    q += (g * (pb - pa) * ((lb == c) & (la != c))).sum()
                C[c - 1, v - 1] = q
        return C * EPS0          # per metre: grid units cancel in 2D (g ~ length/length)

    return run(er_cell), run(np.ones_like(er_cell))


def line_params(C, Ca):
    """Single conductor: Z0 (ohm), er_eff, delay ps/mm, C pF/mm."""
    c, ca = C[0, 0], Ca[0, 0]
    z0 = 1.0 / (C0 * math.sqrt(c * ca))
    ee = c / ca
    return z0, ee, math.sqrt(ee) / C0 * 1e9, c * 1e9


def pair_params(C, Ca):
    """Two identical conductors: odd/even mode Z, Zdiff = 2 Zodd, Zcomm = Zeven / 2."""
    L = np.linalg.inv(Ca) / C0 ** 2
    co = C[0, 0] - C[0, 1]
    ce = C[0, 0] + C[0, 1]
    lo = L[0, 0] - L[0, 1]
    le = L[0, 0] + L[0, 1]
    zo, ze = math.sqrt(lo / co), math.sqrt(le / ce)
    return dict(zodd=zo, zeven=ze, zdiff=2 * zo, zcomm=ze / 2, k_L=L[0, 1] / L[0, 0], k_C=-C[0, 1] / C[0, 0])


# ---- the board's stack-up ------------------------------------------------------------------------------------------
# y = 0 at the top of In1's copper... built per layer below; thicknesses from the board file (JLC06081H-2116).
T_OUT, T_IN = 0.035, 0.0152
H1, ER1 = 0.1164, 4.16     # F-In1 and In4-B prepreg 2116
H2, ER2 = 0.13, 4.6        # In1-In2 and In3-In4 core
H3, ER3 = 0.2104, 4.4      # In2-In3 prepreg 7628
MASK_T = 0.01              # board file F.Mask / B.Mask thickness


def stack():
    """Copper layer bottoms and tops, y up, B.Cu bottom at 0."""
    y = 0.0
    out = {}
    out["B"] = (y, y + T_OUT); y += T_OUT + H1
    out["4"] = (y, y + T_IN); y += T_IN + H2
    out["3"] = (y, y + T_IN); y += T_IN + H3
    out["2"] = (y, y + T_IN); y += T_IN + H2
    out["1"] = (y, y + T_IN); y += T_IN + H1
    out["F"] = (y, y + T_OUT)
    return out


def dielectrics(er_mask=None):
    s = stack()
    d = [(s["B"][1], s["4"][0], ER1), (s["4"][0], s["4"][1], ER2), (s["4"][1], s["3"][0], ER2), (s["3"][0], s["3"][1], ER3),
         (s["3"][1], s["2"][0], ER3), (s["2"][0], s["2"][1], ER2), (s["2"][1], s["1"][0], ER2), (s["1"][0], s["1"][1], ER1),
         (s["1"][1], s["F"][0], ER1)]
    # copper of inner layers sits in resin: the slab between copper bottoms uses the prepreg/core it is pressed into
    if er_mask:
        d += [(s["F"][0], s["F"][0] + MASK_T, er_mask), (s["B"][1] - MASK_T, s["B"][1], er_mask)]
    return d


def section(layer, widths_gaps, planes, er_mask=None, span=1.6):
    """Cross-section of tracks on 'layer' (F, 3 or B) with plane layers 'planes' (list of layer names) as ground.
    widths_gaps: [w1] or [w1, gap, w2]. Returns (C, Ca)."""
    s = stack()
    y0, y1 = s[layer]
    conds = []
    xs = []
    x = -sum(widths_gaps) / 2
    for i, v in enumerate(widths_gaps):
        if i % 2 == 0:
            xs.append((x, x + v))
        x += v
    for k, (a, b) in enumerate(xs, start=1):
        conds.append((a, b, y0, y1, k))
    for p in planes:
        py0, py1 = s[p]
        conds.append((-span, span, py0, py1, 0))
    diel = dielectrics(er_mask)
    top_open = "F" not in planes and layer != "F" and False
    top_open = not any(s[p][0] > y1 for p in planes)
    bottom_open = not any(s[p][1] < y0 for p in planes)
    if layer == "F" and er_mask:
        # mask over the track too: thin layer above the copper
        diel.append((y1, y1 + MASK_T, er_mask))
    if layer == "B" and er_mask:
        diel.append((y0 - MASK_T, y0, er_mask))
    return solve(diel, conds, span, top_open=top_open, bottom_open=bottom_open)


if __name__ == "__main__":
    # self-test: wide parallel plate, w = 3 mm over h = 0.1164 mm, er 4.16: C ~ eps w / h (+ fringe)
    C, Ca = solve([(0, 0.1164, 4.16)], [(-1.5, 1.5, 0.1164, 0.1514, 1), (-2.5, 2.5, -0.0152, 0.0, 0)], 2.5)
    print("plate: C %.2f pF/mm, eps w/h %.2f pF/mm" % (C[0, 0] * 1e9, EPS0 * 4.16 * 3 / 0.1164 * 1e9))
    for lay, planes in (("F", ["1"]), ("B", ["4"]), ("3", ["2", "4"])):
        for w in (0.15, 0.2, 0.25):
            z, ee, tpd, c = line_params(*section(lay, [w], planes))
            print(f"{lay} w {w}: Z0 {z:5.1f} ohm, er_eff {ee:.2f}, {tpd:.2f} ps/mm, {c:.3f} pF/mm")

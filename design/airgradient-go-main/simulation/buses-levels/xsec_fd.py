"""Capacitance per mm of the board's signal tracks, from a 2-D finite-difference Laplace solve of each cross-section.

Why a solver and not IPC-2141 alone: IPC-2141 microstrip is fitted for 0.1 < w/h < 2 without neighbours; the solve also
gives the stripline layers and the effect of a coplanar pour. Both are printed, so either can be checked against the other.

Stack-up JLC06081H-2116 (requirements.md R-V3-41): F.Cu 0.035 / prepreg 2116 0.1164 / In1 0.0152 / core 0.13 /
In2 0.0152 / prepreg 7628 0.2104 / In3 0.0152 / core 0.13 / In4 0.0152 / prepreg 2116 0.1164 / B.Cu 0.035 mm.
Planes: In1 GND, In2 +3.3V, In3 VDD_SW pour, In4 GND2 (all AC ground for a slow bus).
er: 4.16 (the board's .kicad_pro, as kicad-happy's parasitics.json) to 4.6 (JLCPCB's upper figure for 7628/2116):
the solve runs at both ends. Solder mask (0.015 mm, er 3.8, assumed) is included on the outer layers.

usage: python3 xsec_fd.py [out.json]      (numpy, scipy)
"""
import json, math, sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0 = 8.854e-12
C0 = 299792458.0
DX = 0.005                      # mm, grid step


def build(stack, trace_y, t, w, gap_cop, er_scale):
    """stack: dict with 'slabs': [(y0, y1, er)], 'gnd': [(y0, y1)], 'top': y of the domain top (Neumann),
    optional 'dx' (grid step) and 'width' (domain width), both mm."""
    H = stack["top"]
    dx = stack.get("dx", DX)
    nx = int(round(stack.get("width", 2.4) / dx)) + 1
    ny = int(round(H / dx)) + 1
    xs = (np.arange(nx) - (nx - 1) / 2) * dx
    ys = np.arange(ny) * dx
    er = np.ones(ny)
    for y0, y1, e in stack["slabs"]:
        er[(ys >= y0 - 1e-9) & (ys <= y1 + 1e-9)] = 1 + (e - 1) * er_scale if e > 1 else 1
    fixed = np.full((ny, nx), np.nan)
    for y0, y1 in stack["gnd"]:
        rows = (ys >= y0 - 1e-9) & (ys <= y1 + 1e-9)
        fixed[rows, :] = 0.0
        # a plane row takes the er of the dielectric it faces, so the edge from the plane into the slab is not
        # averaged with vacuum (that biased C low by about 2 %)
        nb = [j for j in (np.nonzero(rows)[0].min() - 1, np.nonzero(rows)[0].max() + 1) if 0 <= j < ny]
        er[rows] = max(er[j] for j in nb) if nb else 1.0
    trow = (ys >= trace_y - 1e-9) & (ys <= trace_y + t + 1e-9)
    tcol = np.abs(xs) <= w / 2 + 1e-9
    fixed[np.ix_(trow, tcol)] = 1.0
    if gap_cop is not None:
        ccol = np.abs(xs) >= w / 2 + gap_cop - 1e-9
        fixed[np.ix_(trow, ccol)] = 0.0
    return xs, ys, er, fixed


def laplace(er, fixed):
    ny, nx = fixed.shape
    E = np.repeat(er[:, None], nx, axis=1)
    idx = -np.ones((ny, nx), dtype=int)
    free = np.isnan(fixed)
    idx[free] = np.arange(free.sum())
    n = free.sum()
    rows, cols, vals = [], [], []
    b = np.zeros(n)
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        jj, ii = np.nonzero(free)
        j2, i2 = jj + dj, ii + di
        ok = (j2 >= 0) & (j2 < ny) & (i2 >= 0) & (i2 < nx)        # outside the box: Neumann (no edge)
        jj, ii, j2, i2 = jj[ok], ii[ok], j2[ok], i2[ok]
        e = 0.5 * (E[jj, ii] + E[j2, i2]) if dj == 0 else 2 * E[jj, ii] * E[j2, i2] / (E[jj, ii] + E[j2, i2])
        p = idx[jj, ii]
        rows.append(p); cols.append(p); vals.append(e)
        nb_free = free[j2, i2]
        rows.append(p[nb_free]); cols.append(idx[j2[nb_free], i2[nb_free]]); vals.append(-e[nb_free])
        np.add.at(b, p[~nb_free], e[~nb_free] * fixed[j2[~nb_free], i2[~nb_free]])
    A = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    phi = fixed.copy()
    phi[free] = spla.spsolve(A, b)
    # energy over every edge of the grid: C' = eps0 * sum(e * dphi^2)  (V = 1, dx = dy)
    Wx = 0.5 * (E[:, 1:] + E[:, :-1]) * (phi[:, 1:] - phi[:, :-1]) ** 2
    Wy = 2 * E[1:, :] * E[:-1, :] / (E[1:, :] + E[:-1, :]) * (phi[1:, :] - phi[:-1, :]) ** 2
    return EPS0 * (Wx.sum() + Wy.sum())


def case(name, er_hi):
    """Returns (stack, trace_y, t) for a layer; y = 0 at the reference plane below (or the lower plane)."""
    m_t, m_er = 0.015, 3.8                       # solder mask, assumed
    if name == "outer":                          # F.Cu over In1 (B.Cu over In4 is the mirror image)
        h = 0.1164
        stack = {"slabs": [(0.0152, 0.0152 + h, er_hi), (0.0152 + h, 0.0152 + h + 0.035 + m_t, m_er)],
                 "gnd": [(0.0, 0.0152)], "top": 0.0152 + h + 0.035 + 0.75}
        return stack, 0.0152 + h, 0.035
    if name == "In3":                            # In4 GND2 0.13 below, In2 +3.3V 0.2104 above
        stack = {"slabs": [(0.0152, 0.0152 + 0.13 + 0.0152 + 0.2104, er_hi)],
                 "gnd": [(0.0, 0.0152), (0.0152 + 0.13 + 0.0152 + 0.2104, 0.0152 + 0.13 + 0.0152 + 0.2104 + 0.0152)],
                 "top": 0.0152 + 0.13 + 0.0152 + 0.2104 + 0.0152}
        return stack, 0.0152 + 0.13, 0.0152
    if name == "In2":                            # In1 GND 0.13 above, In3 pour 0.2104 below
        stack = {"slabs": [(0.0152, 0.0152 + 0.2104 + 0.0152 + 0.13, er_hi)],
                 "gnd": [(0.0, 0.0152), (0.0152 + 0.2104 + 0.0152 + 0.13, 0.0152 + 0.2104 + 0.0152 + 0.13 + 0.0152)],
                 "top": 0.0152 + 0.2104 + 0.0152 + 0.13 + 0.0152}
        return stack, 0.0152 + 0.2104, 0.0152
    if name == "touch":                          # touch pad board: 2 layers, 0.91 mm core er 4.5 (its .kicad_pcb), GND pour
        h, tc = 0.91, 0.035                      # on both sides at 0.25 mm clearance; trace over the far side's pour
        stack = {"slabs": [(tc, tc + h, 4.5 if er_hi < 4.5 else er_hi), (tc + h, tc + h + tc + 0.01, 3.8)],
                 "gnd": [(0.0, tc)], "top": tc + h + tc + 2.0, "dx": 0.01, "width": 8.0}
        return stack, tc + h, tc
    raise KeyError(name)


def run():
    out = {"note": "pF/mm; 'lo' = er 4.16 without coplanar pour, 'hi' = er 4.6 with the pour at 0.25 mm where the layer has one "
                   "(In2 +3.3V, In3 VDD_SW); outer layers have no general pour (board.json zones)", "rows": {}}
    widths = [0.12, 0.15, 0.17, 0.175, 0.2, 0.25]
    for lay in ("outer", "In3", "In2", "touch"):
        for w in (widths if lay != "touch" else [0.25]):
            res = {}
            for tag, er_v, cop in (("lo", 4.16, None), ("hi", 4.6, 0.25 if lay != "outer" else None)):
                if lay == "touch" and tag == "hi":
                    er_v = 4.6
                stack, ty, t = case(lay, er_v)
                xs, ys, er, fixed = build(stack, ty, t, w, cop, 1.0)
                c = laplace(er, fixed)
                xs, ys, er1, fixed1 = build(stack, ty, t, w, cop, 0.0)
                c0 = laplace(np.ones_like(er1), fixed1)
                eeff = c / c0
                z0 = 1 / (C0 * math.sqrt(c * c0))
                res[tag] = {"C_pF_mm": round(c * 1e12 / 1000, 4), "eeff": round(eeff, 3), "Z0": round(z0, 1)}
            out["rows"]["%s|%.3f" % (lay, w)] = res
            print("%-5s w %.3f: lo %.4f pF/mm (Z0 %5.1f, eeff %.2f)  hi %.4f pF/mm (Z0 %5.1f)"
                  % (lay, w, res["lo"]["C_pF_mm"], res["lo"]["Z0"], res["lo"]["eeff"], res["hi"]["C_pF_mm"], res["hi"]["Z0"]))
    # IPC-2141 microstrip for comparison (er 4.16, h 0.1164, t 0.035)
    for w in (0.15, 0.2, 0.25):
        er_ = 4.16; h = 0.1164; t = 0.035
        z = 87 / math.sqrt(er_ + 1.41) * math.log(5.98 * h / (0.8 * w + t))
        eeff = (er_ + 1) / 2 + (er_ - 1) / 2 / math.sqrt(1 + 12 * h / w)
        c = math.sqrt(eeff) / C0 / z * 1e12 / 1000
        out["rows"]["ipc2141_outer|%.3f" % w] = {"C_pF_mm": round(c, 4), "Z0": round(z, 1)}
        print("IPC-2141 outer w %.2f: %.4f pF/mm, Z0 %.1f" % (w, c, z))
    return out


if __name__ == "__main__":
    o = run()
    json.dump(o, open(sys.argv[1] if len(sys.argv) > 1 else "xsec.json", "w"), indent=1)

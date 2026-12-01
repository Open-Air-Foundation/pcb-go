"""Stray capacitance of the 32.768 kHz crystal nets from the routed copper: a 3D finite-volume Laplace solve.

Inputs: the geometry JSON written by xtal_geom.py (F.Cu and In1.Cu copper near Y1, per net).
Model:
  - In1.Cu is a solid ground plane under the whole window (checked: In1 GND covers the window except
    three via antipads more than 1 mm from any crystal copper), taken as 0 V at z = 0.
  - Prepreg 2116 between In1 and F.Cu: 0.1164 mm, er 4.16 (board stackup, JLC06081H-2116).
  - F.Cu copper as zero-thickness sheets at z = 0.1164 mm. Copper of every net other than
    XTAL_32K_P and XTAL_32K_N (GND, signals, module pads) is held at 0 V: each is a ground or a
    driven line at 32 kHz.
  - Solder mask 0.01 mm over all of F.Cu, er 3.3 (KiCad default; the stackup gives no er), then air.
    The crystal's ceramic body, the capacitor bodies and the module above its pads are not modelled.
  - Window edges at 0 V, Neumann at the top of the air box.
Output: capacitance of each crystal net to ground (everything at 0 V) and between the two nets, in pF.

usage: python3 xtal_cap_fd.py GEOM.json OUT.json [--dxy 0.025] [--no-mask] [--validate]
"""
import json, sys, argparse, time
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from matplotlib.path import Path

EPS0 = 8.8541878128e-12
H_PP, ER_PP = 0.1164, 4.16      # mm, F.Cu to In1.Cu prepreg (stackup)
T_MASK, ER_MASK = 0.010, 3.3     # mm (stackup), er (KiCad default)
P, N = '/XTAL_32K_P', '/XTAL_32K_N'


def zgrid(mask=True):
    dz_pp = [H_PP / 5] * 5
    above = ([T_MASK] if mask else [0.01]) + [0.015, 0.02, 0.03, 0.045, 0.07, 0.1, 0.15, 0.22, 0.33, 0.5, 0.75]
    er_above = ([ER_MASK] if mask else [1.0]) + [1.0] * (len(above) - 1)
    dz = np.array(dz_pp + above)
    er = np.array([ER_PP] * 5 + er_above)   # permittivity of each cell layer between node k and k+1
    return dz, er, 5                        # index of the F.Cu node plane


def rasterize(polys, X, Y, dxy, sub=4):
    """A node is copper when at least half of its dual cell (dxy x dxy, sampled sub x sub) is copper:
    the drawn edge then falls on the nearest cell boundary instead of half a cell outside it."""
    cov = np.zeros(X.shape)
    offs = (np.arange(sub) + 0.5) / sub - 0.5
    for ox in offs:
        for oy in offs:
            pts = np.column_stack([(X + ox * dxy).ravel(), (Y + oy * dxy).ravel()])
            hit = np.zeros(X.size, bool)
            for p in polys:
                inside = Path(p['o']).contains_points(pts)
                for h in p['h']:
                    inside &= ~Path(h).contains_points(pts)
                hit |= inside
            cov += hit.reshape(X.shape)
    return cov / sub ** 2 >= 0.5


def solve(fmask_by_net, X, Y, dxy, mask=True, tol=1e-9):
    """fmask_by_net: dict net -> bool array on the F.Cu plane. Returns C matrix (pF) for P and N."""
    dz, er, kF = zgrid(mask)
    ny, nx = X.shape
    nz = len(dz) + 1
    dx = dy = dxy * 1e-3
    dzm = dz * 1e-3
    # dual heights at each node level (for lateral face area) and their mean permittivity
    hz = np.zeros(nz); erz = np.zeros(nz)
    for k in range(nz):
        lo = dzm[k - 1] if k > 0 else 0.0
        hi = dzm[k] if k < nz - 1 else 0.0
        elo = er[k - 1] if k > 0 else 0.0
        ehi = er[k] if k < nz - 1 else 0.0
        hz[k] = (lo + hi) / 2
        erz[k] = (elo * lo + ehi * hi) / (lo + hi)
    idx = np.arange(nx * ny * nz).reshape(nz, ny, nx)
    # Dirichlet: k = 0 (In1 plane), window edges, F.Cu copper. Value: 0 except the driven net.
    fixed = np.zeros((nz, ny, nx), bool)
    fixed[0] = True
    fixed[:, 0, :] = fixed[:, -1, :] = True
    fixed[:, :, 0] = fixed[:, :, -1] = True
    cu_any = np.zeros((ny, nx), bool)
    for n, m in fmask_by_net.items():
        cu_any |= m
    fixed[kF] |= cu_any
    # conductances
    rows, cols, vals = [], [], []
    diag = np.zeros(nx * ny * nz)

    def link(a, b, g):
        # a, b: index arrays of node pairs, g: conductance array (S-like, F/m * m = F)
        nonlocal diag
        np.add.at(diag, a, g); np.add.at(diag, b, g)
        rows.extend([a, b]); cols.extend([b, a]); vals.extend([-g, -g])
    for k in range(nz):
        gx = EPS0 * erz[k] * dy * hz[k] / dx
        a = idx[k, :, :-1].ravel(); b = idx[k, :, 1:].ravel()
        link(a, b, np.full(a.size, gx))
        gy = EPS0 * erz[k] * dx * hz[k] / dy
        a = idx[k, :-1, :].ravel(); b = idx[k, 1:, :].ravel()
        link(a, b, np.full(a.size, gy))
        if k < nz - 1:
            gz = EPS0 * er[k] * dx * dy / dzm[k]
            a = idx[k].ravel(); b = idx[k + 1].ravel()
            link(a, b, np.full(a.size, gz))
    rows = np.concatenate(rows); cols = np.concatenate(cols); vals = np.concatenate(vals)
    nn = nx * ny * nz
    A = sp.csr_matrix((np.concatenate([vals, diag]), (np.concatenate([rows, np.arange(nn)]), np.concatenate([cols, np.arange(nn)]))), shape=(nn, nn))
    free = ~fixed.ravel()
    Aff = A[free][:, free].tocsr()
    Afc = A[free][:, ~free].tocsr()
    Mdiag = Aff.diagonal()
    M = sp.diags(1.0 / Mdiag)
    res = {}
    V_all = {}
    for drive in (P, N):
        V = np.zeros(nn)
        Vf = np.zeros((nz, ny, nx)); Vf[kF][fmask_by_net[drive]] = 1.0
        V = Vf.ravel()
        rhs = -Afc @ V[~free]
        t0 = time.time()
        x, info = spla.cg(Aff, rhs, M=M, rtol=tol, maxiter=20000)
        V[free] = x
        Q = A @ V    # net charge on each node (only meaningful on fixed nodes)
        q = {}
        for n in (P, N):
            sel = np.zeros((nz, ny, nx), bool); sel[kF] = fmask_by_net[n]
            q[n] = Q[sel.ravel()].sum()
        qtot_fixed = Q[~free].sum()
        res[drive] = {'Q_P_pF': q[P] * 1e12, 'Q_N_pF': q[N] * 1e12, 'cg_info': int(info), 'seconds': round(time.time() - t0, 1),
                      'charge_balance_pF': qtot_fixed * 1e12}
        V_all[drive] = V.reshape(nz, ny, nx)[kF + 1]
    Cpp = res[P]['Q_P_pF']; Cnn = res[N]['Q_N_pF']
    Cpn = -(res[P]['Q_N_pF'] + res[N]['Q_P_pF']) / 2
    return {'C_PP_self_pF': Cpp, 'C_NN_self_pF': Cnn, 'C_PN_mutual_pF': Cpn,
            'C_P_to_ground_pF': Cpp - Cpn, 'C_N_to_ground_pF': Cnn - Cpn,
            'solver': res, 'grid': {'dxy_mm': dxy, 'nx': nx, 'ny': ny, 'nz': nz, 'mask': mask}}, V_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('geom'); ap.add_argument('out')
    ap.add_argument('--dxy', type=float, default=0.025)
    ap.add_argument('--no-mask', action='store_true')
    ap.add_argument('--validate', action='store_true', help='also solve a straight 0.2 mm microstrip, two lengths')
    ap.add_argument('--window', default='119.8,117.6,126.8,125.6')
    ap.add_argument('--png', default='')
    a = ap.parse_args()
    g = json.load(open(a.geom))
    x0, y0, x1, y1 = [float(v) for v in a.window.split(',')]
    xs = np.arange(x0, x1 + 1e-9, a.dxy); ys = np.arange(y0, y1 + 1e-9, a.dxy)
    X, Y = np.meshgrid(xs, ys)
    F = g['layers']['F']
    masks = {n: rasterize(ps, X, Y, a.dxy) for n, ps in F.items()}
    other = np.zeros(X.shape, bool)
    for n, m in masks.items():
        if n not in (P, N): other |= m
    fm = {P: masks[P] & ~other, N: masks[N], 'other': other & ~masks[P] & ~masks[N]}
    fm[N] &= ~fm[P]
    out = {'window_mm': [x0, y0, x1, y1], 'copper_area_mm2': {n: float(m.sum() * a.dxy ** 2) for n, m in fm.items()}}
    r, V = solve(fm, X, Y, a.dxy, mask=not a.no_mask)
    out.update(r)
    if a.validate:
        val = {}
        for L in (3.0, 5.0):
            yc, xc = (y0 + y1) / 2 + 0.3 * a.dxy, (x0 + x1) / 2 + 0.3 * a.dxy
            poly = [{'o': [[xc - L / 2, yc - 0.1], [xc + L / 2, yc - 0.1], [xc + L / 2, yc + 0.1], [xc - L / 2, yc + 0.1]], 'h': []}]
            m = rasterize(poly, X, Y, a.dxy)
            rv, _ = solve({P: m, N: np.zeros_like(m), 'other': np.zeros_like(m)}, X, Y, a.dxy, mask=not a.no_mask)
            val[L] = rv['C_PP_self_pF']
        out['validation_microstrip_w0p2'] = {'C_3mm_pF': val[3.0], 'C_5mm_pF': val[5.0], 'C_per_mm_pF': (val[5.0] - val[3.0]) / 2.0}
    json.dump(out, open(a.out, 'w'), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != 'solver'}, indent=1))
    if a.png:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(12, 6))
        for i, dname in enumerate((P, N)):
            im = ax[i].imshow(V[dname], origin='upper', extent=[x0, x1, y1, y0], cmap='viridis')
            for n, col in ((P, 'r'), (N, 'orange'), ('other', 'w')):
                ax[i].contour(X, Y, fm[n].astype(float), levels=[0.5], colors=col, linewidths=0.6)
            ax[i].set_title(f'potential one cell above F.Cu, {dname} at 1 V'); fig.colorbar(im, ax=ax[i], shrink=0.7)
        plt.tight_layout(); plt.savefig(a.png, dpi=110)


if __name__ == '__main__':
    main()

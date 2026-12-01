"""Temperature rise of the board from the heat made in its copper, CHARGE case: a plate model.

usage: python3 pp_heat.py board.json OUT FIGURE.png [H]

The board is one sheet (0.8 mm: the same temperature through its thickness). It conducts sideways through the
copper of all six layers, every net, as that layer is filled there, and loses heat from both faces at H W/(m2 K)
(default 10: free still air, convection plus radiation, an assumption; an enclosure lowers it). Heat: the loss
pp_run.py found in every fill cell, track piece and via barrel of the nets that carry current while the cell charges
at 2 A with everything on. No part's own heat is in it: not the charger's, the coils', the fuses'.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from PIL import Image, ImageDraw

from pp_copper import RHO, THICK

CELL = 0.25                 # mm
FINE = 0.05                 # mm, raster for the copper share
K_CU = 385.0                # W/(m K)
K_FR4 = 0.5                 # W/(m K) along the board, a round figure between 0.3 across and 0.8 along the glass
BOARD = 0.8e-3              # m
# nets of the BATTERY runs that also carry current while charging, and the square of their current then over the
# current of the run: U8's input is 0.83 A at SYS 3.6 V instead of 1.14 A from a 3.0 V cell
ALSO = {"U19 to R32": 0.53, "R32 to U8 VIN": 0.53, "U8 to L2 (L1 pin)": 0.53, "L2 to U8 (L2 pin)": 0.53,
        "+3.3V: U8 to every load": 1.0, "VDD_SW: U25 to the jumpers": 1.0, "Buzzer: U6 to Q4": 1.0}


def main() -> int:
    board = json.loads(Path(sys.argv[1]).read_text())
    data = json.loads(Path(sys.argv[2] + ".json").read_text())
    maps = np.load(sys.argv[2] + ".npz")
    h_air = float(sys.argv[4]) if len(sys.argv) > 4 else 10.0
    xs = [p[0] for e in board["edges"] for p in e]
    ys = [p[1] for e in board["edges"] for p in e]
    x0, y0 = min(xs) - 1, min(ys) - 1
    nx, ny = int((max(xs) + 1 - x0) / CELL) + 1, int((max(ys) + 1 - y0) / CELL) + 1
    ss = round(CELL / FINE)

    def share(draw_fn) -> np.ndarray:
        img = Image.new("L", (nx * ss, ny * ss), 0)
        draw_fn(ImageDraw.Draw(img))
        return np.asarray(img, dtype=np.float32).reshape(ny, ss, nx, ss).mean(axis=(1, 3))

    px = lambda p: ((p[0] - x0) / FINE - 0.5, (p[1] - y0) / FINE - 0.5)

    def outline(d) -> None:
        d.polygon([px(p) for p in board["edges"][0]], fill=1)
        for hole in board["edges"][1:]:
            d.polygon([px(p) for p in hole], fill=0)
    inside = share(outline) >= 0.5

    sheet = np.full((ny, nx), K_FR4 * BOARD)        # W/K of a square of the board
    for layer in "F1234B":
        def copper(d, layer=layer) -> None:
            for z in board["zones"]:
                if not z["rule"]:
                    for part in z["fill"].get(layer, []):
                        d.polygon([px(p) for p in part["o"]], fill=1)
            for t in board["tracks"]:
                if t["layer"] == layer:
                    d.line([px(t["a"]), px(t["b"])], fill=1, width=max(1, round(t["w"] / FINE)))
        sheet += K_CU * THICK[layer] * 1e-3 * share(copper)

    heat = np.zeros((ny, nx))                       # W in each cell
    def add(x, y, watts) -> None:
        i = np.clip(((np.asarray(x) - x0) / CELL).astype(int), 0, nx - 1)
        j = np.clip(((np.asarray(y) - y0) / CELL).astype(int), 0, ny - 1)
        np.add.at(heat, (j, i), watts)
    used = []
    for k, r in enumerate(data["results"]):
        if "(option" in r["label"]:          # a copper check for a part not fitted, not a heat source of the board
            continue
        scale = 1.0 if r["case"] == "CHARGE" else ALSO.get(r["label"])
        if scale is None:
            continue
        before = heat.sum()
        for layer in r["layers"]:
            m = np.array(maps[f"{k}|{layer}|heat"], float)
            mx0, my0, mh = maps[f"{k}|{layer}|at"]
            j, i = np.nonzero(m > 0)
            add(mx0 + (i + 0.5) * mh, my0 + (j + 0.5) * mh, m[j, i] * scale)
        for layer, w, x1, y1, x2, y2, amps in r["tracks"]:
            add((x1 + x2) / 2, (y1 + y2) / 2, scale * amps ** 2 * RHO * math.hypot(x2 - x1, y2 - y1) / (w * THICK[layer]))
        for x, y, _, _, watts in r["all_vias"]:
            add(x, y, scale * watts)
        used.append((r["label"], heat.sum() - before, r["watts"] * scale))
    for label, got, want in used:
        if abs(got - want) > 0.02 * want + 1e-6:
            raise ValueError(f"{label}: {got * 1e3:.2f} mW placed on the plate, {want * 1e3:.2f} mW in the solution")
    heat[~inside] = 0.0

    idx = -np.ones((ny, nx), dtype=np.int64)
    idx[inside] = np.arange(int(inside.sum()))
    rows, cols, vals = [], [], []
    diag = np.full(int(inside.sum()), 2 * h_air * (CELL * 1e-3) ** 2)       # both faces
    for dj, di in ((0, 1), (1, 0)):
        a = inside[:ny - dj, :nx - di] & inside[dj:, di:]
        j, i = np.nonzero(a)
        ga, gb = sheet[j, i], sheet[j + dj, i + di]
        g = 2 * ga * gb / (ga + gb)
        p, q = idx[j, i], idx[j + dj, i + di]
        rows += [p, q]
        cols += [q, p]
        vals += [-g, -g]
        np.add.at(diag, p, g)
        np.add.at(diag, q, g)
    n = len(diag)
    mat = sp.coo_matrix((np.concatenate(vals + [diag]), (np.concatenate(rows + [np.arange(n)]), np.concatenate(cols + [np.arange(n)]))), shape=(n, n)).tocsc()
    rise = np.full((ny, nx), np.nan)
    rise[inside] = spl.spsolve(mat, heat[inside])
    total = heat.sum()
    area = inside.sum() * (CELL * 1e-3) ** 2
    jm, im = np.unravel_index(np.nanargmax(rise), rise.shape)
    print(f"copper loss on the plate {total * 1e3:.0f} mW; board {area * 1e4:.1f} cm2; h {h_air:g} W/m2K a face")
    print(f"rise: mean {np.nanmean(rise):.2f} K (all heat over both faces: {total / (2 * h_air * area):.2f} K), "
          f"highest {np.nanmax(rise):.2f} K at ({x0 + (im + 0.5) * CELL:.1f},{y0 + (jm + 0.5) * CELL:.1f}), lowest {np.nanmin(rise):.2f} K")
    for label, got, _ in sorted(used, key=lambda u: -u[1])[:8]:
        print(f"   {label:34s} {got * 1e3:6.1f} mW")

    fig, axs = plt.subplots(1, 2, figsize=(13.5, 9.2), dpi=150, constrained_layout=True)
    ext = (x0, x0 + nx * CELL, y0 + ny * CELL, y0)
    dens = np.where(inside, heat / CELL ** 2 * 1e3, np.nan)        # mW/mm2
    cm = plt.get_cmap("inferno").copy()
    cm.set_bad("#ffffff")
    im0 = axs[0].imshow(np.ma.masked_invalid(np.maximum(dens, 1e-4)), extent=ext, cmap=cm, norm=matplotlib.colors.LogNorm(vmin=1e-3, vmax=10), interpolation="nearest")
    axs[0].set_title(f"Heat made in the copper, all six layers together: {total * 1e3:.0f} mW", fontsize=10)
    fig.colorbar(im0, ax=axs[0], shrink=0.75, extend="both").set_label("mW/mm²")
    cm2 = plt.get_cmap("turbo").copy()
    cm2.set_bad("#ffffff")
    im1 = axs[1].imshow(np.ma.masked_invalid(rise), extent=ext, cmap=cm2, vmin=0, interpolation="bilinear")
    axs[1].contour(np.linspace(ext[0], ext[1], nx), np.linspace(ext[3], ext[2], ny), np.nan_to_num(rise), levels=np.arange(1, 30, 1), colors="k", linewidths=0.3, alpha=0.5)
    axs[1].plot(x0 + (im + 0.5) * CELL, y0 + (jm + 0.5) * CELL, "k+", ms=10)
    axs[1].annotate(f"{np.nanmax(rise):.1f} K", (x0 + (im + 0.5) * CELL, y0 + (jm + 0.5) * CELL), xytext=(6, -12), textcoords="offset points", fontsize=9)
    axs[1].set_title(f"Temperature rise above the air from that heat alone (plate model, {h_air:g} W/m²K a face): mean {np.nanmean(rise):.1f} K", fontsize=10)
    fig.colorbar(im1, ax=axs[1], shrink=0.75).set_label("K above ambient (lines every 1 K)")
    for ax in axs:
        for e in board["edges"]:
            ax.plot([p[0] for p in e] + [e[0][0]], [p[1] for p in e] + [e[0][1]], color="#444", lw=0.6)
        for f in board["fps"]:
            if f["ref"] in ("U5", "L1", "F1", "USB1", "R8", "Q3", "F2", "Q6", "U8", "U19", "U4", "BT1", "U3"):
                ax.text(*f["at"], f["ref"], fontsize=7, ha="center", va="center", color="#fff" if ax is axs[0] else "#000",
                        bbox=dict(boxstyle="round,pad=0.1", fc="#00000060" if ax is axs[0] else "#ffffff90", ec="none"))
        ax.set_xlim(99.5, 164.5)
        ax.set_ylim(148.5, 57.5)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=7)
    fig.suptitle("GO main board 3.1 (35a7ebf, board 8c3e6696). Charging at 2 A from USB at 2.27 A, everything on: the copper's own heat. No part's heat is in this", fontsize=10.5)
    fig.savefig(sys.argv[3])
    return 0


if __name__ == "__main__":
    sys.exit(main())

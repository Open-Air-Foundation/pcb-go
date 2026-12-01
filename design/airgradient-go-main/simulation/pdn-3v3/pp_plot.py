"""Current-density maps of the power nets from pp_run.py.

usage: python3 pp_plot.py board.json OUT FIGURE.png overview
       python3 pp_plot.py board.json OUT FIGURE.png zoom NAME X0 X1 Y0 Y1 LAYERS [REFS]
Each net is drawn at the case in which it carries the most. Colour is the current density in the copper, A/mm2:
fills by cell, tracks by piece (current over cross-section), vias by barrel.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PatchCollection, PolyCollection
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle

from pp_copper import THICK, barrel_area

LAYER_NAME = {"F": "F.Cu (1 oz)", "1": "In1 GND (0.5 oz)", "2": "In2 PWR (0.5 oz)", "3": "In3 SW (0.5 oz)",
              "4": "In4 GND2 (0.5 oz)", "B": "B.Cu (1 oz)"}
NORM = LogNorm(vmin=0.3, vmax=300)
CMAP = plt.get_cmap("turbo").copy()
CMAP.set_bad((0, 0, 0, 0))
CMAP.set_under("#30123b")


def load(board_path: str, out: str):
    board = json.loads(Path(board_path).read_text())
    data = json.loads(Path(out + ".json").read_text())
    maps = np.load(out + ".npz")
    return board, data, maps


def worst_case(results: list[dict]) -> list[int]:
    """For each net the index of the run in which it carries the most."""
    best: dict[str, int] = {}
    for i, r in enumerate(results):
        if r["net"] not in best or r["amps"] > results[best[r["net"]]]["amps"]:
            best[r["net"]] = i
    return sorted(best.values())


def draw(ax, board: dict, data: dict, maps, layer: str, picks: list[int], xlim, ylim, labels: tuple[str, ...] = (), amps_from: float = 0.0):
    ax.set_facecolor("#ffffff")
    ring = board["edges"][0]
    ax.fill([p[0] for p in ring], [p[1] for p in ring], color="#e9e9e4", zorder=0)
    for hole in board["edges"][1:]:
        ax.fill([p[0] for p in hole], [p[1] for p in hole], color="#ffffff", zorder=0.1)
    for e in board["edges"]:
        ax.plot([p[0] for p in e] + [e[0][0]], [p[1] for p in e] + [e[0][1]], color="#555", lw=0.6, zorder=5)
    im = None
    zoomed = (xlim[1] - xlim[0]) < 40
    for i in picks:
        r = data["results"][i]
        if f"{i}|{layer}" in maps:
            m = np.array(maps[f"{i}|{layer}"], float)
            x0, y0, h = maps[f"{i}|{layer}|at"]
            ny, nx = m.shape
            im = ax.imshow(np.ma.masked_invalid(m), extent=(x0, x0 + nx * h, y0 + ny * h, y0), cmap=CMAP, norm=NORM,
                           interpolation="nearest", zorder=1)
        polys, vals = [], []
        for lay, w, x1, y1, x2, y2, amps in r["tracks"]:
            if lay != layer:
                continue
            dx, dy = x2 - x1, y2 - y1
            n = (dx * dx + dy * dy) ** 0.5
            ox, oy = -dy / n * w / 2, dx / n * w / 2
            ex, ey = dx / n * w / 2, dy / n * w / 2
            polys.append([(x1 - ex + ox, y1 - ey + oy), (x2 + ex + ox, y2 + ey + oy), (x2 + ex - ox, y2 + ey - oy), (x1 - ex - ox, y1 - ey - oy)])
            vals.append(max(amps / (w * THICK[layer]), 1e-3))
        if polys:
            pc = PolyCollection(polys, array=np.array(vals), cmap=CMAP, norm=NORM, edgecolors="none", zorder=2)
            ax.add_collection(pc)
            im = im or pc
        circles, vals = [], []
        for x, y, drill, amps, _ in r["all_vias"]:
            if xlim[0] <= x <= xlim[1] and ylim[0] <= y <= ylim[1]:
                circles.append(Circle((x, y), drill / 2 + 0.05))
                vals.append(max(amps / barrel_area(drill), 1e-3))
                if zoomed and amps >= amps_from:
                    ax.annotate(f"{amps:.2f}", (x, y), fontsize=5.5, ha="center", va="center", color="#000", zorder=8,
                                bbox=dict(boxstyle="round,pad=0.1", fc="#ffffffcc", ec="none"))
        if circles:
            ax.add_collection(PatchCollection(circles, array=np.array(vals), cmap=CMAP, norm=NORM, edgecolors="#000", linewidths=0.3, zorder=3))
    if zoomed:
        side = {"F": "F", "B": "B"}.get(layer)
        for f in board["fps"]:
            x, y = f["at"]
            if not (xlim[0] - 3 <= x <= xlim[1] + 3 and ylim[0] - 3 <= y <= ylim[1] + 3):
                continue
            for p in f["pads"]:
                if layer in p["layers"]:
                    l, t, r_, b = p["box"]
                    ax.plot([l, r_, r_, l, l], [t, t, b, b, t], color="#111", lw=0.45, zorder=6)
            if f["ref"] in labels and (f["side"] == side or side is None):
                ax.text(x, y, f["ref"], fontsize=7, ha="center", va="center", color="#111", zorder=9, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.12", fc="#ffffffb0", ec="none"))
    ax.set_xlim(*xlim)
    ax.set_ylim(ylim[1], ylim[0])
    ax.set_aspect("equal")
    ax.tick_params(labelsize=6)
    return im


def main() -> int:
    board, data, maps = load(sys.argv[1], sys.argv[2])
    picks = worst_case(data["results"])
    mode = sys.argv[4]
    if mode == "overview":
        fig, axs = plt.subplots(2, 3, figsize=(17, 16.5), dpi=100, constrained_layout=True)      # 150 before 3.1: kept under 1 MB
        ims = []
        for ax, layer in zip(axs.ravel(), "F1234B"):
            ims.append(draw(ax, board, data, maps, layer, picks, (99.5, 164.5), (57.5, 148.5)))
            ax.set_title(LAYER_NAME[layer], fontsize=11)
        im = next(i for i in ims if i is not None)
        cb = fig.colorbar(im, ax=axs, shrink=0.6, pad=0.01, extend="both")
        cb.set_label("current density in the copper, A/mm²", fontsize=10)
        fig.suptitle(sys.argv[5] if len(sys.argv) > 5 else "", fontsize=12)
    else:
        x0, x1, y0, y1 = (float(v) for v in sys.argv[6:10])
        layers = sys.argv[10]
        labels = tuple(sys.argv[11].split(",")) if len(sys.argv) > 11 else ()
        floor = float(sys.argv[12]) if len(sys.argv) > 12 else 0.3
        wide = (x1 - x0) / (y1 - y0)
        fig, axs = plt.subplots(1, len(layers), figsize=(5.2 * len(layers) * max(wide, 0.6) + 1.2, 5.6), dpi=170, constrained_layout=True, squeeze=False)
        ims = []
        for ax, layer in zip(axs.ravel(), layers):
            ims.append(draw(ax, board, data, maps, layer, picks, (x0, x1), (y0, y1), labels, floor))
            ax.set_title(LAYER_NAME[layer], fontsize=9)
        im = next(i for i in ims if i is not None)
        cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.01, extend="both")
        cb.set_label("A/mm²", fontsize=8)
        fig.suptitle(sys.argv[5], fontsize=10)
    fig.savefig(sys.argv[3])
    return 0


if __name__ == "__main__":
    sys.exit(main())

import sys, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
d = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[3].split(","))
fig, axs = plt.subplots(1, 3, figsize=(18, 6.5 * (y1 - y0) / (x1 - x0) + 0.8))
for ax, L in zip(axs, ("In1.Cu", "In2.Cu", "In4.Cu")):
    for n, poly in d["fill"][L]: ax.add_patch(Polygon(poly, closed=True, fc="#9ecae1" if n == "GND" else "#fdae6b", ec="#333", lw=0.3, alpha=0.8))
    for ref, n, a, bb, c, e, dr in d["pads"]:
        ax.add_patch(Rectangle((a, bb), c - a, e - bb, fill=False, ec="r" if dr else "#888", lw=0.6)); ax.text((a + c) / 2, (bb + e) / 2, ref, fontsize=6, ha="center")
    for n, x, y, s in d["vias"]: ax.add_patch(plt.Circle((x, y), s / 2, fill=False, ec="k", lw=0.5))
    for nm, ls, poly in d["rules"]:
        ax.add_patch(Polygon(poly, closed=True, fill=False, ec="m", lw=0.8, ls="--")); ax.text(poly[0][0], poly[0][1], nm, fontsize=6, color="m")
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.set_title(L, fontsize=9); ax.grid(True, lw=0.2); ax.tick_params(labelsize=6)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=130)

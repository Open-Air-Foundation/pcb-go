"""Courtyards (F.Cu and B.Cu), pads and local F.Cu pours around a box. usage: KPY cy_map.py BOARD x0,y0,x1,y1 OUT.png HL_REFS"""
import sys, json, subprocess, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2].split(",")); out = sys.argv[3]; hl = sys.argv[4].split(",")
mm = lambda v: v / 1e6
o = {"cy": [], "p": [], "z": [], "v": []}
for f in b.GetFootprints():
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        c = f.GetCourtyard(L)
        for i in range(c.OutlineCount()):
            ol = c.Outline(i); bb = ol.BBox()
            if mm(bb.GetRight()) < x0 or mm(bb.GetLeft()) > x1 or mm(bb.GetBottom()) < y0 or mm(bb.GetTop()) > y1: continue
            o["cy"].append([f.GetReference(), b.GetLayerName(L), [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
    for p in f.Pads():
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not p.IsOnLayer(L): continue
            q = p.GetPosition()
            if not (x0 - 1 < mm(q.x) < x1 + 1 and y0 - 1 < mm(q.y) < y1 + 1): continue
            ol = p.GetEffectivePolygon(L).Outline(0)
            o["p"].append([f.GetReference() + "." + p.GetNumber(), p.GetNetname(), b.GetLayerName(L), [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetZoneName() in ("3.3V", "VDD_SW", "GND-GND", "GND-GND2"): continue
    if not z.IsOnLayer(pcbnew.F_Cu): continue
    ol = z.Outline().Outline(0); bb = ol.BBox()
    if mm(bb.GetRight()) < x0 or mm(bb.GetLeft()) > x1 or mm(bb.GetBottom()) < y0 or mm(bb.GetTop()) > y1: continue
    o["z"].append([z.GetZoneName() or z.GetNetname(), [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
for v in b.GetTracks():
    if v.GetClass() == "PCB_VIA":
        q = v.GetPosition()
        if x0 < mm(q.x) < x1 and y0 < mm(q.y) < y1: o["v"].append([v.GetNetname(), mm(q.x), mm(q.y), mm(v.GetWidth(pcbnew.F_Cu))])
json.dump(o, open(out + ".json", "w"))
py = r'''
import sys, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
d = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[3].split(",")); hl = sys.argv[4].split(",")
fig, axs = plt.subplots(1, 2, figsize=(20, 10 * (y1 - y0) / (x1 - x0) + 0.8))
for ax, L in zip(axs, ("F.Cu", "B.Cu")):
    if L == "F.Cu":
        for n, poly in d["z"]: ax.add_patch(Polygon(poly, closed=True, fc="#f4e3c1", ec="#c96", lw=0.6, ls="--")); ax.text(poly[0][0], poly[0][1], n, fontsize=5, color="#963")
    for ref, l, poly in d["cy"]:
        if l != L: continue
        ax.add_patch(Polygon(poly, closed=True, fill=False, ec="r" if ref in hl else "#3366cc", lw=1.0 if ref in hl else 0.5))
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        if x0 <= cx <= x1 and y0 <= cy <= y1: ax.text(cx, cy, ref, fontsize=6, ha="center", va="center", color="r" if ref in hl else "#3366cc")
    for ref, n, l, poly in d["p"]:
        if l == L: ax.add_patch(Polygon(poly, closed=True, fc="#ddd", ec="#555", lw=0.3))
    for n, x, y, s in d["v"]: ax.add_patch(plt.Circle((x, y), s / 2, fc="#888", ec="k", lw=0.3))
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.set_title(L + " courtyards", fontsize=9); ax.grid(True, lw=0.2)
    ax.set_xticks([x0 + 0.5 * k for k in range(int((x1 - x0) / 0.5) + 1)]); ax.set_yticks([y0 + 0.5 * k for k in range(int((y1 - y0) / 0.5) + 1)]); ax.tick_params(labelsize=5)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=130)
'''
open(out + ".plot.py", "w").write(py)
subprocess.run(["python3", out + ".plot.py", out + ".json", out, sys.argv[2], sys.argv[4]])

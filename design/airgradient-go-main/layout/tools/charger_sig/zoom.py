"""usage: KPY zoom.py BOARD x0,y0,x1,y1 OUT.png NET[,NET] : F.Cu and B.Cu with every track/via labelled by net"""
import sys, json, subprocess, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2].split(",")); out = sys.argv[3]; hl = sys.argv[4].split(",")
mm = lambda v: v / 1e6; inb = lambda x, y: x0 - 0.5 <= x <= x1 + 0.5 and y0 - 0.5 <= y <= y1 + 0.5
o = {"t": [], "v": [], "p": [], "z": []}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        if inb(mm(p.x), mm(p.y)): o["v"].append([t.GetNetname(), mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu))])
    elif t.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
        a, c = t.GetStart(), t.GetEnd()
        if inb(mm(a.x), mm(a.y)) or inb(mm(c.x), mm(c.y)): o["t"].append([t.GetNetname(), b.GetLayerName(t.GetLayer()), mm(a.x), mm(a.y), mm(c.x), mm(c.y), mm(t.GetWidth())])
for p in b.GetPads():
    q = p.GetPosition()
    if not inb(mm(q.x), mm(q.y)): continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if p.IsOnLayer(L):
            s = p.GetEffectivePolygon(L); ol = s.Outline(0)
            o["p"].append([p.GetNetname(), b.GetLayerName(L), p.GetParentFootprint().GetReference() + "." + p.GetNumber(), [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(L) and z.HasFilledPolysForLayer(L):
            f = z.GetFilledPolysList(L)
            for i in range(f.OutlineCount()):
                ol = f.Outline(i); bb = ol.BBox()
                if mm(bb.GetRight()) < x0 or mm(bb.GetLeft()) > x1 or mm(bb.GetBottom()) < y0 or mm(bb.GetTop()) > y1: continue
                o["z"].append([z.GetNetname(), b.GetLayerName(L), [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
json.dump(o, open(out + ".json", "w"))
py = r'''
import sys, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
d = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[3].split(",")); hl = sys.argv[4].split(",")
fig, axs = plt.subplots(1, 2, figsize=(20, 10 * (y1 - y0) / (x1 - x0) + 0.8))
for ax, L in zip(axs, ("F.Cu", "B.Cu")):
    for n, l, poly in d["z"]:
        if l == L: ax.add_patch(Polygon(poly, closed=True, fc="#f4e3c1", ec="#c9a", lw=0.3))
    for n, l, ref, poly in d["p"]:
        if l != L: continue
        ax.add_patch(Polygon(poly, closed=True, fc="#e8a0a0" if n in hl else "#ddd", ec="#555", lw=0.4))
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        if x0 <= cx <= x1 and y0 <= cy <= y1: ax.text(cx, cy, ref + "\n" + n[-10:], fontsize=5, ha="center", va="center")
    for n, l, ax_, ay, bx, by, w in d["t"]:
        if l != L: continue
        ax.plot([ax_, bx], [ay, by], color="#d62728" if n in hl else "#999", lw=w * 72 * 10 / (x1 - x0) * 0.9, solid_capstyle="round", alpha=0.8)
        mx, my = (ax_ + bx) / 2, (ay + by) / 2
        if x0 <= mx <= x1 and y0 <= my <= y1 and ((bx - ax_) ** 2 + (by - ay) ** 2) > 0.3: ax.text(mx, my, n[-8:], fontsize=4, color="b")
    for n, x, y, s in d["v"]:
        ax.add_patch(plt.Circle((x, y), s / 2, fc="#d62728" if n in hl else "#888", ec="k", lw=0.3))
        if x0 <= x <= x1 and y0 <= y <= y1: ax.text(x, y + s / 2 + 0.05, n[-7:], fontsize=4, ha="center", color="darkgreen")
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.set_title(L, fontsize=9); ax.grid(True, lw=0.2)
    ax.set_xticks([x0 + 0.5 * k for k in range(int((x1 - x0) / 0.5) + 1)]); ax.set_yticks([y0 + 0.5 * k for k in range(int((y1 - y0) / 0.5) + 1)]); ax.tick_params(labelsize=5)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=140)
'''
open(out + ".plot.py", "w").write(py)
subprocess.run(["python3", out + ".plot.py", out + ".json", out, sys.argv[2], sys.argv[4]])

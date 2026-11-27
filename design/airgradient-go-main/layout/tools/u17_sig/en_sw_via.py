"""EN_SW out of U17 pin 9 (blocked best path). The /BAT- F.Cu pour by Q6 (108.15-110.7, 99.0-100.55) reaches up to U17's
bottom pad row, so pin 9 has no way out: the pour's top-right corner gives way (x >= 109.4, y < 99.8; it still holds NT1.1,
Q6's BAT- pads and its via at (110.40, 99.90)), and EN_SW drops from the pad centre 0.17 mm, 45 degrees to a 0.3/0.15 via
at (109.75, 99.45). The router takes it on from there. Group 'u17-sig' (dissolved at the end).
usage: KPY en_sw_via.py BOARD"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "angles"))
import pcbnew
import geom
import fix_angles_core as core

path = sys.argv[1]
B = geom.Board(path)
b = B.b
nm = lambda v: int(round(v * 1e6))
g = next((x for x in b.Groups() if x.GetName() == "u17-sig"), None)
if g is None:
    g = pcbnew.PCB_GROUP(b); g.SetName("u17-sig"); b.Add(g)
z = [z for z in b.Zones() if z.GetNetname() == "/BAT-" and z.IsOnLayer(pcbnew.F_Cu) and not z.GetIsRuleArea()]
z = [x for x in z if abs(x.Outline().BBox().GetLeft() / 1e6 - 108.15) < 0.01 and abs(x.Outline().BBox().GetTop() / 1e6 - 99.0) < 0.01]
assert len(z) == 1, "the /BAT- pour by Q6"
o = z[0].Outline(); o.RemoveAllContours(); o.NewOutline()
for x, y in ((108.15, 99.0), (109.4, 99.0), (109.4, 99.8), (110.7, 99.8), (110.7, 100.55), (108.15, 100.55)):
    o.Append(nm(x), nm(y))
p9 = [p for p in b.FindFootprintByReference("U17").Pads() if p.GetNumber() == "9"][0].GetPosition()
c = (p9.x / 1e6, p9.y / 1e6); via = (109.75, 99.45)
j = (c[0], via[1] - (c[0] - via[0]))
B.refresh(); B.nodes()
B.vias_by["/EN_SW"].append((via, 0.15))
cu, hole = B.clearance("/EN_SW", pcbnew.F_Cu, c, j, 0.2)
cu2, hole2 = B.clearance("/EN_SW", pcbnew.F_Cu, j, via, 0.2)
assert min(cu, cu2) >= 0.1 and min(hole, hole2) >= 0.2, ("stub clearance", cu, cu2, hole, hole2)
for a, e in ((c, j), (j, via)):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(nm(a[0]), nm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(e[0]), nm(e[1])))
    t.SetWidth(nm(0.2)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("/EN_SW")); b.Add(t); g.AddItem(t)
v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(nm(via[0]), nm(via[1]))); v.SetWidth(nm(0.3)); v.SetDrill(nm(0.15))
v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet("/EN_SW")); b.Add(v); g.AddItem(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("EN_SW: pad 9 (%.3f, %.3f) -> (%.3f, %.3f) -> via (%.2f, %.2f); /BAT- pour notched; stub clearance %.3f" % (*c, *j, *via, min(cu, cu2)))

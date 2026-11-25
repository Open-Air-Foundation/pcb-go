"""Add every pad on F.Cu and B.Cu (all nets) to the via obstacles of an obst JSON, grown by the via radius and 0.07 mm (0.05 plus the router grid),
so no via lands in or on the edge of a pad.  usage: KPY pad_via_rule.py BOARD obst.json"""
import sys, json
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); d = json.load(open(sys.argv[2]))
g = d["params"]["VIA"] / 2 + 0.07
mm = lambda v: round(v / 1e6, 4)
for p in b.GetPads():
    for L, key in ((pcbnew.F_Cu, "F"), (pcbnew.B_Cu, "B")):
        if p.IsOnLayer(L):
            s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, L, int(g * 1e6), 5000, pcbnew.ERROR_OUTSIDE); s.Fracture()
            for i in range(s.OutlineCount()):
                o = s.Outline(i)
                d["obst"]["via"].setdefault(key, {}).setdefault("_rule", []).append([[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())])
json.dump(d, open(sys.argv[2], "w"))
print("pads added to via obstacles")

"""Dump copper per layer as polygons with nets, holes, edge, rule areas (for the S12_EN router). KiCad python."""
import sys, json, pcbnew
from shapely.geometry import LineString, Point, Polygon, box, mapping
b = pcbnew.LoadBoard(sys.argv[1]); X0, Y0, X1, Y1 = map(float, sys.argv[3].split(','))
mm = lambda v: v / 1e6; area = box(X0 - 1, Y0 - 1, X1 + 1, Y1 + 1)
LN = {pcbnew.F_Cu: "F", pcbnew.In1_Cu: "1", pcbnew.In2_Cu: "2", pcbnew.In3_Cu: "3", pcbnew.In4_Cu: "4", pcbnew.B_Cu: "B"}
out = {"items": [], "holes": [], "edge": [], "rules": [], "box": [X0, Y0, X1, Y1]}
def poly_coords(g):
    gs = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return [list(map(list, p.exterior.coords)) for p in gs]
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        p = Point(mm(t.GetPosition().x), mm(t.GetPosition().y))
        if not area.contains(p): continue
        g = p.buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2, 16)
        for L in LN.values(): out["items"].append({"L": L, "net": n, "p": poly_coords(g), "via": True})
        out["holes"].append({"net": n, "at": [p.x, p.y], "r": mm(t.GetDrillValue()) / 2})
    else:
        if t.GetLayer() not in LN: continue
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); e = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        ls = LineString([a, e]) if a != e else Point(a)
        if not ls.intersects(area): continue
        out["items"].append({"L": LN[t.GetLayer()], "net": n, "p": poly_coords(ls.buffer(mm(t.GetWidth()) / 2, 8))})
for fp in b.GetFootprints():
    for pd in fp.Pads():
        q = Point(mm(pd.GetPosition().x), mm(pd.GetPosition().y))
        if not area.contains(q): continue
        for lay, L in LN.items():
            if not pd.IsOnLayer(lay): continue
            sh = pd.GetEffectivePolygon(lay if lay in (pcbnew.F_Cu, pcbnew.B_Cu) else pcbnew.F_Cu)
            for i in range(sh.OutlineCount()):
                o = sh.Outline(i)
                out["items"].append({"L": L, "net": pd.GetNetname(), "p": [[[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())]],
                                     "pad": f"{fp.GetReference()}.{pd.GetNumber()}"})
        if pd.GetDrillSizeX() > 0:
            out["holes"].append({"net": pd.GetNetname(), "at": [q.x, q.y], "r": mm(pd.GetDrillSizeX()) / 2})
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            out["edge"].append([[mm(d.GetStart().x), mm(d.GetStart().y)], [mm(d.GetEnd().x), mm(d.GetEnd().y)]])
        elif d.GetShape() == pcbnew.SHAPE_T_ARC:
            out["edge"].append([[mm(p.x), mm(p.y)] for p in [d.GetStart(), d.GetArcMid(), d.GetEnd()]])
        elif d.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            c = d.GetCenter(); r = mm(d.GetRadius())
            out["edge"].append(list(map(list, Point(mm(c.x), mm(c.y)).buffer(r, 16).exterior.coords)))
for z in b.Zones():
    if z.GetIsRuleArea():
        o = z.Outline().Outline(0)
        out["rules"].append({"name": z.GetZoneName(), "layers": [LN[l] for l in z.GetLayerSet().CuStack() if l in LN],
                             "no_tracks": z.GetDoNotAllowTracks(), "no_vias": z.GetDoNotAllowVias(),
                             "pts": [[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())]})
json.dump(out, open(sys.argv[2], "w"))
print(len(out["items"]), len(out["holes"]), len(out["edge"]), len(out["rules"]))

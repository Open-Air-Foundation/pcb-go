"""Scratch: placement geometry plus installed copper of a board. usage: <KiCad python> geom.py BOARD out.json"""
import json, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: v / 1e6
def polys(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append([[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())])
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            out.append({"hole": [[mm(hh.CPoint(k).x), mm(hh.CPoint(k).y)] for k in range(hh.PointCount())]})
    return out
fps = []
for f in b.GetFootprints():
    f.BuildCourtyardCaches()
    cy = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    if cy.OutlineCount():
        court = polys(cy)
    else:
        bb = f.GetBoundingBox(False)
        court = [[[mm(bb.GetLeft()), mm(bb.GetTop())], [mm(bb.GetRight()), mm(bb.GetTop())], [mm(bb.GetRight()), mm(bb.GetBottom())], [mm(bb.GetLeft()), mm(bb.GetBottom())]]]
    fps.append({"ref": f.GetReference(), "side": "B" if f.IsFlipped() else "F", "at": [mm(f.GetPosition().x), mm(f.GetPosition().y)],
                "rot": f.GetOrientationDegrees(), "court": court, "has_court": bool(cy.OutlineCount()), "locked": f.IsLocked(),
                "pads": [{"n": p.GetNumber(), "net": p.GetNetname(), "at": [mm(p.GetPosition().x), mm(p.GetPosition().y)],
                          "drill": mm(p.GetDrillSize().x)} for p in f.Pads()]})
outline = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outline, False)
areas = [{"name": z.GetZoneName(), "layers": [b.GetLayerName(l) for l in z.GetLayerSet().Seq()], "poly": polys(z.Outline()),
          "no_fp": z.GetDoNotAllowFootprints()} for z in b.Zones() if z.GetIsRuleArea()]
copper = []                      # F.Cu tracks, every via, F.Cu zones: what a land on the top would sit on
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        r = mm(t.GetWidth(pcbnew.F_Cu)) / 2; x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        copper.append({"kind": "via", "net": t.GetNetname(), "poly": [[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r]]})
    elif t.GetLayer() == pcbnew.F_Cu:
        ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, 5000, pcbnew.ERROR_INSIDE)
        copper += [{"kind": "track", "net": t.GetNetname(), "poly": p} for p in polys(ps)]
for z in b.Zones():
    if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.F_Cu):
        copper += [{"kind": "zone", "net": z.GetNetname(), "poly": p} for p in polys(z.Outline())]
json.dump({"fps": fps, "outline": polys(outline), "areas": areas, "copper": copper}, open(sys.argv[2], "w"))
print("footprints", len(fps), "areas", [a["name"] for a in areas], "copper items", len(copper))

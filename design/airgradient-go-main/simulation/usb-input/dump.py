"""Dump a board's geometry to JSON for drawing and planning. usage: KPY dump.py board.kicad_pcb out.json [--fill]"""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
if "--fill" in sys.argv:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
mm = lambda v: round(v / 1e6, 4)
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
NAME = {pcbnew.F_Cu: "F", pcbnew.In1_Cu: "1", pcbnew.In2_Cu: "2", pcbnew.In3_Cu: "3", pcbnew.In4_Cu: "4", pcbnew.B_Cu: "B"}
def poly_pts(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        out.append([[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())])
    return out
d = {"fps": [], "tracks": [], "vias": [], "zones": [], "edges": []}
ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol, False)
for i in range(ol.OutlineCount()):
    o = ol.Outline(i); d["edges"].append([[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())])
    for h in range(ol.HoleCount(i)):
        o = ol.Hole(i, h); d["edges"].append([[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())])
for f in b.GetFootprints():
    side = "B" if f.IsFlipped() else "F"
    cy = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False, False)
    pads = []
    for p in f.Pads():
        lays = [NAME[l] for l in CU if p.IsOnLayer(l)]
        if not lays and not p.GetDrillSize().x: continue
        lay = pcbnew.B_Cu if (lays == ["B"]) else pcbnew.F_Cu
        sps = pcbnew.SHAPE_POLY_SET()
        try: p.TransformShapeToPolygon(sps, lay, 0, 20000, pcbnew.ERROR_INSIDE)
        except Exception: pass
        pb = p.GetBoundingBox()
        pads.append({"n": p.GetNumber(), "net": p.GetNetname(), "at": [mm(p.GetPosition().x), mm(p.GetPosition().y)], "layers": lays,
                     "box": [mm(pb.GetLeft()), mm(pb.GetTop()), mm(pb.GetRight()), mm(pb.GetBottom())],
                     "poly": poly_pts(sps)[0] if sps.OutlineCount() else [], "drill": mm(p.GetDrillSize().x),
                     "npth": p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH})
    d["fps"].append({"ref": f.GetReference(), "val": f.GetValue(), "side": side, "at": [mm(f.GetPosition().x), mm(f.GetPosition().y)],
                     "rot": round(f.GetOrientationDegrees()) % 360, "dnp": bool(f.IsDNP()), "locked": bool(f.IsLocked()),
                     "box": [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())], "pads": pads,
                     "lib": str(f.GetFPID().GetLibItemName())})
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        d["vias"].append({"net": t.GetNetname(), "at": [mm(t.GetPosition().x), mm(t.GetPosition().y)], "size": mm(t.GetWidth(pcbnew.F_Cu)), "drill": mm(t.GetDrill()),
                          "locked": bool(t.IsLocked()), "free": bool(t.GetIsFree())})
    else:
        d["tracks"].append({"net": t.GetNetname(), "layer": NAME[t.GetLayer()], "a": [mm(t.GetStart().x), mm(t.GetStart().y)], "b": [mm(t.GetEnd().x), mm(t.GetEnd().y)],
                            "w": mm(t.GetWidth()), "locked": bool(t.IsLocked()), "arc": t.GetClass() == "PCB_ARC"})
for z in b.Zones():
    lays = [NAME[l] for l in z.GetLayerSet().Seq() if l in NAME]
    e = {"name": z.GetZoneName(), "net": z.GetNetname(), "layers": lays, "rule": bool(z.GetIsRuleArea()), "prio": z.GetAssignedPriority(),
         "outline": poly_pts(z.Outline()), "clear": (lambda c: mm(c) if isinstance(c, int) else (mm(c.value()) if c.has_value() else None))(z.GetLocalClearance()), "minw": mm(z.GetMinThickness()),
         "conn": int(z.GetPadConnection()), "fill": {}}
    if z.GetIsRuleArea():
        e["no"] = [k for k, v in (("tracks", z.GetDoNotAllowTracks()), ("vias", z.GetDoNotAllowVias()), ("pads", z.GetDoNotAllowPads()),
                                  ("pour", z.GetDoNotAllowZoneFills()), ("footprints", z.GetDoNotAllowFootprints())) if v]
    else:
        for l in z.GetLayerSet().Seq():
            if l in NAME and z.HasFilledPolysForLayer(l):
                fp = z.GetFilledPolysList(l); polys = []
                for i in range(fp.OutlineCount()):
                    o = fp.Outline(i); polys.append({"o": [[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())],
                        "h": [[[mm(fp.Hole(i, h).CPoint(k).x), mm(fp.Hole(i, h).CPoint(k).y)] for k in range(fp.Hole(i, h).PointCount())] for h in range(fp.HoleCount(i))]})
                e["fill"][NAME[l]] = polys
    d["zones"].append(e)
json.dump(d, open(sys.argv[2], "w"))
print("fps", len(d["fps"]), "tracks", len(d["tracks"]), "vias", len(d["vias"]), "zones", len(d["zones"]))

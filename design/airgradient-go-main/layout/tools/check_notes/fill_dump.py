"""usage: KPY fill_dump.py BOARD x0,y0,x1,y1 OUT.json : zone fills on In1/In2/In4 + holes, pads, vias, rule areas in the box"""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2].split(",")); mm = lambda v: v / 1e6
o = {"fill": {}, "pads": [], "vias": [], "rules": []}
for L in ("In1.Cu", "In2.Cu", "In4.Cu"):
    l = b.GetLayerID(L); o["fill"][L] = []
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(l) or not z.HasFilledPolysForLayer(l): continue
        f = z.GetFilledPolysList(l)
        for i in range(f.OutlineCount()):
            ol = f.Outline(i); bb = ol.BBox()
            if mm(bb.GetRight()) < x0 or mm(bb.GetLeft()) > x1 or mm(bb.GetBottom()) < y0 or mm(bb.GetTop()) > y1: continue
            o["fill"][L].append([z.GetNetname(), [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
for p in b.GetPads():
    q = p.GetPosition()
    if x0 - 2 < mm(q.x) < x1 + 2 and y0 - 2 < mm(q.y) < y1 + 2:
        bb = p.GetBoundingBox(); o["pads"].append([p.GetParentFootprint().GetReference() + "." + p.GetNumber(), p.GetNetname(), mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()), mm(p.GetDrillSizeX())])
for v in b.GetTracks():
    if v.GetClass() == "PCB_VIA":
        q = v.GetPosition()
        if x0 - 1 < mm(q.x) < x1 + 1 and y0 - 1 < mm(q.y) < y1 + 1: o["vias"].append([v.GetNetname(), mm(q.x), mm(q.y), mm(v.GetWidth(pcbnew.F_Cu))])
for z in b.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox()
        if mm(bb.GetRight()) > x0 and mm(bb.GetLeft()) < x1 and mm(bb.GetBottom()) > y0 and mm(bb.GetTop()) < y1:
            ol = z.Outline().Outline(0); o["rules"].append([z.GetZoneName(), [b.GetLayerName(l) for l in z.GetLayerSet().Seq()], [[mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)] for k in range(ol.PointCount())]])
json.dump(o, open(sys.argv[3], "w"))

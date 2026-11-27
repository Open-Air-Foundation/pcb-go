"""Checks of the GND step: every pour's pieces and fill against the start board, new vias against pads and inner power strips.
usage: KPY gnd_checks.py START BOARD"""
import sys
import pcbnew
mm = lambda v: round(v / 1e6, 3)
PLANES = {"3.3V", "VDD_SW", "GND-GND", "GND-GND2"}
def pieces(path):
    b = pcbnew.LoadBoard(path); out = {}
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        for l in z.GetLayerSet().Seq():
            fp = z.GetFilledPolysList(l)
            out[(z.GetZoneName(), z.GetNetname(), b.GetLayerName(l), round(z.Outline().Area() / 1e12, 1))] = (fp.OutlineCount(), round(fp.Area() / 1e12, 2))
    return b, out
b0, p0 = pieces(sys.argv[1]); b, p1 = pieces(sys.argv[2])
for k in sorted(p0, key=str):
    a, c = p0[k], p1.get(k)
    if c is None or a[0] != c[0] or abs(a[1] - c[1]) > 0.005 * max(a[1], 1):
        print("zone %-14s %-10s %-6s pieces %s -> %s, fill %.2f -> %.2f mm2" % (k[0], k[1], k[2], a[0], c[0] if c else "-", a[1], c[1] if c else 0))
g = next(g for g in b.Groups() if g.GetName() == __import__("os").environ.get("GROUP", "gnd"))
vias = [i for i in g.GetItems() if i.GetClass() == "PCB_VIA"]; trks = [i for i in g.GetItems() if i.GetClass() == "PCB_TRACK"]
print("group: %d vias, %d tracks, %.1f mm of track" % (len(vias), len(trks), sum(t.GetLength() for t in trks) / 1e6))
pads = [(p, L) for p in b.GetPads() for L in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(L) and p.FlashLayer(L)]
inpad, close = [], []
for v in vias:
    vs = pcbnew.SHAPE_POLY_SET(); v.TransformShapeToPolygon(vs, pcbnew.F_Cu, 0, 2000, pcbnew.ERROR_OUTSIDE)
    for p, L in pads:
        if (p.GetPosition() - v.GetPosition()).EuclideanNorm() > 3e6: continue
        a = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(a, L, 50000, 2000, pcbnew.ERROR_OUTSIDE); a.BooleanIntersection(vs)
        if a.OutlineCount():
            a2 = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(a2, L, 0, 2000, pcbnew.ERROR_OUTSIDE); a2.BooleanIntersection(vs)
            tag = "%s.%s(%.1fx%.1f)" % (p.GetParentFootprint().GetReference(), p.GetNumber(), mm(p.GetSize().x), mm(p.GetSize().y))
            (inpad if a2.OutlineCount() else close).append("%s@(%.2f,%.2f)" % (tag, mm(v.GetPosition().x), mm(v.GetPosition().y)))
print("vias touching a pad: %d %s" % (len(inpad), inpad))
print("vias within 0.05 mm of a pad: %d %s" % (len(close), close))
bad = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetZoneName() in PLANES or z.GetNetname() == "GND": continue
    if any(l in (pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu) for l in z.GetLayerSet().Seq()):
        o = pcbnew.SHAPE_POLY_SET(z.Outline()); o.Inflate(350000, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000)
        bad += ["%s@(%.2f,%.2f)" % (z.GetNetname(), mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in vias if o.Contains(v.GetPosition())]
print("vias in an inner power strip: %d %s" % (len(bad), bad))

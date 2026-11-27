"""Plane necks: copper of each zone fill that hangs on the rest by a neck narrower than 2*D mm (deflate by D on the
unfractured fill; a new piece is a region joined only through such a neck). usage: KPY necks.py BOARD [D]"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); D = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
mm = lambda v: v / 1e6
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for L in z.GetLayerSet().Seq():
        if not z.HasFilledPolysForLayer(L): continue
        f = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L)); f.Unfracture(); n0 = f.OutlineCount()
        g = pcbnew.SHAPE_POLY_SET(f)
        try: g.Deflate(int(D * 1e6), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 16)
        except Exception: g.Deflate(int(D * 1e6), 16)
        n1 = g.OutlineCount()
        if n1 > n0:
            pcs = sorted([(g.Outline(i).Area() / 1e12, i) for i in range(n1)])
            print("%-10s %-6s %s pieces %d -> %d" % (z.GetZoneName() or z.GetNetname(), b.GetLayerName(L), z.GetNetname(), n0, n1))
            for a, i in pcs[:n1 - n0]:
                bb = g.Outline(i).BBox(); print("      %.3f mm2 at x %.2f-%.2f y %.2f-%.2f" % (a, mm(bb.GetLeft()), mm(bb.GetRight()), mm(bb.GetTop()), mm(bb.GetBottom())))

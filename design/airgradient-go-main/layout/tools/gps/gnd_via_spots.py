"""Where can a ground via stand beside the GNSS feed? (2026-11-26, after the check found 2 where R-V3-34 counts 6)
usage: KPY gnd_via_spots.py BOARD [D DRILL] [REACH]      default via 0.45/0.20, centre within REACH 1.0 mm of the feed

Scans a 0.025 mm grid round the feed's copper (Net-(AE1-A), /GNSS_T, /GNSS_RF: tracks and pads). A spot is legal when a
via there keeps, on every copper layer, the board's rules as hand.py reads them: 0.1 mm to copper of another net, 0.2 mm
from its ring to another hole and from its hole to other copper, 0.2 mm hole to hole, 0.2 mm to the edge, 2.0 mm to AE1's
pads, and rule 7 (0.05 mm to any pad, or exactly a ground pad's centre). Zones are refilled, so they do not count, but
a spot must lie in the In1 ground fill: a via in the antenna's clear area, where no layer has ground, joins nothing.
Prints each patch of legal spots with its best point (largest spare room) and that point's distance to the feed, and
the centres of ground pads that are legal on their own.
"""
import sys

import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

D = float(sys.argv[2]) if len(sys.argv) > 3 else 0.45
DR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.20
REACH = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
CLR, HOLE_CLR, HOLE_HOLE, EDGE_CLR, AE1_CLR, R7, STEP = 0.1, 0.2, 0.2, 0.2, 2.0, 0.05, 0.025
FEED = ("Net-(AE1-A)", "/GNSS_T", "/GNSS_RF")
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: v / 1e6
LAYERS = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]


def pad_poly(p, layer):
    s = pcbnew.SHAPE_POLY_SET()
    p.TransformShapeToPolygon(s, layer, 0, 5000, pcbnew.ERROR_INSIDE)
    o = s.Outline(0)
    return Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])


other, pads, gnd_pads, holes, feed, ae1 = [], [], [], [], [], []
for t in b.GetTracks():
    q = t.GetStart()
    if t.GetClass() == "PCB_VIA":
        holes.append(Point(mm(q.x), mm(q.y)).buffer(mm(t.GetDrill()) / 2))
        if t.GetNetname() != "GND":
            other.append(Point(mm(q.x), mm(q.y)).buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2))
        continue
    e = t.GetEnd()
    g = LineString([(mm(q.x), mm(q.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)
    if t.GetNetname() in FEED:
        feed.append(g)
    if t.GetNetname() != "GND":
        other.append(g)
for f in b.GetFootprints():
    for p in f.Pads():
        ls = [l for l in LAYERS if p.IsOnLayer(l)]
        q = p.GetPosition()
        if p.GetDrillSize().x > 0:
            holes.append(Point(mm(q.x), mm(q.y)).buffer(mm(p.GetDrillSize().x) / 2))
        if not ls:
            continue
        g = pad_poly(p, ls[0])
        pads.append(g)
        if p.GetNetname() == "GND":
            gnd_pads.append((f.GetReference(), p.GetNumber(), mm(q.x), mm(q.y)))
        else:
            other.append(g)
        if p.GetNetname() in FEED:
            feed.append(g)
        if f.GetReference() == "AE1":
            ae1.append(g)
edge = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE":
        s, e = d.GetStart(), d.GetEnd()
        edge.append(LineString([(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]))
gnd1 = []
for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(pcbnew.In1_Cu):
        ps = z.GetFilledPolysList(pcbnew.In1_Cu)
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            hs = [[(mm(ps.Hole(i, h).CPoint(k).x), mm(ps.Hole(i, h).CPoint(k).y)) for k in range(ps.Hole(i, h).PointCount())]
                  for h in range(ps.HoleCount(i))]
            gnd1.append(Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())], hs).buffer(0))
gnd1_u = unary_union(gnd1)
feed_u = unary_union(feed)
x0, y0, x1, y1 = feed_u.buffer(REACH + 0.6).bounds
box = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
clip = lambda gs: unary_union([g for g in gs if g.intersects(box)])
# every layer at once: a through via meets them all, and the planes are refilled
other_u, pads_u, holes_u, edge_u, ae1_u = clip(other), clip(pads), clip(holes), clip(edge), unary_union(ae1)


def room(x, y):
    """Spare room of a via at (x, y): the smallest margin over all rules; negative when it breaks one."""
    pt = Point(x, y)
    m = [other_u.distance(pt) - D / 2 - CLR, other_u.distance(pt) - DR / 2 - HOLE_CLR,
         holes_u.distance(pt) - max(D / 2 + HOLE_CLR, DR / 2 + HOLE_HOLE), ae1_u.distance(pt) - D / 2 - AE1_CLR,
         pads_u.distance(pt) - D / 2 - R7]
    if not edge_u.is_empty:
        m.append(edge_u.distance(pt) - D / 2 - EDGE_CLR)
    return min(m)


legal = {}
nx, ny = int((x1 - x0) / STEP) + 1, int((y1 - y0) / STEP) + 1
for i in range(nx):
    for j in range(ny):
        x, y = x0 + i * STEP, y0 + j * STEP
        if feed_u.distance(Point(x, y)) <= REACH and gnd1_u.contains(Point(x, y)):
            r = room(x, y)
            if r >= 0:
                legal[(i, j)] = (r, x, y)
seen, patches = set(), []
for k in legal:
    if k in seen:
        continue
    stack, comp = [k], []
    seen.add(k)
    while stack:
        c = stack.pop()
        comp.append(c)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if n in legal and n not in seen:
                seen.add(n)
                stack.append(n)
    patches.append(comp)
print("via %.2f/%.2f, centre within %.1f mm of the feed: %d legal grid points in %d patches" % (D, DR, REACH, len(legal), len(patches)))
for comp in sorted(patches, key=lambda c: -len(c)):
    r, x, y = max(legal[c] for c in comp)
    xs, ys = [legal[c][1] for c in comp], [legal[c][2] for c in comp]
    print("  %4d points  x %.2f-%.2f  y %.2f-%.2f  best (%.3f, %.3f) room %.3f, %.2f mm from the feed"
          % (len(comp), min(xs), max(xs), min(ys), max(ys), x, y, r, feed_u.distance(Point(x, y))))
print("ground pad centres within reach (rule 7 allows the centre):")
for ref, num, x, y in gnd_pads:
    pt = Point(x, y)
    if feed_u.distance(pt) <= REACH:
        m = min(other_u.distance(pt) - D / 2 - CLR, other_u.distance(pt) - DR / 2 - HOLE_CLR,
                holes_u.distance(pt) - max(D / 2 + HOLE_CLR, DR / 2 + HOLE_HOLE))
        print("  %s.%s (%.3f, %.3f) room %.3f%s, %.2f mm from the feed" % (ref, num, x, y, m, "" if m >= 0 else " (blocked)", feed_u.distance(pt)))

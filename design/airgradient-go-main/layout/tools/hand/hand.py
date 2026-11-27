"""Hand routing on the GO main board: one JSON says what to take out and what to draw; check it, then apply it.

usage: KPY hand.py check BOARD PLAN.json [PLAN2.json ...]   clearances of the plan's new copper, nothing written
       KPY hand.py apply BOARD PLAN.json [PLAN2.json ...]   take out, draw, refill the zones, save BOARD in place

PLAN.json:
  {"remove": [{"t": "T", "net": N, "layer": "B.Cu", "a": [x, y], "b": [x, y]}, {"t": "V", "net": N, "at": [x, y]}],
   "tracks": [{"net": N, "layer": "In2.Cu", "w": 0.12, "pts": [[x, y], ...]}],
   "vias":   [{"net": N, "at": [x, y], "d": 0.3, "drill": 0.15}]}
Coordinates in mm. A remove entry matches a piece by net, layer and end points (either order) within 0.002 mm.

The checks (the board's rules, read from its .kicad_pro, not repeated here): copper to copper of another net on the same
layer >= clearance; copper to the hole of another net or an NPTH >= hole clearance; hole to hole >= hole-to-hole; copper
to the board edge >= edge clearance; nothing within 2.0 mm of AE1's pads on any layer (R-V3-31); rule 7: a via comes no
closer than 0.05 mm to a pad unless it stands at the pad's centre (vias are filled and capped). Zones are not obstacles:
they are refilled, so check the pieces of each plane after apply. KiCad DRC stays the final word.
"""
import json, math, sys

import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

CLR, HOLE_CLR, HOLE_HOLE, EDGE_CLR, AE1_CLR, R7 = 0.1, 0.2, 0.2, 0.2, 2.0, 0.05
CU = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))


def load_plans(paths):
    plan = {"remove": [], "tracks": [], "vias": []}
    for p in paths:
        d = json.load(open(p))
        for k in plan:
            plan[k] += d.get(k, [])
    return plan


def same(p, q, tol=0.002):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def find_removals(b, plan):
    hits, missing = [], []
    items = list(b.GetTracks())
    for r in plan["remove"]:
        found = None
        for t in items:
            if t.GetNetname() != r["net"]:
                continue
            if r["t"] == "V" and t.GetClass() == "PCB_VIA":
                if same([mm(t.GetPosition().x), mm(t.GetPosition().y)], r["at"]):
                    found = t
            elif r["t"] == "T" and t.GetClass() != "PCB_VIA" and b.GetLayerID(r["layer"]) == t.GetLayer():
                a, c = [mm(t.GetStart().x), mm(t.GetStart().y)], [mm(t.GetEnd().x), mm(t.GetEnd().y)]
                if (same(a, r["a"]) and same(c, r["b"])) or (same(a, r["b"]) and same(c, r["a"])):
                    found = t
            if found is not None and found not in hits:
                break
            found = None
        (hits.append(found) if found is not None else missing.append(r))
    return hits, missing


def poly_of(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hh = sps.Hole(i, h)
            holes.append([(mm(hh.CPoint(k).x), mm(hh.CPoint(k).y)) for k in range(hh.PointCount())])
        if len(pts) >= 3:
            out.append(Polygon(pts, holes))
    return out


def arc_pts(t, n=24):
    s, m, e = t.GetStart(), t.GetMid(), t.GetEnd()
    (x1, y1), (x2, y2), (x3, y3) = [(mm(p.x), mm(p.y)) for p in (s, m, e)]
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return [(x1, y1), (x3, y3)]
    ux = ((x1 * x1 + y1 * y1) * (y2 - y3) + (x2 * x2 + y2 * y2) * (y3 - y1) + (x3 * x3 + y3 * y3) * (y1 - y2)) / d
    uy = ((x1 * x1 + y1 * y1) * (x3 - x2) + (x2 * x2 + y2 * y2) * (x1 - x3) + (x3 * x3 + y3 * y3) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1, a2, a3 = [math.atan2(y - uy, x - ux) for x, y in ((x1, y1), (x2, y2), (x3, y3))]
    def ccw(a, b):
        return (b - a) % (2 * math.pi)
    span = ccw(a1, a3)
    if ccw(a1, a2) > span:
        span = span - 2 * math.pi
    return [(ux + r * math.cos(a1 + span * k / n), uy + r * math.sin(a1 + span * k / n)) for k in range(n + 1)]


class Board:
    def __init__(self, path, plan):
        self.b = b = pcbnew.LoadBoard(path)
        self.rm, self.missing = find_removals(b, plan)
        rm = set(id(t) for t in self.rm)
        rmk = set((t.GetNetname(), t.GetClass(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer()) for t in self.rm)
        self.cu = {L: [] for L in CU}     # (geom, net, label)
        self.holes = []                   # (Point-buffer, net or None for NPTH, label)
        self.pads = []                    # (geom per layer list, centre, label)
        for t in b.GetTracks():
            k = (t.GetNetname(), t.GetClass(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer())
            if k in rmk:
                continue
            n = t.GetNetname()
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition(); x, y = mm(p.x), mm(p.y)
                g = Point(x, y).buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2, 32)
                lab = "via %s (%.3f,%.3f)" % (n, x, y)
                for L in CU:
                    self.cu[L].append((g, n, lab))
                self.holes.append((Point(x, y).buffer(mm(t.GetDrillValue()) / 2, 32), n, lab))
            else:
                L = b.GetLayerName(t.GetLayer())
                L = pcbnew.LayerName(t.GetLayer()) if hasattr(pcbnew, "LayerName") else L
                pts = arc_pts(t) if t.GetClass() == "PCB_ARC" else [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
                g = LineString(pts).buffer(mm(t.GetWidth()) / 2, 16)
                lab = "%s %s w%.2f (%.3f,%.3f)-(%.3f,%.3f)" % (n, L, mm(t.GetWidth()), pts[0][0], pts[0][1], pts[-1][0], pts[-1][1])
                if L in self.cu:
                    self.cu[L].append((g, n, lab))
        for f in b.GetFootprints():
            for p in f.Pads():
                n = p.GetNetname(); c = p.GetPosition(); lab = "%s.%s %s" % (f.GetReference(), p.GetNumber(), n)
                geoms = {}
                for L in CU:
                    lid = b.GetLayerID(L)
                    if p.IsOnLayer(lid) and p.FlashLayer(lid):
                        gs = poly_of(p.GetEffectivePolygon(lid))
                        if gs:
                            g = gs[0]
                            for h in gs[1:]:
                                g = g.union(h)
                            geoms[L] = g
                            self.cu[L].append((g, n, lab))
                self.pads.append((geoms, (mm(c.x), mm(c.y)), lab, f.GetReference()))
                if p.GetDrillSize().x > 0:
                    hole = Point(mm(c.x), mm(c.y)).buffer(mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2, 32)
                    self.holes.append((hole, None if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else n, lab))
        ol = pcbnew.SHAPE_POLY_SET()
        b.GetBoardPolygonOutlines(ol, False)
        self.outline = poly_of(ol)
        self.edge = None
        for g in self.outline:
            self.edge = g.boundary if self.edge is None else self.edge.union(g.boundary)
        self.ae1 = None
        f = b.FindFootprintByReference("AE1")
        if f:
            for p in f.Pads():
                for g in poly_of(p.GetEffectivePolygon(b.GetLayerID("F.Cu"))):
                    self.ae1 = g if self.ae1 is None else self.ae1.union(g)
        self.trees = {L: STRtree([g for g, _, _ in self.cu[L]]) for L in CU}
        self.htree = STRtree([g for g, _, _ in self.holes])


def cand_items(plan):
    out = []
    for i, t in enumerate(plan["tracks"]):
        pts = [tuple(p) for p in t["pts"]]
        for k in range(len(pts) - 1):
            g = LineString([pts[k], pts[k + 1]]).buffer(t["w"] / 2, 16)
            out.append({"g": g, "net": t["net"], "layers": [t["layer"]], "hole": None,
                        "lab": "T%d.%d %s %s (%.3f,%.3f)-(%.3f,%.3f)" % (i, k, t["net"], t["layer"], pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1])})
    for i, v in enumerate(plan["vias"]):
        x, y = v["at"]
        out.append({"g": Point(x, y).buffer(v["d"] / 2, 32), "net": v["net"], "layers": CU,
                    "hole": Point(x, y).buffer(v["drill"] / 2, 32), "at": (x, y), "lab": "V%d %s (%.3f,%.3f)" % (i, v["net"], x, y)})
    return out


def check(B, plan):
    bad = []
    C = cand_items(plan)
    def near(tree, g, r):
        return tree.query(g.buffer(r + 0.01))
    for c in C:
        for L in c["layers"]:
            for k in near(B.trees[L], c["g"], CLR):
                g, n, lab = B.cu[L][k]
                if n == c["net"] and n != "":
                    continue
                d = c["g"].distance(g)
                if d < CLR - 1e-4:
                    bad.append((CLR - d, "%s  vs  %s on %s: %.3f < %.2f" % (c["lab"], lab, L, d, CLR)))
        for k in near(B.htree, c["g"], HOLE_CLR):
            g, n, lab = B.holes[k]
            if n == c["net"] and n is not None:
                continue
            d = c["g"].distance(g)
            if d < HOLE_CLR - 1e-4:
                bad.append((HOLE_CLR - d, "%s  vs hole of %s: %.3f < %.2f" % (c["lab"], lab, d, HOLE_CLR)))
        if c["hole"] is not None:
            for L in CU:
                for k in near(B.trees[L], c["hole"], HOLE_CLR):
                    g, n, lab = B.cu[L][k]
                    if n == c["net"] and n != "":
                        continue
                    d = c["hole"].distance(g)
                    if d < HOLE_CLR - 1e-4:
                        bad.append((HOLE_CLR - d, "%s hole vs %s on %s: %.3f < %.2f" % (c["lab"], lab, L, d, HOLE_CLR)))
            for k in near(B.htree, c["hole"], HOLE_HOLE):
                g, n, lab = B.holes[k]
                d = c["hole"].distance(g)
                if d < HOLE_HOLE - 1e-4:
                    bad.append((HOLE_HOLE - d, "%s hole vs hole %s: %.3f < %.2f" % (c["lab"], lab, d, HOLE_HOLE)))
            x, y = c["at"]
            for geoms, cen, lab, ref in B.pads:
                if not geoms:
                    continue
                if abs(cen[0] - x) < 0.01 and abs(cen[1] - y) < 0.01:
                    continue
                for L, g in geoms.items():
                    d = c["g"].distance(g)
                    if d < R7 - 1e-4:
                        bad.append((R7 - d, "%s within %.3f of pad %s on %s (rule 7)" % (c["lab"], d, lab, L)))
                        break
        if B.edge is not None:
            d = c["g"].distance(B.edge)
            inside = any(o.contains(c["g"].centroid) for o in B.outline)
            if d < EDGE_CLR - 1e-4 or not inside:
                bad.append((EDGE_CLR - d, "%s to the board edge: %.3f < %.2f%s" % (c["lab"], d, EDGE_CLR, "" if inside else " (outside)")))
        if B.ae1 is not None:
            d = c["g"].distance(B.ae1)
            if d < AE1_CLR - 1e-4:
                bad.append((AE1_CLR - d, "%s within %.3f of AE1's pads (R-V3-31 2.0)" % (c["lab"], d)))
    for i in range(len(C)):
        for j in range(i + 1, len(C)):
            a, c = C[i], C[j]
            if a["net"] == c["net"]:
                continue
            for L in set(a["layers"]) & set(c["layers"]):
                d = a["g"].distance(c["g"])
                if d < CLR - 1e-4:
                    bad.append((CLR - d, "%s  vs  %s on %s: %.3f < %.2f" % (a["lab"], c["lab"], L, d, CLR)))
                    break
            for x, y in ((a, c), (c, a)):
                if x["hole"] is not None:
                    d = x["hole"].distance(y["g"])
                    if d < HOLE_CLR - 1e-4:
                        bad.append((HOLE_CLR - d, "%s hole vs %s: %.3f < %.2f" % (x["lab"], y["lab"], d, HOLE_CLR)))
    for a in C:
        for c in C:
            if a is not c and a["hole"] is not None and c["hole"] is not None and a["lab"] < c["lab"]:
                d = a["hole"].distance(c["hole"])
                if d < HOLE_HOLE - 1e-4:
                    bad.append((HOLE_HOLE - d, "%s hole vs %s hole: %.3f" % (a["lab"], c["lab"], d)))
    return sorted(bad, key=lambda t: -t[0])


def apply(path, plan):
    b = pcbnew.LoadBoard(path)
    hits, missing = find_removals(b, plan)
    if missing:
        sys.exit("remove entries not found: %s" % missing)
    for t in hits:
        b.Remove(t)
    P = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
    nets = b.GetNetsByName()
    for t in plan["tracks"]:
        net = nets[t["net"]]
        for k in range(len(t["pts"]) - 1):
            s = pcbnew.PCB_TRACK(b)
            s.SetStart(P(*t["pts"][k])); s.SetEnd(P(*t["pts"][k + 1])); s.SetWidth(nm(t["w"]))
            s.SetLayer(b.GetLayerID(t["layer"])); s.SetNet(net); s.SetLocked(False); b.Add(s)
    for v in plan["vias"]:
        o = pcbnew.PCB_VIA(b)
        o.SetPosition(P(*v["at"])); o.SetWidth(nm(v["d"])); o.SetDrill(nm(v["drill"]))
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetNet(nets[v["net"]]); o.SetIsFree(True); o.SetLocked(False); b.Add(o)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    print("applied: %d removed, %d track pieces, %d vias" % (len(hits), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"])))


if __name__ == "__main__":
    mode, board, plans = sys.argv[1], sys.argv[2], sys.argv[3:]
    plan = load_plans(plans)
    if mode == "check":
        B = Board(board, plan)
        if B.missing:
            print("remove entries not found:", B.missing)
        bad = check(B, plan)
        for s, m in bad:
            print("  %.3f  %s" % (s, m))
        print("check: %d removed, %d new pieces, %d new vias, %d problems" % (len(B.rm), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"]), len(bad)))
    elif mode == "apply":
        apply(board, plan)
    else:
        sys.exit(__doc__)

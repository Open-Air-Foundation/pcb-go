"""Track geometry shared by angles.py and fix_angles.py: pieces, nodes (free or inside a via or pad of their net), the
45-degree grid, clearance of a piece to other-net copper. Units mm."""
import math
from collections import defaultdict
from dataclasses import dataclass, field

import pcbnew

KEY = 500.0          # node key: ends within 2 um are one node
CLR_HOLE = 0.2       # board setup hole clearance


def mm(v):
    return v / 1e6


def nm(v):
    return int(round(v * 1e6))


def V(p):
    return pcbnew.VECTOR2I(nm(p[0]), nm(p[1]))


def unit(frm, to):
    d = math.hypot(to[0] - frm[0], to[1] - frm[1])
    return ((to[0] - frm[0]) / d, (to[1] - frm[1]) / d)


def angle(u, v):
    return math.degrees(math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1]))))


def off_grid(a, c):
    ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])) % 45
    return min(ang, 45 - ang)


def pt_seg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    l2 = dx * dx + dy * dy
    u = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy), u


def seg_seg(a1, b1, a2, b2):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(a2, b2, a1), cross(a2, b2, b1), cross(a1, b1, a2), cross(a1, b1, b2)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(pt_seg(a1, a2, b2)[0], pt_seg(b1, a2, b2)[0], pt_seg(a2, a1, b1)[0], pt_seg(b2, a1, b1)[0])


def key(net, layer, p):
    return (net, layer, round(p[0] * KEY), round(p[1] * KEY))


@dataclass(eq=False)
class Seg:
    item: object
    net: str
    layer: int
    a: tuple
    b: tuple
    w: float
    group: str

    @property
    def length(self):
        return math.dist(self.a, self.b)


@dataclass(eq=False)
class Node:
    net: str
    layer: int
    at: tuple
    anchored: bool
    segs: list = field(default_factory=list)
    dirs: list = field(default_factory=list)
    mid: list = field(default_factory=list)


class Board:
    def __init__(self, path):
        self.b = pcbnew.LoadBoard(path)
        self.refresh()

    def lname(self, layer):
        return self.b.GetLayerName(layer)

    def refresh(self):
        b = self.b
        self.segs, self.arcs, self.vias = [], [], []
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_TRACE_T and t.GetLength() > 0:
                g = t.GetParentGroup()
                self.segs.append(Seg(t, t.GetNetname(), t.GetLayer(), (mm(t.GetStart().x), mm(t.GetStart().y)),
                                     (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth()), g.GetName() if g else "-"))
            elif t.Type() == pcbnew.PCB_ARC_T:
                self.arcs.append(t)
            elif t.Type() == pcbnew.PCB_VIA_T:
                self.vias.append((t.GetNetname(), (mm(t.GetPosition().x), mm(t.GetPosition().y)), mm(t.GetWidth(pcbnew.F_Cu)) / 2, mm(t.GetDrillValue()) / 2))
        self.vias_by = defaultdict(list)
        for n, c, r, h in self.vias:
            self.vias_by[n].append((c, r))
        self.pads_by = defaultdict(list)
        self.pads = list(b.GetPads())
        for p in self.pads:
            for L in b.GetEnabledLayers().CuStack():
                if p.IsOnLayer(L):
                    self.pads_by[(p.GetNetname(), L)].append(p)
        self.keepouts = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]

    def anchored(self, net, layer, p):
        if any(math.dist(p, c) <= r for c, r in self.vias_by[net]):
            return True
        v = V(p)
        return any(q.GetEffectivePolygon(layer).Contains(v) for q in self.pads_by[(net, layer)])

    def in_pad_whole(self, s):
        m = ((s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2)
        return any(all(q.GetEffectivePolygon(s.layer).Contains(V(p)) for p in (s.a, s.b, m)) for q in self.pads_by[(s.net, s.layer)])

    def visible_length(self, s):
        n = max(2, int(s.length / 0.005))
        cov = sum(1 for i in range(n + 1) if self.anchored(s.net, s.layer, (s.a[0] + (s.b[0] - s.a[0]) * i / n, s.a[1] + (s.b[1] - s.a[1]) * i / n)))
        return s.length * (1 - cov / (n + 1))

    def nodes(self):
        found = {}
        for s in self.segs:
            for e, o in ((s.a, s.b), (s.b, s.a)):
                k = key(s.net, s.layer, e)
                if k not in found:
                    found[k] = Node(s.net, s.layer, e, self.anchored(s.net, s.layer, e))
                found[k].segs.append(s)
                found[k].dirs.append(unit(e, o))
        by = defaultdict(list)
        for s in self.segs:
            by[(s.net, s.layer)].append(s)
        for n in found.values():
            for s in by[(n.net, n.layer)]:
                if s in n.segs:
                    continue
                d, u = pt_seg(n.at, s.a, s.b)
                if d <= 0.002 and min(math.dist(n.at, s.a), math.dist(n.at, s.b)) > 0.002:
                    n.mid.append(s)
                    n.dirs += [unit(n.at, s.a), unit(n.at, s.b)]
        self.node_at = found
        return list(found.values())

    def node(self, s, end):
        return self.node_at[key(s.net, s.layer, end)]

    def short_chamfers(self):
        self.nodes()
        for s in self.segs:
            if s.length >= s.w - 0.001:
                continue
            ns = [self.node(s, s.a), self.node(s, s.b)]
            if any(n.anchored or len(n.segs) != 2 or n.mid for n in ns):
                continue
            away = []
            for n in ns:
                t = next(x for x in n.segs if x is not s)
                away.append(unit(n.at, t.b if math.dist(t.a, n.at) < 0.003 else t.a))
            turn = angle(*away)
            if turn <= 90.5:
                yield s, turn

    # clearance of a straight piece to every other-net item: (copper gap, hole gap); skip: Seg objects left out
    def clearance(self, net, layer, a, c, w, skip=()):
        x0, x1, y0, y1 = min(a[0], c[0]) - 2, max(a[0], c[0]) + 2, min(a[1], c[1]) - 2, max(a[1], c[1]) + 2
        near = lambda p: x0 <= p[0] <= x1 and y0 <= p[1] <= y1
        cu, hole = 9.0, 9.0
        for s in self.segs:
            if s.net == net or s.layer != layer or s in skip or not (near(s.a) or near(s.b)):
                continue
            cu = min(cu, seg_seg(a, c, s.a, s.b) - w / 2 - s.w / 2)
        for t in self.arcs:
            if t.GetNetname() == net or t.GetLayer() != layer:
                continue
            pts = [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetMid().x), mm(t.GetMid().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
            if any(near(p) for p in pts):
                cu = min(cu, min(seg_seg(a, c, p, q) for p, q in zip(pts, pts[1:])) - w / 2 - mm(t.GetWidth()) / 2)
        for n, p, r, h in self.vias:
            if n == net or not near(p):
                continue
            d = pt_seg(p, a, c)[0]
            cu, hole = min(cu, d - w / 2 - r), min(hole, d - w / 2 - h)
        steps = max(2, int(math.dist(a, c) / 0.01))
        samples = [V((a[0] + (c[0] - a[0]) * i / steps, a[1] + (c[1] - a[1]) * i / steps)) for i in range(steps + 1)]
        for p in self.pads:
            if p.GetNetname() == net or not p.IsOnLayer(layer) or not near((mm(p.GetPosition().x), mm(p.GetPosition().y))):
                continue
            poly = p.GetEffectivePolygon(layer)
            cu = min(cu, min(mm(math.sqrt(poly.SquaredDistance(q))) for q in samples) - w / 2)
        for z in self.keepouts:
            if z.IsOnLayer(layer):
                o = z.Outline()
                if any(o.Contains(q) or mm(math.sqrt(o.SquaredDistance(q))) < w / 2 for q in samples):
                    cu = min(cu, -1.0)
        return cu, hole

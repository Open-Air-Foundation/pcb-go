"""Edit checks shared by fix_angles.py and pad_centres.py: the directions at a node after an edit, the bend and wedge test,
pieces lying along each other, clearance against what the old copper kept, and applying an edit. B: a geom.Board."""
import math

import pcbnew

import geom
from geom import angle, unit, V

near = lambda p, q: math.dist(p, q) < 0.003


def branches(B, net, layer, p, removed, moved, added):
    """Directions leaving p after an edit. removed: [Seg], moved: {Seg: (a, b)}, added: [(a, b)] (Seg objects, not pcbnew
    wrappers, as keys: those compare by pointer and do not hash)."""
    dirs = []
    for s in B.segs:
        if s.net != net or s.layer != layer or s in removed:
            continue
        a, c = moved.get(s, (s.a, s.b))
        for e, o in ((a, c), (c, a)):
            if near(e, p) and not near(e, o):
                dirs.append(unit(e, o))
        d, u = geom.pt_seg(p, a, c)
        if d <= 0.002 and not near(p, a) and not near(p, c):
            dirs += [unit(p, a), unit(p, c)]
    for a, c in added:
        for e, o in ((a, c), (c, a)):
            if near(e, p) and not near(e, o):
                dirs.append(unit(e, o))
    return dirs


def node_ok(B, net, layer, p, removed, moved, added):
    if B.anchored(net, layer, p):
        return True
    d = branches(B, net, layer, p, removed, moved, added)
    if len(d) == 2:
        return angle(*d) >= 134.5
    if len(d) >= 3:
        angs = sorted(math.degrees(math.atan2(v[1], v[0])) % 360 for v in d)
        return min([y - x for x, y in zip(angs, angs[1:])] + [360 - angs[-1] + angs[0]]) >= 89.5
    return True


def parallel_overlap(a, c, p, q):
    u = unit(a, c); v = unit(p, q)
    if abs(u[0] * v[1] - u[1] * v[0]) > 0.02:
        return False
    if geom.pt_seg(p, a, c)[0] > 0.02 and geom.pt_seg(q, a, c)[0] > 0.02 and geom.pt_seg(a, p, q)[0] > 0.02 and geom.pt_seg(c, p, q)[0] > 0.02:
        return False
    t = sorted(((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1], (q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1]))
    return min(t[1], math.dist(a, c)) - max(t[0], 0.0) > 0.01


def judge(B, net, layer, w, removed, moved, added, touch):
    """None if the edit breaks a rule, else the copper moved (mm)."""
    skip = set(removed) | set(moved)
    for p in touch:
        if not node_ok(B, net, layer, p, removed, moved, added):
            return None
    old = [(s.a, s.b, s.w) for s in skip]
    new = [(a, c, w) for a, c in added] + [(a, c, s.w) for s, (a, c) in moved.items()]
    if any(math.dist(a, c) < 0.002 for a, c, _ in new):
        return None
    keep = [(s.a, s.b) for s in B.segs if s.net == net and s.layer == layer and s not in skip]
    for i, (a, c, _) in enumerate(new):                      # no piece lying along another of its net (a fold or a twin)
        for p, q in keep + [(x, y) for j, (x, y, _) in enumerate(new) if j != i]:
            if parallel_overlap(a, c, p, q):
                return None
    oc = [B.clearance(net, layer, a, c, ww, skip) for a, c, ww in old]
    nc = [B.clearance(net, layer, a, c, ww, skip) for a, c, ww in new]
    if min(x[0] for x in nc) < min(min(x[0] for x in oc), 0.12) - 1e-4:
        return None
    if min(x[1] for x in nc) < min(min(x[1] for x in oc), geom.CLR_HOLE) - 1e-4:
        return None
    pts = [p for a, c, _ in new for p in (a, c)]
    return max(min(geom.pt_seg(p, a, c)[0] for a, c, _ in old) for p in pts)


def apply(B, net, layer, w, grp, locked, removed, moved, added):
    for s, (a, c) in moved.items():
        s.item.SetStart(V(a)); s.item.SetEnd(V(c))
    for s in removed:
        B.b.Delete(s.item)
    for a, c in added:
        t = pcbnew.PCB_TRACK(B.b); t.SetStart(V(a)); t.SetEnd(V(c)); t.SetWidth(geom.nm(w)); t.SetLayer(layer)
        t.SetNet(B.b.FindNet(net)); t.SetLocked(locked); B.b.Add(t)
        if grp:
            grp.AddItem(t)


def solve(p, e, r, v):
    """p + u e = r + s v -> (u, s) or None."""
    det = -e[0] * v[1] + v[0] * e[1]
    if abs(det) < 1e-9:
        return None
    dx, dy = r[0] - p[0], r[1] - p[1]
    return ((-dx * v[1] + v[0] * dy) / det, (e[0] * dy - e[1] * dx) / det)

"""Every piece onto the 45-degree grid and every 45-degree cut at least the track width (Tanapat: "แก้ทุกมุมหักให้เป็น 45 องศา
หรือเส้นโค้ง"). usage: <KiCad python> fix_angles.py BOARD.kicad_pcb [--dry]

Off the grid: a run of off-grid pieces between two nodes P and Q (merged through free two-way nodes) is redrawn by the
first that works, least copper moved first:
  slide   P or Q moves along its on-grid neighbour until P-Q lies on a grid direction (no new piece);
  split   P-Q becomes two grid pieces, straight and 45 degrees, in either order.
Fold: a dead end that starts in free space and lies wholly on other copper of its net (a piece drawn back over its own
line), or that lies wholly inside one via, is removed first.
Short cut: the cut between two square runs grows to 2, 1.5, 1.2 or 1 x the track width, its ends moving back along the
runs. A candidate is kept only if every node it touches turns <= 45 degrees (a junction keeps wedges >= 90), and its
copper keeps from other nets at least what the old copper kept or 0.12 mm, and from holes what it kept or 0.2 mm.
What none fits is listed for a hand fix."""
import math
import sys

import pcbnew

import geom
from geom import angle, key, unit, V

path = sys.argv[1]
DRY = "--dry" in sys.argv
B = geom.Board(path)
b = B.b
TH = 0.1                         # degrees off the grid that count
OCT = [(math.cos(math.radians(k * 45)), math.sin(math.radians(k * 45))) for k in range(8)]
near = lambda p, q: math.dist(p, q) < 0.003
far = lambda t, p: t.b if near(t.a, p) else t.a


import fix_angles_core as core

branches = lambda *a: core.branches(B, *a)
node_ok = lambda *a: core.node_ok(B, *a)
parallel_overlap = core.parallel_overlap
judge = lambda *a: core.judge(B, *a)
apply = lambda *a: core.apply(B, *a)
solve = core.solve


def runs():
    B.nodes()
    seen, out = set(), []
    for s in B.segs:
        if s in seen or s.length < 0.002 or geom.off_grid(s.a, s.b) <= TH or B.in_pad_whole(s):
            continue
        chain = [s]; seen.add(s)
        ends = []
        for e in (s.a, s.b):
            cur, p, pts = s, e, []
            while True:
                n = B.node(cur, p)
                if n.anchored or len(n.segs) != 2 or n.mid:
                    break
                nx = next(x for x in n.segs if x is not cur)
                if nx in seen or geom.off_grid(nx.a, nx.b) <= TH:
                    break
                seen.add(nx); pts.append(nx); cur, p = nx, far(nx, p)
            ends.append((p, pts))
        (P, left), (Q, right) = ends
        chain = left[::-1] + chain + right
        out.append((P, Q, chain))
    return out


def fix_run(P, Q, chain):
    s0 = max(chain, key=lambda s: s.length)
    net, layer, w = s0.net, s0.layer, s0.w
    grp, locked = s0.item.GetParentGroup(), s0.item.IsLocked()
    removed = list(chain)
    cands = []
    for fixed, slid in ((P, Q), (Q, P)):                      # slide
        if any(near(slid, c) for c, r in B.vias_by[net]):
            continue                                          # a track end on a via's centre stays there
        n = B.node_at[key(net, layer, slid)]
        others = [x for x in n.segs if x not in chain]
        if len(n.segs) != 2 or n.mid or len(others) != 1:
            continue
        t = others[0]; R = far(t, slid); v = unit(R, slid)
        for e in OCT:
            us = solve(fixed, e, R, v)
            if not us or us[0] < 0.005 or us[1] < 0.02:
                continue
            S = (R[0] + v[0] * us[1], R[1] + v[1] * us[1])
            if math.dist(S, slid) > 0.6:
                continue
            moved = {t: ((S, t.b) if near(t.a, slid) else (t.a, S))}
            m = judge(net, layer, w, removed, moved, [(fixed, S)], [fixed, S])
            if m is not None:
                cands.append((m, "slide", moved, [(fixed, S)]))
    dx, dy = Q[0] - P[0], Q[1] - P[1]                          # split
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    if abs(dx) >= abs(dy):
        st, dg = (sx * (abs(dx) - abs(dy)), 0.0), (sx * abs(dy), sy * abs(dy))
    else:
        st, dg = (0.0, sy * (abs(dy) - abs(dx))), (sx * abs(dx), sy * abs(dx))
    for leg in (st, dg):
        M = (P[0] + leg[0], P[1] + leg[1])
        m = judge(net, layer, w, removed, {}, [(P, M), (M, Q)], [P, M, Q])
        if m is not None:
            cands.append((m + 0.02, "split", {}, [(P, M), (M, Q)]))
    if not cands:
        return None
    m, how, moved, added = min(cands, key=lambda c: c[0])
    if not DRY:
        apply(net, layer, w, grp, locked, removed, moved, added)
    return how, m


def fix_cut(s):
    na, nb = B.node(s, s.a), B.node(s, s.b)
    r1 = next(x for x in na.segs if x is not s); r2 = next(x for x in nb.segs if x is not s)
    F1, F2 = far(r1, s.a), far(r2, s.b)
    d1, d2 = unit(F1, s.a), unit(F2, s.b)
    us = solve(s.a, d1, s.b, d2)
    if not us:
        return None
    X = (s.a[0] + d1[0] * us[0], s.a[1] + d1[1] * us[0])
    for f in (2.0, 1.5, 1.2, 1.0):
        k = f * s.w / math.sqrt(2) + 0.0005
        if math.dist(F1, X) - k < 0.02 or math.dist(F2, X) - k < 0.02:
            continue
        A = (X[0] - d1[0] * k, X[1] - d1[1] * k); C = (X[0] - d2[0] * k, X[1] - d2[1] * k)
        moved = {r1: ((A, r1.b) if near(r1.a, s.a) else (r1.a, A)), r2: ((C, r2.b) if near(r2.a, s.b) else (r2.a, C)), s: (A, C)}
        m = judge(s.net, s.layer, s.w, [], moved, [], [A, C])
        if m is not None:
            if not DRY:
                for x, (a, c) in moved.items():
                    x.item.SetStart(V(a)); x.item.SetEnd(V(c))
            return "cut %.1f x width" % f, m
    return None


def covered(s, chain):
    """Every point of s lies on other copper of its net (tracks outside chain, vias, pads)."""
    others = [x for x in B.segs if x.net == s.net and x.layer == s.layer and x not in chain]
    n = max(2, int(s.length / 0.01))
    for i in range(n + 1):
        p = (s.a[0] + (s.b[0] - s.a[0]) * i / n, s.a[1] + (s.b[1] - s.a[1]) * i / n)
        if not (B.anchored(s.net, s.layer, p) or any(geom.pt_seg(p, x.a, x.b)[0] <= x.w / 2 for x in others)):
            return False
    return True


log, tried = [], set()
gone = set()
B.refresh(); B.nodes()                                        # dead ends lying on their own net's copper: a fold, removed
for n in list(B.node_at.values()):
    if len(n.segs) != 1 or n.mid:
        continue
    vc = [c for c, r in B.vias_by[n.net] if near(c, n.at)]
    if vc:
        continue                                              # a via's own lead
    chain, cur, p = [], n.segs[0], n.at
    while True:                                               # (a) through free nodes; (b) through any two-way node to a via centre
        chain.append(cur); p = far(cur, p); m = B.node(cur, p)
        if len(m.segs) != 2 or m.mid or any(near(c, p) for c, r in B.vias_by[n.net]):
            break
        if m.anchored and not any(math.dist(p, c) <= r for c, r in B.vias_by[n.net]):
            break                                             # into a pad: stop
        cur = next(x for x in m.segs if x is not cur)
    if any(s in gone for s in chain):
        continue                                              # the same piece seen from its other end
    pts = [x for s in chain for x in (s.a, s.b)]
    via_end = [(c, r) for c, r in B.vias_by[n.net] if near(c, p)]
    inside = bool(via_end) and all(math.dist(q, via_end[0][0]) <= via_end[0][1] for q in pts)
    free_fold = not n.anchored and not any(B.anchored(n.net, n.layer, q) for q in pts[1:-1]) and all(covered(s, chain) for s in chain)
    if not (inside or free_fold):
        continue
    if inside:                                                # the via must keep two things joined without the piece
        c, r = via_end[0]
        joined = [s for s in B.segs if s.net == n.net and s not in chain and (math.dist(s.a, c) <= r or math.dist(s.b, c) <= r)]
        if len({s.layer for s in joined}) + sum(1 for q in B.pads if q.GetNetname() == n.net and q.HitTest(V(c))) < 2:
            continue
    gone.update(chain)
    log.append(("fold", n.net, B.lname(n.layer), n.at, p, len(chain), ("removed (%s)" % ("wholly inside a via" if inside else "lies on its own net's copper"), 0.0)))
    if not DRY:
        for s in chain:
            b.Delete(s.item)
while True:
    B.refresh()
    todo = [r for r in runs() if (r[2][0].net, r[2][0].layer, round(r[0][0], 3), round(r[0][1], 3), round(r[1][0], 3), round(r[1][1], 3)) not in tried]
    if not todo:
        break
    P, Q, chain = todo[0]
    s = chain[0]
    tried.add((s.net, s.layer, round(P[0], 3), round(P[1], 3), round(Q[0], 3), round(Q[1], 3)))
    r = fix_run(P, Q, chain)
    log.append(("grid", s.net, B.lname(s.layer), P, Q, len(chain), r))
while True:                                                  # cuts: found again after each change (runs share pieces)
    B.refresh()
    todo = [s for s, _ in B.short_chamfers() if (s.net, s.layer, round(s.a[0], 3), round(s.a[1], 3)) not in tried]
    if not todo:
        break
    s = todo[0]
    tried.add((s.net, s.layer, round(s.a[0], 3), round(s.a[1], 3)))
    r = fix_cut(s)
    log.append(("cut", s.net, B.lname(s.layer), s.a, s.b, 1, r))
for kind, net, L, P, Q, n, r in log:
    print("%-4s %-20s %-5s (%.3f, %.3f)-(%.3f, %.3f) %d piece%s: %s" % (kind, net, L, *P, *Q, n, "s" if n > 1 else " ",
          "%s, copper moved %.3f mm" % r if r else "NO FIT"))
print("fixed %d, no fit %d" % (sum(1 for x in log if x[-1]), sum(1 for x in log if not x[-1])))
if not DRY:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)

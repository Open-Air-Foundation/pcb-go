"""Every track that ends on a pad ends at the pad's centre (Tanapat, 2026-11-26: "ลากให้มันเริ่มที่จุดกึ่งกลางของ pad สิ").
usage: <KiCad python> pad_centres.py BOARD.kicad_pcb [--dry] [GROUP]

A track end E inside a pad of its net (same layer), off the pad's centre C, with nothing else joined there, is carried to C:
  extend  C lies on the piece's own line: the piece ends at C;
  jog     E moves along the piece's line to E' where E'-C lies on the 45-degree grid and turns no more than 45 degrees
          from the piece, and E'-C is added (E' inside the pad first: then no copper outside the pad changes);
  split   the piece F-E becomes F-M-C, both legs on the grid.
A candidate is kept only if the nodes it touches turn <= 45 degrees outside pads and vias, no piece lies along another of its
net, and its copper keeps from other nets what the old copper kept or 0.12 mm (holes 0.2 mm). GROUP limits it to one group.
What none fits is listed for a hand fix."""
import math
import sys

import pcbnew

import geom
from geom import key, unit, V

args = [a for a in sys.argv[1:] if not a.startswith("--")]
path, GROUP = args[0], (args[1] if len(args) > 1 else None)
DRY = "--dry" in sys.argv
B = geom.Board(path)
b = B.b
OCT = [(math.cos(math.radians(k * 45)), math.sin(math.radians(k * 45))) for k in range(8)]
near = lambda p, q: math.dist(p, q) < 0.003

import fix_angles_core as core                                     # judge(), solve(), parallel checks shared with fix_angles


def ends_off_centre():
    B.nodes()
    out = []
    for n in B.node_at.values():
        if len(n.segs) != 1 or n.mid:
            continue
        s = n.segs[0]
        if GROUP and s.group != GROUP:
            continue
        pads = [p for p in B.pads_by[(n.net, n.layer)] if p.GetEffectivePolygon(n.layer).Contains(V(n.at))]
        if not pads:
            continue
        p = pads[0]
        c = (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
        if math.dist(c, n.at) > 0.01:                               # within 10 um: the router grid's rounding, not worth a jog
            out.append((n, s, p, c))
    return out


def in_pad(p, q, layer):
    return p.GetEffectivePolygon(layer).Contains(V(q))


def fix(n, s, pad, C):
    E = n.at
    F = s.b if near(s.a, E) else s.a
    v = unit(F, E)
    moved_end = lambda X: (X, s.b) if near(s.a, E) else (s.a, X)
    cands = []
    d, u = geom.pt_seg(C, F, (F[0] + v[0] * 99, F[1] + v[1] * 99))
    if d < 0.002 and math.dist(F, C) > 0.02:                        # extend
        m = core.judge(B, s.net, s.layer, s.w, [], {s: moved_end(C)}, [], [F])
        if m is not None:
            cands.append((0.0 if in_pad(pad, E, s.layer) else m, "extend", {s: moved_end(C)}, [], [], 0.0 if in_pad(pad, E, s.layer) else m))
    for e in OCT:                                                   # jog
        us = core.solve(C, e, F, v)
        if not us or us[1] < 0.02:
            continue
        X = (F[0] + v[0] * us[1], F[1] + v[1] * us[1])
        if math.dist(X, C) < 0.003:
            continue
        if geom.angle(unit(F, X), unit(X, C)) > 45.5:
            continue                                                # the jog turns no more than 45 degrees
        hidden = in_pad(pad, X, s.layer)
        m = core.judge(B, s.net, s.layer, s.w, [], {s: moved_end(X)}, [(X, C)], [F, X])
        if m is not None:
            cands.append(((0.0 if hidden else m) + 0.01, "jog", {s: moved_end(X)}, [(X, C)], [], 0.0 if hidden else m))
    dx, dy = C[0] - F[0], C[1] - F[1]                               # split
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    if abs(dx) >= abs(dy):
        st, dg = (sx * (abs(dx) - abs(dy)), 0.0), (sx * abs(dy), sy * abs(dy))
    else:
        st, dg = (0.0, sy * (abs(dy) - abs(dx))), (sx * abs(dx), sy * abs(dx))
    for leg in (st, dg):
        M = (F[0] + leg[0], F[1] + leg[1])
        if near(M, F) or near(M, C):
            continue
        m = core.judge(B, s.net, s.layer, s.w, [s], {}, [(F, M), (M, C)], [F, M])
        if m is not None:
            cands.append((m + 0.05, "split", {}, [(F, M), (M, C)], [s], m))
    if not cands:
        return None
    best = min(cands, key=lambda c: c[0])
    if not DRY:
        core.apply(B, s.net, s.layer, s.w, s.item.GetParentGroup(), s.item.IsLocked(), best[4], best[2], best[3])
    return best[1], best[5]


log, tried = [], set()
while True:
    B.refresh()
    todo = [r for r in ends_off_centre() if (r[0].net, r[0].layer, round(r[0].at[0], 3), round(r[0].at[1], 3)) not in tried]
    if not todo:
        break
    n, s, p, c = todo[0]
    tried.add((n.net, n.layer, round(n.at[0], 3), round(n.at[1], 3)))
    r = fix(n, s, p, c)
    log.append((p.GetParentFootprint().GetReference() + "." + p.GetNumber(), n.net, B.lname(n.layer), n.at, math.dist(n.at, c), r))
for ref, net, L, at, off, r in log:
    print("%-8s %-20s %-5s (%.3f, %.3f) %.3f mm off: %s" % (ref, net, L, *at, off, "%s, copper outside the pad moved %.3f mm" % r if r else "NO FIT"))
print("to the centre %d, no fit %d" % (sum(1 for x in log if x[-1]), sum(1 for x in log if not x[-1])))
if not DRY:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)

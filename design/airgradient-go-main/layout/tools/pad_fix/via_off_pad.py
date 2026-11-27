"""Vias off the pads (rule 7: no via in or within 0.05 mm of a pad's edge), the tracks joined to them carried along.
usage: [VOP_DETECT=0.05 VOP_GAP=0.051] <KiCad python> via_off_pad.py BOARD.kicad_pcb [--dry] [--why] [--only NET,...] [--keep REF.PAD,...] [--shrink NET,...] [--shrink-last NET,...]
A via whose copper comes within 0.05 mm of a pad (any net, F.Cu or B.Cu) moves along one of the 8 grid directions, in
0.005 mm steps up to 0.8 mm, to the first spot that keeps 0.051 mm from every pad. Left where it is: a via at a pad's
centre (<= 0.011 mm, a deliberate via in pad), a via in or on a thermal pad (both sides > 1.5 mm), the pads named by --keep.
On every layer each track ending on the via follows: shortened or lengthened when it lies along the move, else a piece from
its old end to the new spot, or its last piece drawn again to the new spot. A track ending anywhere in the via's copper counts as
joined to it; one whose chain reaches a pad may instead be drawn again from that pad's centre to the via. A pad the via
joined only by lying on it gets a track from its centre to the via (RT-10), unless a pour of its net on that layer holds both.
--keep REF.PAD:in keeps only the vias whose centre lies inside that pad.
A spot is kept only if
  - the via keeps from other-net copper on every layer what it kept or the 0.1 mm board minimum, its hole 0.2 mm from
    other-net copper and 0.2 mm from other holes,
  - it stands in no rule area that keeps vias out (do-not-allow vias; vbus-corridor / vbus-margin for other nets),
  - every track edit passes fix_angles_core.judge (nodes <= 45 degrees, no fold, clearance kept), leaves no track
    end joined to nothing, and makes no 45-degree cut shorter than the track width between runs turning >= 90 degrees.
Choice, least first: the move's length + 0.05 mm per piece added less removed (fewest pieces in the end); --shrink nets may also try
the router's via 0.3/0.15 (0.5 A by PWR-52) at +0.1; --shrink-last nets try it only when their own size fits nowhere.
Last resort for a via that fits nowhere: the centre of the pad it lies on (a via in pad at the centre, filled and capped
as the order says). What fits nowhere still is listed for a hand fix."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "angles"))
import pcbnew
import geom
import fix_angles_core as core
from geom import V, mm

args = [a for a in sys.argv[1:] if not a.startswith("--")]
path = args[0]
DRY, WHYF = "--dry" in sys.argv, "--why" in sys.argv
opt = lambda k: set(sys.argv[sys.argv.index(k) + 1].split(",")) if k in sys.argv else set()
KEEP, SHRINK, SHRINK_LAST = opt("--keep"), opt("--shrink"), opt("--shrink-last")
B = geom.Board(path)
b = B.b
CU = list(b.GetEnabledLayers().CuStack())
OCT = [(round(math.cos(math.radians(k * 45)), 12), round(math.sin(math.radians(k * 45)), 12)) for k in range(8)]
import os
DETECT, GAP = float(os.environ.get("VOP_DETECT", "0.05")), float(os.environ.get("VOP_GAP", "0.051"))   # 0.125/0.13: a 0.3/0.15 via's hole 0.2 mm off
CLR, HOLE, H2H = 0.1, 0.2, 0.2
ONLY = opt("--only")                                          # these nets only
SMALL = (0.3, 0.15)
near = lambda p, q: math.dist(p, q) < 0.003
WHY = []

pads = []
for p in b.GetPads():
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if p.IsOnLayer(L):
            poly = p.GetEffectivePolygon(L)
            bx = poly.BBox()
            pads.append(dict(p=p, L=L, poly=poly, net=p.GetNetname(), c=(mm(p.GetPosition().x), mm(p.GetPosition().y)),
                             name=p.GetParentFootprint().GetReference() + "." + p.GetNumber(),
                             big=mm(bx.GetWidth()) > 1.5 and mm(bx.GetHeight()) > 1.5,
                             bb=(mm(bx.GetLeft()), mm(bx.GetTop()), mm(bx.GetRight()), mm(bx.GetBottom()))))
cu_pads = []
for p in b.GetPads():
    for L in CU:
        if p.IsOnLayer(L) and (p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH or p.FlashLayer(L)):
            cu_pads.append((p.GetNetname(), L, p.GetEffectivePolygon(L), (mm(p.GetPosition().x), mm(p.GetPosition().y))))
holes = [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetDrillSize().x) / 2) for p in b.GetPads() if p.GetDrillSize().x > 0]
rule_areas = [z for z in b.Zones() if z.GetIsRuleArea()]


def pad_gap(q, r, pd):
    x0, y0, x1, y1 = pd["bb"]
    if q[0] < x0 - r - 0.2 or q[0] > x1 + r + 0.2 or q[1] < y0 - r - 0.2 or q[1] > y1 + r + 0.2:
        return 9.0
    if pd["poly"].Contains(V(q)):
        return -r
    return mm(math.sqrt(pd["poly"].SquaredDistance(V(q)))) - r


def offenders(q, r, gap, skip=None):
    return [pd for pd in pads if pd is not skip and pad_gap(q, r, pd) < gap - 1e-6]


def via_clearance(net, q, r, h, self_item):
    """(copper gap, hole-to-copper gap, hole-to-hole gap) of a via at q to everything of other nets"""
    cu, hc, hh = 9.0, 9.0, 9.0
    for s in B.segs:
        if s.net == net or min(abs(s.a[0] - q[0]), abs(s.b[0] - q[0])) > 2 + s.length or min(abs(s.a[1] - q[1]), abs(s.b[1] - q[1])) > 2 + s.length:
            continue
        d = geom.pt_seg(q, s.a, s.b)[0]
        cu = min(cu, d - r - s.w / 2); hc = min(hc, d - h - s.w / 2)
    for t in B.arcs:
        if t.GetNetname() == net:
            continue
        pts = [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetMid().x), mm(t.GetMid().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
        if min(math.dist(q, p) for p in pts) > 3:
            continue
        d = min(geom.pt_seg(q, a, c)[0] for a, c in zip(pts, pts[1:]))
        cu = min(cu, d - r - mm(t.GetWidth()) / 2); hc = min(hc, d - h - mm(t.GetWidth()) / 2)
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T or t.m_Uuid.AsString() == self_item.m_Uuid.AsString():
            continue
        c = (mm(t.GetPosition().x), mm(t.GetPosition().y))
        d = math.dist(c, q)
        if d > 2:
            continue
        hh = min(hh, d - h - mm(t.GetDrillValue()) / 2)
        if t.GetNetname() != net:
            cu = min(cu, d - r - mm(t.GetWidth(pcbnew.F_Cu)) / 2); hc = min(hc, d - h - mm(t.GetWidth(pcbnew.F_Cu)) / 2)
    for n, L, poly, c in cu_pads:
        if n == net or math.dist(c, q) > 4:
            continue
        d = 0.0 if poly.Contains(V(q)) else mm(math.sqrt(poly.SquaredDistance(V(q))))
        cu = min(cu, d - r); hc = min(hc, d - h)
    for x, y, hr in holes:
        if math.dist((x, y), q) < 3:
            hh = min(hh, math.dist((x, y), q) - h - hr)
    return cu, hc, hh


def in_rule_area(net, q, r):
    for z in rule_areas:
        name = z.GetZoneName()
        if not (z.GetDoNotAllowVias() or (name in ("vbus-corridor", "vbus-margin") and net != "VBUS")):
            continue
        o = z.Outline()
        if o.Contains(V(q)) or mm(math.sqrt(o.SquaredDistance(V(q)))) < r:
            return name or "rule area"
    return None


def judge_new(net, L, w, added, touch):
    """judge for pieces with no old copper beside them: nodes, folds, the board minimum (0.1 mm, holes 0.2 mm)"""
    for p in touch:
        if not core.node_ok(B, net, L, p, [], {}, added):
            return None
    keep = [(s.a, s.b) for s in B.segs if s.net == net and s.layer == L]
    for i, (a, c) in enumerate(added):
        if math.dist(a, c) < 0.002:
            return None
        for p, q in keep + [x for j, x in enumerate(added) if j != i]:
            if core.parallel_overlap(a, c, p, q):
                return None
        cu, hole = B.clearance(net, L, a, c, w)
        if cu < CLR - 1e-4 or hole < HOLE - 1e-4:
            return None
    return 0.0


def routes(c, q):
    """c -> q: one straight grid piece, or a straight and a 45-degree piece in either order"""
    if math.dist(c, q) < 0.003:
        return [[]]
    if geom.off_grid(c, q) < 0.05:
        return [[(c, q)]]
    dx, dy = q[0] - c[0], q[1] - c[1]
    sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    if abs(dx) >= abs(dy):
        st, dg = (sx * (abs(dx) - abs(dy)), 0.0), (sx * abs(dy), sy * abs(dy))
    else:
        st, dg = (0.0, sy * (abs(dy) - abs(dx))), (sx * abs(dx), sy * abs(dx))
    return [[(c, m), (m, q)] for m in ((round(c[0] + leg[0], 4), round(c[1] + leg[1], 4)) for leg in (st, dg))]


def zone_joins(net, L, c, q):
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(L):
            f = z.GetFilledPolysList(L)
            if f.Contains(V(c)) and f.Contains(V(q)):
                return True
    return False


def chain_to_pad(s, E):
    """the pieces from the via's end E of s through two-way nodes to the centre of a same-net pad: (chain, pad), else (chain, None)"""
    chain, cur, p = [s], s, (s.b if near(s.a, E) else s.a)
    for _ in range(12):
        inpad = [pd for pd in pads if pd["net"] == s.net and pd["L"] == s.layer and pd["poly"].Contains(V(p))]
        for pd in inpad:
            if math.dist(p, pd["c"]) <= 0.011:
                return chain, pd
        n = B.node(cur, p)
        if len(n.segs) != 2 or n.mid or (not inpad and B.anchored(s.net, s.layer, p)):
            return chain, None
        cur = n.segs[0] if n.segs[1] is cur else n.segs[1]
        chain.append(cur)
        p = cur.b if near(cur.a, p) else cur.a
    return chain, None


def dead_end(net, L, Q, removed, moved, added):
    """True if the edit leaves a track end joined to nothing (not the via at Q, not a pad or other via, no other track)"""
    pieces = [moved.get(s, (s.a, s.b)) for s in B.segs if s.net == net and s.layer == L and s not in removed] + list(added)
    pts = {p for s in removed for p in (s.a, s.b)} | {p for a, c in added for p in (a, c)} | {p for a, c in moved.values() for p in (a, c)}
    for p in pts:
        n = sum(1 for a, c in pieces if near(a, p) or near(c, p)) + sum(1 for a, c in pieces if not near(a, p) and not near(c, p) and geom.pt_seg(p, a, c)[0] < 0.003)
        if n == 1 and not near(p, Q) and not B.anchored(net, L, p):
            return True
    return False


def short_cut(net, L, Q, w, removed, moved, added):
    """True if a new piece shorter than its width sits between two runs that turn 90 degrees or more (reads as a square corner)"""
    pieces = [moved.get(s, (s.a, s.b)) for s in B.segs if s.net == net and s.layer == L and s not in removed] + list(added)
    for a, c in added:
        if math.dist(a, c) >= w - 0.001:
            continue
        away = []
        for e, o in ((a, c), (c, a)):
            if near(e, Q) or B.anchored(net, L, e):
                break
            nb = [(x, y) for x, y in pieces if (near(x, e) or near(y, e)) and not (near(x, a) and near(y, c)) and not (near(x, c) and near(y, a))]
            if len(nb) != 1:
                break
            x, y = nb[0]
            away.append(geom.unit(e, y if near(x, e) else x))
        if len(away) == 2 and geom.angle(*away) <= 90.5:
            return True
    return False


def layer_edits(net, P, Q, D, d, r, att, joins):
    """the track edits on every layer for the via moving P -> Q: (edits, cost) or None"""
    edits, cost = [], 0.0
    keep_vias = B.vias_by[net]
    B.vias_by[net] = [x for x in keep_vias if not near(x[0], P)] + [(Q, r)]       # judge sees the via at its new spot
    try:
        for L in sorted({s.layer for s, E in att} | {pd["L"] for pd in joins}):
            on = [s for s, E in att if s.layer == L]
            moved, choices = {}, []
            for s, E in [(s, E) for s, E in att if s.layer == L]:
                far = s.b if near(s.a, E) else s.a
                chain, pd = chain_to_pad(s, E)
                rechain = [("rechain", chain, rt, [x for x, y in rt[1:]]) for rt in routes(pd["c"], Q)] if pd else []
                u = geom.unit(far, P) if math.dist(far, P) > 1e-6 else D
                along = near(E, P) and abs(abs(u[0] * D[0] + u[1] * D[1]) - 1) < 1e-6
                toward = (far[0] - P[0]) * D[0] + (far[1] - P[1]) * D[1]
                if along and toward > 0 and d > toward - 0.02:
                    choices.append(rechain or [("none", None, [], [])])
                    if not rechain:
                        return None                               # the via would pass the track's far end
                elif along:
                    moved[s] = (Q, s.b) if near(s.a, E) else (s.a, Q)
                    choices.append([("follow", s, None, [])] + rechain)
                else:
                    choices.append([("stub", None, rt, [E] + [x for x, y in rt[1:]]) for rt in routes(E, Q)]
                                   + [("redraw", [s], rt, [far] + [x for x, y in rt[1:]]) for rt in routes(far, Q)] + rechain)
            w = max(x.w for x in on) if on else (0.3 if 2 * r >= 0.499 else 0.2)
            for pd in [x for x in joins if x["L"] == L]:
                if not zone_joins(net, L, pd["c"], Q):
                    choices.append([("join", None, rt, [x for x, y in rt[1:]]) for rt in routes(pd["c"], Q)])
            combos = [[]]
            for ch in choices:
                combos = [c + [x] for c in combos for x in ch]
            chosen = None
            for combo in combos:
                removed = []
                for x in combo:
                    if x[0] in ("redraw", "rechain"):
                        removed += [y for y in x[1] if y not in removed]
                mv0 = {x[1]: moved[x[1]] for x in combo if x[0] == "follow"}
                add = []
                for x in combo:
                    for pc in (x[2] or []):
                        if pc not in add:
                            add.append(pc)
                t = [Q] + [p for x in combo for p in x[3]]
                if dead_end(net, L, Q, removed, {k: v for k, v in mv0.items() if k not in removed}, add):
                    continue
                if short_cut(net, L, Q, max(x.w for x in on) if on else 0.2, removed, {k: v for k, v in mv0.items() if k not in removed}, add):
                    continue
                if on:
                    mv = {k: v for k, v in mv0.items() if k not in removed}
                    if not mv and not removed:
                        mv = {on[0]: (on[0].a, on[0].b)}          # unchanged piece: the old copper to compare with
                    if not mv and not add:
                        m = 0.0                                   # only pieces taken away: the via at the pad's centre joins it
                    else:
                        m = core.judge(B, net, L, w, removed, mv, add, t)
                else:
                    mv, m = {}, judge_new(net, L, w, add, t)
                if m is not None:
                    c_ = 0.05 * (len(add) - len(removed)) + 0.01 * len(removed)   # fewest pieces in the end
                    if chosen is None or c_ < chosen[0]:
                        chosen = (c_, removed, mv, add)
            if chosen is None:
                WHY.append("%s d %.3f: no track edit on %s passes (%d tried)" % (D, d, B.lname(L), len(combos)))
                return None
            edits.append((L, w, on[0].item.GetParentGroup() if on else None, on[0].item.IsLocked() if on else False, *chosen[1:]))
            cost += chosen[0]
        return edits, cost
    finally:
        B.vias_by[net] = keep_vias


def setup(v, size):
    net = v.GetNetname()
    P = (mm(v.GetPosition().x), mm(v.GetPosition().y))
    r0, h0 = mm(v.GetWidth(pcbnew.F_Cu)) / 2, mm(v.GetDrillValue()) / 2
    r, h = (size[0] / 2, size[1] / 2) if size else (r0, h0)
    att = []
    for s in B.segs:
        if s.net == net:
            E = min((s.a, s.b), key=lambda e: math.dist(e, P))
            if math.dist(E, P) <= r0 - 0.01:                      # a track end inside the via's copper (the nearer end)
                att.append((s, E))
    inner = set()
    for s, E in att:
        inner.update(id(x) for x in chain_to_pad(s, E)[0][1:])
    att = [(s, E) for s, E in att if id(s) not in inner]          # a piece further along another's chain is handled with it
    reached = {chain_to_pad(s, E)[1]["name"] + str(s.layer) for s, E in att if chain_to_pad(s, E)[1]}
    joins = [pd for pd in pads if pd["net"] == net and pad_gap(P, r0, pd) < 0 and pd["name"] + str(pd["L"]) not in reached]
    return net, P, r, h, att, joins, via_clearance(net, P, r0, h0, v)


def clear_ok(cl, old):
    return cl[0] >= min(old[0], CLR) - 1e-4 and cl[1] >= min(old[1], HOLE) - 1e-4 and cl[2] >= min(old[2], H2H) - 1e-4


def plan(v, size=None):
    net, P, r, h, att, joins, old = setup(v, size)
    best = []
    for D in OCT:
        for k in range(1, 161):
            d = 0.005 * k
            Q = (round(P[0] + D[0] * d, 4), round(P[1] + D[1] * d, 4))
            if offenders(Q, r, GAP):
                continue
            cl = via_clearance(net, Q, r, h, v)
            if not clear_ok(cl, old):
                WHY.append("%s d %.3f: via clearance %.3f/%.3f/%.3f (it kept %.3f/%.3f/%.3f)" % (D, d, *cl, *old))
                break                                             # further along only gets nearer whatever it met
            if in_rule_area(net, Q, r):
                WHY.append("%s d %.3f: rule area %s" % (D, d, in_rule_area(net, Q, r)))
                break
            e = layer_edits(net, P, Q, D, d, r, att, joins)
            if e:
                best.append((d + e[1], d, Q, e[0], "off the pad"))
                break
    return sorted(best, key=lambda x: x[0])


def plan_centre(v, size=None):
    net, P, r, h, att, joins, old = setup(v, size)
    out = []
    for pd in [x for x in pads if x["net"] == net and pad_gap(P, r, x) < 0 and not x["big"]]:
        Q = pd["c"]
        d = math.dist(P, Q)
        if d < 0.003 or any(o["name"] != pd["name"] for o in offenders(Q, r, GAP, skip=pd)):
            continue
        cl = via_clearance(net, Q, r, h, v)
        if not clear_ok(cl, old) or in_rule_area(net, Q, r):
            WHY.append("centre of %s: via clearance %.3f/%.3f/%.3f" % (pd["name"], *cl))
            continue
        e = layer_edits(net, P, Q, geom.unit(P, Q), d, r, att, [j for j in joins if j["name"] != pd["name"]])
        if e:
            out.append((d + e[1] + 0.5, d, Q, e[0], "to the centre of " + pd["name"]))
    return sorted(out, key=lambda x: x[0])


todo = []
for v in b.GetTracks():
    if v.Type() != pcbnew.PCB_VIA_T:
        continue
    net = v.GetNetname()
    if ONLY and net not in ONLY:
        continue
    P = (mm(v.GetPosition().x), mm(v.GetPosition().y))
    off = [pd for pd in offenders(P, mm(v.GetWidth(pcbnew.F_Cu)) / 2, DETECT) if not ONLY or pd["net"] != net or DETECT <= 0.05]
    if not off:
        continue
    if any(math.dist(pd["c"], P) <= 0.011 and pd["net"] == net for pd in off):
        continue                                                  # a via at a pad's centre: deliberate
    if all(pd["big"] for pd in off):
        continue                                                  # thermal pad vias
    names = sorted({pd["name"] for pd in off})
    inside = {pd["name"] for pd in off if pd["poly"].Contains(V(P))}
    if any(n in KEEP for n in names) or any(n + ":in" in KEEP for n in inside):
        print("kept   %-22s %-16s (%.3f, %.3f)" % (",".join(names), net, *P))
        continue
    todo.append((v, names))

done, fail = 0, []
for v, names in todo:
    WHY.clear()
    B.refresh(); B.nodes()
    net = v.GetNetname()
    P = (mm(v.GetPosition().x), mm(v.GetPosition().y))
    big = mm(v.GetWidth(pcbnew.F_Cu)) > SMALL[0] + 1e-6
    cands = [c + (None,) for c in plan(v)]
    if big and net in SHRINK:
        cands += [(c[0] + 0.1,) + c[1:] + (SMALL,) for c in plan(v, SMALL)]
    if not cands and big and net in SHRINK_LAST:
        cands += [c + (SMALL,) for c in plan(v, SMALL)]
    if not cands:
        cands += [c + (None,) for c in plan_centre(v)]
    if not cands and big and (net in SHRINK or net in SHRINK_LAST):
        cands += [c + (SMALL,) for c in plan_centre(v, SMALL)]
    if not cands:
        fail.append((names, net, P))
        print("NO FIT %-22s %-16s (%.3f, %.3f)" % (",".join(names), net, *P))
        if WHYF:
            for w_ in dict.fromkeys(x.split(" d ")[0] + " " + x.split(": ", 1)[-1][:16] for x in WHY):
                print("        " + w_)
        continue
    cost, d, Q, edits, how, size = min(cands, key=lambda c: c[0])
    print("moved  %-22s %-16s (%.3f, %.3f) -> (%.3f, %.3f) %.3f mm %s%s; %s" % (",".join(names), net, *P, *Q, d, how,
          ", via %.2f/%.2f -> %.2f/%.2f" % (mm(v.GetWidth(pcbnew.F_Cu)), mm(v.GetDrillValue()), *size) if size else "",
          ", ".join("%s %s" % (B.lname(L), ("%d redrawn, +%d" % (len(rm), len(a)) if rm else "+%d" % len(a)) if a else "follows") for L, w, g, lk, rm, mv, a in edits) or "no track"))
    if not DRY:
        for L, w, g, lk, rm, mv, a in edits:
            core.apply(B, net, L, w, g, lk, rm, mv, a)
        v.SetPosition(V(Q))
        if size:
            v.SetWidth(geom.nm(size[0])); v.SetDrill(geom.nm(size[1]))
    done += 1
print("moved %d, no fit %d" % (done, len(fail)))
if not DRY:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)

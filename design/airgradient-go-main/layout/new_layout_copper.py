#!/usr/bin/env python3
"""Copper of the new layout, step 1: what v3-reroute had and still fits (branch v3-fixed-parts, 2026-11-20).

plan.py keeps 167 of 232 parts where v3-reroute (b8e23c4) had them and moves two blocks as a whole. Their
copper comes with them, so the clusters that were brought up on v2 and v3 (charger, USB, NAND, display
booster, GNSS feed, the lanes through the rails and the neck) are the same copper as before:

  in place   every track and via of v3-reroute, where it was
  a block    parts that moved by one and the same rigid move (four or more: the DC/DC converter with the
             load switch, 2.3 mm south; the plus side of the BMS, a quarter turn into the right column) take
             the copper that hangs on their pads and lies inside the block with them
  plane vias a via with no track on it (a capacitor's via into its plane) belongs to the pad of its net it
             stands at, up to PLANE_VIA_REACH away: it goes with a block's pad, stays with a pad that
             stayed, and is not carried when its pad moved alone (a pad via is drawn there afresh)

What no longer fits goes out again:
  - a run that ends on nothing (its pad moved away) is cut back to the last pad, via or junction. A via at the end
    of a run that still hangs on a pad stays, as the run's open end: new_layout_join.py joins it to its net;
  - KiCad's DRC names the copper that touches a pad, a hole, a rule area or the edge it must not touch,
    and that copper is removed, until DRC names none.
The dangling vias and the stub that v3-reroute had (AGFW-878: 8 vias, 1 track) go out the same way.

Before this runs: new_layout_planes.py (a via counts as held by the plane of its net) and pcb_route.py with route.json
(the hand routes: where one of them needs the room, DRC names the carried copper and it goes out).
SUPERSEDED lists the copper of v3-reroute that a hand route replaces although it would still fit.
Carried copper is locked and sits in the group 'carry:v3-reroute'. What it and the hand routes leave open is
joined after it by new_layout_join.py.

usage: <KiCad's python> new_layout_copper.py PLACED.kicad_pcb V3_REROUTE.kicad_pcb DRC_DIR
DRC_DIR: a copy of the project folder (.kicad_pro, .kicad_dru) where the board is checked.
"""
from __future__ import annotations

import collections
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pcbnew

KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
GROUP = "carry:v3-reroute"   # not "route:": pcb_route.py deletes the route groups its spec does not name
MIN_BLOCK = 4          # parts that share one move, to count as a block
BLOCK_MARGIN = 0.6     # mm round the block's pads: a pad's stub and its via lie inside
PLANE_VIA_REACH = 1.2  # mm from a pad to the plane via that serves it; further away it is stitching
EPS = 0.003            # mm: two track ends meet
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
# DRC findings that name copper to take out. Unconnected items, silkscreen and courtyards are not its business.
KILL = {"clearance", "shorting_items", "tracks_crossing", "hole_clearance", "hole_to_hole", "copper_edge_clearance",
        "keepout", "solder_mask_bridge", "via_dangling", "track_dangling"}
# The 0.25/0.15 via at U3 ball C2 is the only way out of that ball; its hole clearance to D2, D3 and C3 is
# known since v2 (reroute_build.py, group pwr-gauge).
KNOWN = {("hole_clearance", "Net-(U3-BAT)")}


def mm(v: int) -> float:
    return v / 1e6


def nm(v: float) -> int:
    return int(round(v * 1e6))


def dist(p, q) -> float:
    return math.hypot(p[0] - q[0], p[1] - q[1])


def seg_dist(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


class Move:
    """Rigid move of a part: q quarter turns clockwise on screen about the origin, then a shift."""

    def __init__(self, q: int, tx: float, ty: float) -> None:
        self.q, self.tx, self.ty = q % 4, tx, ty

    @staticmethod
    def turn(p, q):
        x, y = p
        for _ in range(q % 4):
            x, y = -y, x
        return x, y

    @classmethod
    def of(cls, old_fp, new_fp) -> "Move":
        q = round((old_fp.GetOrientationDegrees() - new_fp.GetOrientationDegrees()) / 90) % 4
        o, n = old_fp.GetPosition(), new_fp.GetPosition()
        rx, ry = cls.turn((mm(o.x), mm(o.y)), q)
        return cls(q, mm(n.x) - rx, mm(n.y) - ry)

    def __call__(self, p):
        x, y = self.turn(p, self.q)
        return (round(x + self.tx, 6), round(y + self.ty, 6))

    def key(self):
        return (self.q, round(self.tx, 2), round(self.ty, 2))

    def identity(self) -> bool:
        return self.q == 0 and abs(self.tx) < 0.005 and abs(self.ty) < 0.005


def box_gap(box, p) -> float:
    return math.hypot(max(box[0] - p[0], 0, p[0] - box[2]), max(box[1] - p[1], 0, p[1] - box[3]))


def pad_box(pad):
    b = pad.GetBoundingBox()
    return (mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom()))


def read_copper(board, skip=frozenset()):
    """Tracks, arcs and vias of a board as plain records (mm), without those whose uuid is in skip."""
    items = []
    for t in board.GetTracks():
        if skip and t.m_Uuid.AsString() in skip:
            continue
        cls = t.GetClass()
        if cls == "PCB_VIA":
            p = t.GetPosition()
            items.append({"k": "v", "net": t.GetNetname(), "at": (mm(p.x), mm(p.y)), "size": mm(t.GetWidth(pcbnew.F_Cu)),
                          "drill": mm(t.GetDrill()), "tent": (t.GetFrontTentingMode(), t.GetBackTentingMode())})
            continue
        a, b = t.GetStart(), t.GetEnd()
        rec = {"k": "t", "net": t.GetNetname(), "layer": t.GetLayer(), "a": (mm(a.x), mm(a.y)), "b": (mm(b.x), mm(b.y)),
               "w": mm(t.GetWidth())}
        if cls == "PCB_ARC":
            m = t.GetMid()
            rec["k"], rec["mid"] = "a", (mm(m.x), mm(m.y))
        items.append(rec)
    return items


def pads_by_net(board, only_refs=None):
    out = collections.defaultdict(list)
    for f in board.GetFootprints():
        if only_refs is not None and f.GetReference() not in only_refs:
            continue
        for p in f.Pads():
            if p.GetNetname():
                out[p.GetNetname()].append((f.GetReference(), p))
    return out


def ends(it):
    return [it["at"]] if it["k"] == "v" else [it["a"], it["b"]]


def on_pad(point, layer, pad) -> bool:
    return (layer is None or pad.IsOnLayer(layer)) and pad.HitTest(pcbnew.VECTOR2I(nm(point[0]), nm(point[1])))


def touches(a, b) -> bool:
    """Two copper records of one net meet: an end of one lies on the other."""
    if a["k"] == "v" and b["k"] == "v":
        return dist(a["at"], b["at"]) < EPS
    if a["k"] == "v" or b["k"] == "v":
        v, t = (a, b) if a["k"] == "v" else (b, a)
        # a via may sit on the middle of a track, not only on its end
        return seg_dist(v["at"], t["a"], t["b"]) <= v["size"] / 2
    if a["layer"] != b["layer"]:
        return False
    return (any(seg_dist(p, b["a"], b["b"]) <= max(EPS, b["w"] / 2 - 0.02) for p in ends(a))
            or any(seg_dist(p, a["a"], a["b"]) <= max(EPS, a["w"] / 2 - 0.02) for p in ends(b)))


def neighbours(items):
    """Index lists of the records each record touches, net by net."""
    by_net = collections.defaultdict(list)
    for i, it in enumerate(items):
        by_net[it["net"]].append(i)
    adj = collections.defaultdict(set)
    for idx in by_net.values():
        for n, i in enumerate(idx):
            for j in idx[n + 1:]:
                if touches(items[i], items[j]):
                    adj[i].add(j)
                    adj[j].add(i)
    return adj


def find_blocks(old, new):
    """Parts that share one non-identity move, MIN_BLOCK or more: [(move, {refs})]. Also the refs that stay."""
    new_fp = {f.GetReference(): f for f in new.GetFootprints() if f.GetReference()}
    groups, stay = collections.defaultdict(set), set()
    for f in old.GetFootprints():
        ref = f.GetReference()
        g = new_fp.get(ref)
        if not ref or "*" in ref or g is None or f.IsFlipped() != g.IsFlipped():
            continue
        mv = Move.of(f, g)
        # the move must put every pad on the pad of the same number, or the footprint is not the same shape
        np = collections.defaultdict(list)      # a module has several pads of one number (U4's ground pad 61)
        for p in g.Pads():
            np[p.GetNumber()].append((mm(p.GetPosition().x), mm(p.GetPosition().y)))
        if any(min(dist(mv((mm(p.GetPosition().x), mm(p.GetPosition().y))), q) for q in np[p.GetNumber()]) > 0.005
               for p in f.Pads() if p.GetNumber() in np):
            continue
        if mv.identity():
            stay.add(ref)
        else:
            groups[mv.key()].add((ref, mv))
    blocks = []
    exact = lambda mv: (mv.q, round(mv.tx, 6), round(mv.ty, 6))
    for members in groups.values():
        if len(members) >= MIN_BLOCK:
            # Places are rounded to a micron, so the members' moves differ by as much. The block takes the move most
            # of them share, the first reference deciding a tie. Any member of the set, as it was until 2026-11-23,
            # is a different one from run to run, and the block's copper then lands a micron off.
            votes = collections.Counter(exact(mv) for _, mv in members)
            _, move = min(members, key=lambda m: (-votes[exact(m[1])], m[0]))
            blocks.append((move, {r for r, _ in members}))
    return blocks, stay


def carry_list(old, new):
    """Every copper record of the old board, where it belongs on the new one: [(record, source)]."""
    items = read_copper(old)
    adj = neighbours(items)
    had_track = {i for i, it in enumerate(items) if it["k"] == "v" and adj[i]}
    old_pads = pads_by_net(old)
    blocks, stay = find_blocks(old, new)
    taken: dict[int, int] = {}
    dropped: set[int] = set()
    strip = pcbnew.SHAPE_POLY_SET()
    for z in new.Zones():
        if z.GetIsRuleArea() and z.GetZoneName() == "vbus-corridor":
            strip = pcbnew.SHAPE_POLY_SET(z.Outline())
    for bi, (mv, refs) in enumerate(blocks):
        boxes = [pad_box(p) for f in old.GetFootprints() if f.GetReference() in refs for p in f.Pads()]
        x0, y0 = min(b[0] for b in boxes) - BLOCK_MARGIN, min(b[1] for b in boxes) - BLOCK_MARGIN
        x1, y1 = max(b[2] for b in boxes) + BLOCK_MARGIN, max(b[3] for b in boxes) + BLOCK_MARGIN

        def inside(it) -> bool:
            pts = ends(it) + ([it["mid"]] if it["k"] == "a" else [])
            return all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts)

        def at_pad(it, pad) -> bool:
            return any(on_pad(p, None if it["k"] == "v" else it["layer"], pad) for p in ends(it))

        seen: set[int] = set()
        for i, it in enumerate(items):
            if i in taken or not inside(it):
                continue
            if any(ref in refs and at_pad(it, pad) for ref, pad in old_pads[it["net"]]):
                seen.add(i)
        todo = list(seen)
        while todo:
            i = todo.pop()
            for j in adj[i]:
                if j not in seen and j not in taken and inside(items[j]):
                    seen.add(j)
                    todo.append(j)
        for i in seen:
            # copper that also hangs on a part outside the block cannot go with the block
            if any(ref not in refs and at_pad(items[i], pad) for ref, pad in old_pads[items[i]["net"]]):
                dropped.add(i)
            else:
                taken[i] = bi
        print(f"block {bi}: {len(refs)} parts, move q{mv.q} ({mv.tx:+.3f}, {mv.ty:+.3f}), "
              f"{sum(1 for v in taken.values() if v == bi)} copper items: {' '.join(sorted(refs))}")
    block_of = {ref: bi for bi, (_, refs) in enumerate(blocks) for ref in refs}
    n_block = n_gone = 0
    for i, it in enumerate(items):
        if it["k"] != "v" or i in had_track or i in taken or i in dropped:
            continue
        near = min(((box_gap(pad_box(pad), it["at"]), ref) for ref, pad in old_pads[it["net"]]), default=(99, None))
        if near[0] > PLANE_VIA_REACH:
            continue
        if near[1] in block_of:
            taken[i] = block_of[near[1]]
            n_block += 1
        elif near[1] not in stay:
            dropped.add(i)
            n_gone += 1
    print(f"plane vias: {n_block} go with a block's pad, {n_gone} not carried (their pad moved alone)")
    out = []
    for i, it in enumerate(items):
        if i in dropped:
            continue
        rec = dict(it)
        rec["had_track"] = i in had_track
        if i in taken:
            mv = blocks[taken[i]][0]
            for k in ("a", "b", "mid", "at"):
                if k in rec:
                    rec[k] = mv(rec[k])
            # a quarter turn leaves an arc's handedness as it is: start, mid and end keep their order
            rec["src"] = f"block{taken[i]}"
        else:
            rec["src"] = "place"
        if not superseded(rec, strip):
            out.append(rec)
    return out


def superseded(rec, strip) -> bool:
    pts = ends(rec) + ([rec["mid"]] if rec["k"] == "a" else [])
    for net, layer, box, src, _ in SUPERSEDED:
        if rec["net"] != net or not rec["src"].startswith(src) or (layer is not None and rec.get("layer") != layer):
            continue
        if box is None or all(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in pts):
            return True
    if rec["k"] == "v" and rec["net"] != "VBUS" and strip.OutlineCount():
        p = pcbnew.VECTOR2I(nm(rec["at"][0]), nm(rec["at"][1]))
        return strip.Contains(p) or strip.Outline(0).SquaredDistance(p, True) ** 0.5 <= nm(rec["size"] / 2)
    return False


def zone_nets(board):
    """net -> [(layer, outline)] of the copper zones: a via or a track end inside counts as joined."""
    out = collections.defaultdict(list)
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        for layer in z.GetLayerSet().Seq():
            out[z.GetNetname()].append((layer, z.Outline()))
    return out


def prune(items, board):
    """Cut back every run that ends on nothing, and drop vias that hold nothing. Returns the kept records.

    The copper already on the board that is not carried (the hand routes) holds what ends on it."""
    pads = pads_by_net(board)
    zones = zone_nets(board)
    carried = {it.m_Uuid.AsString() for g in board.Groups() if g.GetName() == GROUP for it in g.GetItems()}
    count = len(items)
    items = items + read_copper(board, carried)
    alive = [True] * len(items)
    adj = neighbours(items)

    def in_zone(net, point, layer=None) -> bool:
        v = pcbnew.VECTOR2I(nm(point[0]), nm(point[1]))
        return any((layer is None or layer == zl) and o.Contains(v) for zl, o in zones.get(net, []))

    def anchored(i, point) -> bool:
        it = items[i]
        if any(on_pad(point, it["layer"], pad) for _, pad in pads[it["net"]]):
            return True
        if any(alive[j] and (items[j]["k"] == "v" and dist(point, items[j]["at"]) <= items[j]["size"] / 2 + it["w"] / 2
                             or items[j]["k"] != "v" and seg_dist(point, items[j]["a"], items[j]["b"]) <= max(EPS, items[j]["w"] / 2 - 0.02))
               for j in adj[i]):
            return True
        # a zone joins what ends in it (v3-reroute ties LED4's via to the In2 plane by a track). The ground pours
        # on the outer layers do not count, or every stub of a pad that moved away would stay as a stub in the pour
        if it["net"] == "GND" and it["layer"] in (pcbnew.F_Cu, pcbnew.B_Cu):
            return False
        return in_zone(it["net"], point, it["layer"])

    def reaches_pad(i) -> bool:
        seen, todo = {i}, [i]
        while todo:
            k = todo.pop()
            c = items[k]
            if k >= count or any(on_pad(p, None if c["k"] == "v" else c["layer"], pad) for p in ends(c) for _, pad in pads[c["net"]]):
                return True
            for j in adj[k]:
                if alive[j] and j not in seen:
                    seen.add(j)
                    todo.append(j)
        return False

    def via_holds(i) -> bool:
        it = items[i]
        tracks = [j for j in adj[i] if alive[j] and items[j]["k"] != "v"]
        layers = {items[j]["layer"] for j in tracks}
        if any(on_pad(it["at"], None, pad) for _, pad in pads[it["net"]]):
            layers.add("pad")
        if in_zone(it["net"], it["at"]):
            # a plane via: one that had a stub on v3-reroute and lost it leads nowhere now
            return bool(tracks) or not it["had_track"] or "pad" in layers
        if len(layers) >= 2:
            return True
        # the end of a run that still hangs on a pad: the run is cut back to this via and no further, and
        # new_layout_join.py joins the via to the rest of its net (INT lost 100 mm for 2 mm under JP7 otherwise)
        if tracks and reaches_pad(i):
            return True
        # on one layer only it is no via, but tracks that do not touch one another may meet through it
        group = {j: j for j in tracks}

        def root(j):
            while group[j] != j:
                j = group[j]
            return j

        for j in tracks:
            for k in adj[j]:
                if k in group and alive[k]:
                    group[root(j)] = root(k)
        return len({root(j) for j in tracks}) >= 2

    changed = True
    while changed:
        changed = False
        for i, it in enumerate(items[:count]):
            if not alive[i]:
                continue
            ok = via_holds(i) if it["k"] == "v" else all(anchored(i, p) for p in ends(it))
            if not ok:
                alive[i] = False
                changed = True
    for i, it in enumerate(items[:count]):
        if alive[i] and it["k"] == "v":
            # DRC calls a via on one layer dangling; one that joins tracks stays all the same
            it["joint"] = len({items[j]["layer"] for j in adj[i] if alive[j] and items[j]["k"] != "v"}) == 1
    return [it for i, it in enumerate(items[:count]) if alive[i]]


# Copper of v3-reroute that would still fit but is replaced: (net, layer or None for any, box x0 y0 x1 y1 or None, where
# it came from: "place" or "block", why). A record goes out when all its points lie in the box.
SUPERSEDED = [
    ("/BAT+", pcbnew.B_Cu, None, "", "the strap round the battery to where R8 stood, and its last piece under the BMS "
     "(route.json, bat-plus)"),
    ("/BAT+", None, (156.9, 93.9, 158.1, 95.7), "block", "the two vias half inside R8 pad 1 and the link between them: "
     "BAT+ enters R8 from the north now (route.json, bat-plus)"),
    ("/BAT+", None, (153.3, 103.6, 154.2, 104.4), "block", "the via at R6, which hung on the strap"),
    ("Pack+", None, (123.5, 58.0, 164.0, 110.0), "place", "the 0.2 mm feed of U9 from the charger round the right rail: "
     "Pack+ starts in the right column now, and U9 gets it down the right rail (route.json, u9-feed)"),
    ("Pack+", None, (121.0, 101.2, 122.0, 102.0), "place", "the via of that feed beside C22: it stood in the neck of "
     "the F.Cu zone that now carries the charge current to C22"),
    ("VDD_CN3", None, (140.0, 100.0, 164.0, 130.0), "place", "CN3's supply node where CN3 stood"),
    ("Net-(U5-TS)", None, (127.2, 96.3, 128.2, 100.7), "place", "the TS line south of R18 and its via: with C23 beside "
     "them they cut the F.Cu zone of SYS off from its vias (route.json, u5-ts)"),
    ("Net-(U5-TS)", pcbnew.B_Cu, (127.1, 99.7, 128.0, 101.4), "place", "the B.Cu end of the same line"),
    ("Net-(U3-TS)", None, (153.8, 100.3, 154.8, 101.0), "block", "the gauge's TS via to the B.Cu lane of v3-reroute: it "
     "stood in the neck the +3.3V plane has west of the BAT+_RS island (route.json, gauge-lines)"),
    ("Net-(U3-REG25)", None, (153.8, 98.2, 154.8, 99.0), "block", "the same for REG25"),
    ("GND", None, (153.3, 69.6, 153.6, 69.9), "place", "the ground via south of C86: 0.12 mm further south, for the "
     "three In3 lanes into the right rail (route.json, rail-east)"),
    ("Net-(U5-TS)", None, (112.5, 92.2, 116.4, 96.0), "place", "the end of the F.Cu lane beyond (116.35, 92.25) and its "
     "via: the line changes layer at (116.3, 92.45) now (route.json, ntc1)"),
    ("GND", None, (161.9, 93.8, 162.3, 94.2), "", "a ground via of the BMS block that lands 0.6 mm from the east edge, "
     "beside the BAT+_RS copper: no ground pour reaches it there"),
    ("/PRTRG", None, (158.9, 75.4, 159.65, 75.7), "place", "PRTRG's via into the rail and the two ends on it: Pack+ "
     "passes there on In3 now (route.json, u9-feed and prtrg)"),
    ("/LED_4_R", None, (157.7, 72.3, 158.75, 72.85), "place", "LED4's red via and its two ends: 0.1 mm further east, "
     "in line with the LED's other two vias (route.json, rail-east)"),
    ("/SCL", None, (121.8, 94.0, 124.8, 98.0), "place", "the charger's SCL from pad 13 to its via beside the pad and on "
     "B.Cu to (121.872, 94.09): the via stood in the SW island of In2 and stands north of the coil now (route.json, "
     "u5-lines)"),
    ("/SDA", None, (121.9, 95.6, 124.8, 98.5), "place", "the same for SDA, to (122.02, 95.74)"),
    ("/CHG_INT", None, (123.8, 95.8, 125.5, 99.2), "place", "the same for CHG_INT: its via and the In2 track that went "
     "north through the SW island"),
    ("/CHG_INT", pcbnew.In2_Cu, (125.4, 95.8, 128.25, 96.4), "place", "and that track's leg north of the coil, to "
     "(128.2, 96.35)"),
    ("/CE", None, (123.8, 94.7, 125.4, 97.5), "place", "CE from pad 14 to R4: it ran where the three lines go up now and "
     "keeps west of them (route.json, u5-lines)"),
]
# No via of another net inside the VBUS strip (new_layout_planes.py, VBUS_RUN): a via of v3-reroute that stands in it
# or cuts into its edge is not carried. The parts that lose one get it back beside the strip (route.json).


def draw(board, items):
    """Replace the group's copper by these records. Returns {uuid: record}."""
    grp = next((g for g in board.Groups() if g.GetName() == GROUP), None)
    if grp is not None:
        for it in list(grp.GetItems()):
            board.Delete(it)
        board.Delete(grp)
    grp = pcbnew.PCB_GROUP(board)
    grp.SetName(GROUP)
    board.Add(grp)
    by_uuid = {}
    for it in items:
        net = board.FindNet(it["net"])
        if net is None:
            raise SystemExit(f"net {it['net']} is not on the new board")
        if it["k"] == "v":
            o = pcbnew.PCB_VIA(board)
            o.SetPosition(pcbnew.VECTOR2I(nm(it["at"][0]), nm(it["at"][1])))
            o.SetWidth(pcbnew.F_Cu, nm(it["size"]))
            o.SetDrill(nm(it["drill"]))
            o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            o.SetFrontTentingMode(it["tent"][0])
            o.SetBackTentingMode(it["tent"][1])
            # a via with no track on it would take the net of the plane it stands in
            o.SetIsFree(not it["had_track"])
        else:
            o = pcbnew.PCB_ARC(board) if it["k"] == "a" else pcbnew.PCB_TRACK(board)
            o.SetStart(pcbnew.VECTOR2I(nm(it["a"][0]), nm(it["a"][1])))
            o.SetEnd(pcbnew.VECTOR2I(nm(it["b"][0]), nm(it["b"][1])))
            if it["k"] == "a":
                o.SetMid(pcbnew.VECTOR2I(nm(it["mid"][0]), nm(it["mid"][1])))
            o.SetLayer(it["layer"])
            o.SetWidth(nm(it["w"]))
        o.SetNet(net)
        o.SetLocked(True)
        board.Add(o)
        grp.AddItem(o)
        by_uuid[o.m_Uuid.AsString()] = it
    return by_uuid


def drc(board_path: Path, drc_dir: Path):
    work = drc_dir / board_path.name
    shutil.copy(board_path, work)
    report = drc_dir / "carry_drc.json"
    r = subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(report), str(work)],
                       capture_output=True, text=True)
    if not report.exists():
        raise SystemExit(f"DRC did not run: {r.stderr[-400:]}")
    return json.loads(report.read_text())["violations"]


def offenders(violations, by_uuid):
    """Records DRC wants out: of two carried items the one that stayed in place yields to the one of a block."""
    out = []
    for v in violations:
        if v["type"] not in KILL:
            continue
        mine = [by_uuid[i["uuid"]] for i in v["items"] if i.get("uuid") in by_uuid]
        if not mine or any((v["type"], m["net"]) in KNOWN for m in mine):
            continue
        if v["type"] == "via_dangling" and mine[0].get("joint"):
            continue
        if len(mine) == 2 and mine[0]["src"] != mine[1]["src"]:
            mine = [m for m in mine if m["src"] == "place"] or mine
        out.extend(mine)
    return out


def snap(old, new) -> int:
    """Parts that stand where they stood, to the nanometre.

    pcb_place.py counts from an origin that is not on the grid, so a placed part can lie up to 0.5 um off its old
    place. Copper of v3-reroute that passed a pad at exactly the 0.1 mm clearance then fails DRC by that much."""
    was = {f.GetReference(): f for f in old.GetFootprints() if f.GetReference()}
    n = 0
    for f in new.GetFootprints():
        g = was.get(f.GetReference())
        if g is None or f.IsFlipped() != g.IsFlipped() or f.GetOrientationDegrees() != g.GetOrientationDegrees():
            continue
        d = f.GetPosition() - g.GetPosition()
        if 0 < max(abs(d.x), abs(d.y)) <= 2000:
            f.SetPosition(g.GetPosition())
            n += 1
    return n


def main() -> int:
    board_path, old_path, drc_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    new, old = pcbnew.LoadBoard(str(board_path)), pcbnew.LoadBoard(str(old_path))
    print(f"{snap(old, new)} parts moved by under 2 um back onto their place on v3-reroute")
    items = carry_list(old, new)
    print(f"{len(items)} copper items of v3-reroute")
    for rnd in range(1, 12):
        items = prune(items, new)
        by_uuid = draw(new, items)
        pcbnew.SaveBoard(str(board_path), new)
        bad = offenders(drc(board_path, drc_dir), by_uuid)
        print(f"round {rnd}: {len(items)} items drawn, DRC names {len(bad)}")
        if not bad:
            break
        ids = {id(b) for b in bad}
        items = [it for it in items if id(it) not in ids]
    else:
        raise SystemExit("DRC still names carried copper after 11 rounds")
    n = collections.Counter(it["src"] for it in items)
    print("carried:", ", ".join(f"{k} {v}" for k, v in sorted(n.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())

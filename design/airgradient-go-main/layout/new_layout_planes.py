#!/usr/bin/env python3
"""Copper zones and rule areas of the new layout (branch v3-fixed-parts, 2026-11-20).

The six layers keep the roles of R-V3-41: F.Cu / In1 GND / In2 power / In3 switched rail / In4 GND / B.Cu.
Every zone of v3-reroute (7a187ca) is drawn again with the outline it had, except:

  moved with its block   a zone that lay inside a block of parts that moved as a whole (new_layout_copper.py
                         finds the blocks) goes with them: the DC/DC converter's three F.Cu zones, the
                         BAT+_RS zones of the sense resistor on F.Cu and In2
  REDRAWN                zones whose ends are somewhere else now, each with its reason below
  ADDED                  VBUS a second time, on In3
  the rule areas         'gnss-antenna' as it was, 'l2-noplane' under L2 where L2 stands now; the areas of the
                         battery contacts, the enclosure and the cables are on the placed board already

Writes planes.json, the list of what it drew.

usage: <KiCad's python> new_layout_planes.py PLACED.kicad_pcb V3_REROUTE.kicad_pcb     (board closed in KiCad)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from new_layout_copper import BLOCK_MARGIN, find_blocks, mm, nm, pad_box  # noqa: E402

HERE = Path(__file__).resolve().parent
LAYERS = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu,
          "In4.Cu": pcbnew.In4_Cu, "B.Cu": pcbnew.B_Cu}
NAMES = {v: k for k, v in LAYERS.items()}

# The VBUS strip from F1 to the charger, on In2 and (new) on In3. v3-reroute had it on In2 alone, 1.6 mm wide under the
# cable area with vias of other nets in it: 38.6 mOhm, 88 mV at 2.27 A (AGFW-878 item 4). Now 3.3 mm there, the strip a
# second time on In3, and no via of another net inside (rule area 'vbus-corridor', rule in the .kicad_dru).
VBUS_RUN = [(128.95, 92.31), (132.03, 92.31), (132.03, 101.7), (148.61, 101.7), (148.61, 123.6), (159.0, 123.6),
            (159.0, 127.08), (155.9, 127.08), (155.9, 126.2), (146.34, 126.2), (146.34, 105.0), (128.95, 105.0)]
# The In2 zone is VBUS_RUN with the leg north of F1 0.49 mm wider to the west, from y 107.6 down (Tanapat,
# 2026-11-21: "can VBUS be better: wider, or on an outer layer"). That is as far as the vias of the hand routes and
# of v3-reroute west of it let it go (MCU_RX at x 144.9, +3.3V at 145.1, VDD_SW at 145.3); the joins that ran along
# the old edge (SDA on In3, the vias of U19-VIN1 and VDD_CO) are made 0.5 mm further west, since the joiner keeps
# out of the strip's copper. The added width is a rule area of its own, 'vbus-margin', under the same rule of the
# .kicad_dru: 'vbus-corridor' keeps the outline of VBUS_RUN, because the copper of v3-reroute is carried by that
# outline (new_layout_copper.py). In the trial with a wider one the DC/DC block's copper came out half a micron off
# and a dozen joins with it: most likely not the outline's doing but find_blocks, which took any member's move until
# 2026-11-23. East of the leg stand ten vias of other nets in 2.3 mm. The outer layers have no
# way along the strip (F.Cu: parts; B.Cu: the S12's pads and the Pack+ strap), and a pour on both under the cable
# of CN1, the one free place, takes 0.8 mOhm off (power-path check of 2026-11-21, Reports/GO-v3-new-layout-2026-11-21:
# F1 to the charger 23.4 mOhm before the two changes of that day, 18.9 mOhm after, copper at 20 C).
VBUS_IN2 = [(128.95, 92.31), (132.03, 92.31), (132.03, 101.7), (148.61, 101.7), (148.61, 123.6), (159.0, 123.6),
            (159.0, 127.08), (155.9, 127.08), (155.9, 126.2), (145.85, 126.2), (145.85, 107.6), (146.34, 107.11),
            (146.34, 105.0), (128.95, 105.0)]
VBUS_MARGIN = [(145.85, 107.6), (146.34, 107.11), (146.34, 126.2), (145.85, 126.2)]
VBUS_CHARGER = [(132.03, 92.31), (119.71, 92.31), (119.71, 95.73), (121.76, 95.72), (121.76, 94.34), (132.06, 94.34)]
# On In3 the strip has four pieces. The first, at the charger, has the outline of the In2 copper there (VBUS_CHARGER
# and the leg down x 128.95 to 132.03): half of the strip's drop lay in those 22 mm of In2 alone, where the ground
# vias of the charger's capacitors leave about 1 mm of it. Four vias at (130.4 to 131.05, 97.85 to 98.5) hand its
# current to In2 (route.json, vbus-stitch). The layer is open
# - south of those vias to y 101.7: the gauge's thermistor lines and its ground reference cross there on In3
#   (x + y = 230.65 to 231.7), and CO_RE runs down x 131.75;
# - from x 143.2 to the corner at R35/R46 (y 105.3): the signals that come down the right rail on In3 (GNSS UART,
#   PRTRG, I2C of the LED driver, the display's reset) pass there to the middle of the board. With B.Cu taken by the
#   Pack+ strap and F.Cu by U22 and U11, In3 is their only way;
# - from y 118.9 to 120.9: the switched rail VDD_SW, which has this layer, passes there from U25 to the jumpers in
#   the west and south.
# Vias at the ends of the pieces (route.json, vbus-stitch; at R35/R46 and at F1 the vias of the F.Cu zones) take the
# current over to In2, which carries it alone across the three openings.
VBUS_IN3 = [[(119.71, 92.31), (132.03, 92.31), (132.03, 101.2), (128.95, 101.2), (128.95, 94.34), (121.76, 94.34),
             (121.76, 95.72), (119.71, 95.73)],
            [(132.03, 101.7), (143.2, 101.7), (143.2, 105.0), (132.03, 105.0)],
            [(146.34, 105.3), (148.61, 105.3), (148.61, 118.9), (145.85, 118.9), (145.85, 107.6), (146.34, 107.11)],
            [(145.85, 120.9), (148.61, 120.9), (148.61, 123.6), (159.0, 123.6), (159.0, 127.08), (155.9, 127.08),
             (155.9, 126.2), (145.85, 126.2)]]

# Zones of v3-reroute that are drawn differently: the zone of that net on that layer that holds the probe point.
REDRAWN = [
    {"net": "/BAT-", "layer": "In1.Cu", "probe": (116.5, 101.0), "why": "the gauge's ground island, under the gauge where it "
     "stands now. Its strip north to Q6 is gone: a slot of 40 mm in the ground plane would be worse than a track "
     "(route.json, gauge-gnd)",
     "pts": [(153.8, 98.45), (157.9, 98.45), (157.9, 102.9), (153.8, 102.9)]},
    {"net": "/BAT+_RS", "layer": "F.Cu", "probe": (111.0, 97.4), "why": "joins R8 pad 2 to the four vias east of it. It ends "
     "0.65 mm short of the pad's south edge, where the sense tap leaves (PWR-70): south of the pad the tap has no "
     "other copper of its net beside it",
     "pts": [(159.1, 92.45), (162.3, 92.45), (162.3, 94.35), (160.3, 94.35), (160.3, 95.0), (159.1, 95.0)]},
    {"net": "/BAT+_RS", "layer": "In2.Cu", "probe": (112.0, 97.0), "why": "the block's width under the BMS instead of a strip "
     "of 1.7 mm: 2.6 A on half-ounce copper (PWR-60). West of it (x 153.35 to 154.35) and north-west of it (x 157.1 to "
     "158.75) the +3.3V plane passes: from the regulator to the right rail and the top of the board",
     "pts": [(154.6, 95.9), (159.0, 95.9), (159.0, 92.45), (162.35, 92.45), (162.35, 94.45), (160.6, 94.45),
             (160.6, 102.85), (154.6, 102.85)]},
    {"net": "Pack+", "layer": "F.Cu", "probe": (119.5, 100.5), "why": "reaches west to the three vias of the Pack+ strap, "
     "where Q3 stood",
     "pts": [(122.8, 101.99), (122.8, 101.0), (120.72, 101.0), (120.72, 99.44), (117.15, 99.44), (117.15, 102.6),
             (118.4, 102.6), (118.4, 101.99)]},
    {"net": "SYS", "layer": "In2.Cu", "probe": (140.0, 100.0), "why": "its leg ends at U19 pin 6 and C66, 2.3 mm further south",
     "pts": [(153.09, 113.9), (151.04, 113.9), (151.04, 101.61), (132.46, 101.61), (132.46, 98.73), (153.09, 98.73)]},
    {"net": "+3.3V", "layer": "F.Cu", "probe": (159.0, 110.0), "why": "the regulator's output with its capacitors, R76 and "
     "C25, where they stand now. The strip west to JP4 is gone (U19 stands in it): JP4 pad 3 has its own via",
     "pts": [(157.37, 109.99), (161.67, 109.99), (161.67, 117.55), (157.37, 117.55)]},
    {"net": "VBUS", "layer": "In2.Cu", "probe": (147.5, 115.0), "why": "see VBUS_IN2", "pts": VBUS_IN2},
    {"net": "/SW", "layer": "In2.Cu", "probe": (124.0, 98.0), "why": "the charger's switch node from the two vias under U5 "
     "straight to the three at the coil (Tanapat, 2026-11-23). On v3-reroute the vias of SCL, SDA and CHG_INT stood in a "
     "column across it and CHG_INT crossed it on this layer, so the coil current went round them through a pocket down "
     "to y 100.5; the three vias stand north of the coil now (route.json, u5-lines). The step down to y 99.35 under U5 "
     "is the way round the south of the chip's ground via; the east end goes 0.3 mm east with the coil (plan.py)",
     "pts": [(121.6, 97.26), (127.71, 97.26), (127.71, 98.75), (124.45, 98.75), (123.85, 99.35), (121.6, 99.35)]},
    {"net": "/SW", "layer": "F.Cu", "probe": (126.2, 97.5), "why": "joins the coil's SW pad to its three vias: 0.3 mm east "
     "with the coil, and its west edge at the pad's edge (it stood 0.13 mm west of it), since CHG_INT passes there",
     "pts": [(125.512, 98.4), (127.712, 98.4), (127.712, 96.76), (125.512, 96.76)]},
]

# Zones v3-reroute did not have.
ADDED = [{"name": "VBUS-In3", "net": "VBUS", "layer": "In3.Cu", "prio": 5, "clearance": 0.25, "minw": 0.25, "pts": pts}
         for pts in VBUS_IN3]

# Rule areas without a ban of their own, for the rules in the .kicad_dru.
NAMED_AREAS = [{"name": "vbus-corridor", "layers": ["In2.Cu"], "no": [], "pts": VBUS_RUN},
               {"name": "vbus-margin", "layers": ["In2.Cu"], "no": [], "pts": VBUS_MARGIN}]


def outline(z):
    o = z.Outline().Outline(0)
    return [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]


def holds(pts, p) -> bool:
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def read_old(old):
    zones, areas = [], []
    for z in old.Zones():
        pts = outline(z)
        layers = [NAMES[l] for l in z.GetLayerSet().Seq() if l in NAMES]
        if z.GetIsRuleArea():
            areas.append({"name": z.GetZoneName(), "layers": layers, "pts": pts,
                          "no": [k for k, v in (("tracks", z.GetDoNotAllowTracks()), ("vias", z.GetDoNotAllowVias()),
                                                ("pads", z.GetDoNotAllowPads()), ("pour", z.GetDoNotAllowZoneFills()),
                                                ("footprints", z.GetDoNotAllowFootprints())) if v]})
            continue
        for layer in layers:
            zones.append({"name": z.GetZoneName(), "net": z.GetNetname(), "layer": layer, "prio": z.GetAssignedPriority(),
                          "clearance": mm(z.GetLocalClearance()), "minw": mm(z.GetMinThickness()), "pts": pts})
    return zones, areas


def block_boxes(old, blocks):
    """For each block: its move, the box round its pads on v3-reroute, and the nets on its pads."""
    out = []
    for mv, refs in blocks:
        pads = [p for f in old.GetFootprints() if f.GetReference() in refs for p in f.Pads()]
        boxes = [pad_box(p) for p in pads]
        box = (min(b[0] for b in boxes) - BLOCK_MARGIN, min(b[1] for b in boxes) - BLOCK_MARGIN,
               max(b[2] for b in boxes) + BLOCK_MARGIN, max(b[3] for b in boxes) + BLOCK_MARGIN)
        out.append((mv, box, {p.GetNetname() for p in pads}, refs))
    return out


def plan(old, new):
    zones, areas = read_old(old)
    blocks = block_boxes(old, find_blocks(old, new)[0])
    out, used = [], set()
    for z in zones:
        hit = [i for i, r in enumerate(REDRAWN) if r["net"] == z["net"] and r["layer"] == z["layer"] and holds(z["pts"], r["probe"])]
        if hit:
            used.add(hit[0])
            out.append({**z, "pts": REDRAWN[hit[0]]["pts"], "how": "redrawn"})
            continue
        for mv, box, nets, _ in blocks:
            # a zone reaches past the pads it joins: half a millimetre more than the block's copper gets
            if z["net"] in nets and all(box[0] - 0.5 <= x <= box[2] + 0.5 and box[1] - 0.5 <= y <= box[3] + 0.5 for x, y in z["pts"]):
                out.append({**z, "pts": [mv(p) for p in z["pts"]], "how": "moved with its block"})
                break
        else:
            out.append({**z, "how": "as on v3-reroute"})
    out += [{**z, "how": "new"} for z in ADDED]
    if len(used) != len(REDRAWN):
        raise SystemExit(f"REDRAWN names zones v3-reroute does not have: {[REDRAWN[i]['net'] for i in range(len(REDRAWN)) if i not in used]}")

    keep = []
    for a in areas:
        if a["name"] == "gnss-antenna":
            keep.append(a)
        elif a["name"] == "l2-noplane":
            mv = next(mv for mv, _, _, refs in blocks if "L2" in refs)
            keep.append({**a, "pts": [mv(p) for p in a["pts"]]})
    return out, keep + NAMED_AREAS


def draw(board, zones, areas):
    for z in list(board.Zones()):
        if not z.GetIsRuleArea():
            board.Delete(z)

    def lset(names):
        s = pcbnew.LSET()
        for n in names:
            s.AddLayer(LAYERS[n])
        return s

    def points(z, pts):
        o = z.Outline()      # edit in place: ZONE.SetOutline() takes ownership of a Python polygon and crashes
        o.NewOutline()
        for x, y in pts:
            o.Append(nm(x), nm(y))

    for p in zones:
        z = pcbnew.ZONE(board)
        z.SetLayerSet(lset([p["layer"]]))
        z.SetNetCode(board.FindNet(p["net"]).GetNetCode())
        z.SetZoneName(p["name"])
        z.SetAssignedPriority(int(p["prio"]))
        z.SetLocalClearance(nm(p["clearance"]))     # a new ZONE defaults to 0.5 mm
        z.SetMinThickness(nm(p["minw"]))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(nm(0.25))
        z.SetThermalReliefSpokeWidth(nm(0.3))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        points(z, p["pts"])
        board.Add(z)
    for z in list(board.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() in {a["name"] for a in areas}:
            board.Delete(z)
    for a in areas:
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetLayerSet(lset(a["layers"]))
        z.SetZoneName(a["name"])
        z.SetDoNotAllowTracks("tracks" in a["no"])
        z.SetDoNotAllowPads("pads" in a["no"])
        z.SetDoNotAllowVias("vias" in a["no"])
        z.SetDoNotAllowZoneFills("pour" in a["no"])
        z.SetDoNotAllowFootprints("footprints" in a["no"])
        points(z, a["pts"])
        board.Add(z)


def main() -> int:
    board_path, old_path = sys.argv[1], sys.argv[2]
    new, old = pcbnew.LoadBoard(board_path), pcbnew.LoadBoard(old_path)
    zones, areas = plan(old, new)
    draw(new, zones, areas)
    pcbnew.SaveBoard(board_path, new)
    rnd = lambda pts: [[round(x, 3), round(y, 3)] for x, y in pts]
    (HERE / "planes.json").write_text(json.dumps(
        {"zones": [{**z, "pts": rnd(z["pts"])} for z in zones], "rule_areas": [{**a, "pts": rnd(a["pts"])} for a in areas]}, indent=1))
    for z in zones:
        if z["how"] != "as on v3-reroute":
            print(f"  {z['how']:22s} {z['net']:16s} {z['layer']:7s} {z['name']}")
    print(f"{len(zones)} zones, {len(areas)} rule areas drawn")
    return 0


if __name__ == "__main__":
    sys.exit(main())

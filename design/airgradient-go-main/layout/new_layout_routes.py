#!/usr/bin/env python3
"""Hand routes of the new layout: writes route.json for pcb_route.py (branch v3-fixed-parts, 2026-11-20 and 21).

Drawn here: what the move of the BMS and of the DC/DC converter changed, the lines through the two rails beside the
cell (where the order of the lanes decides whether they can leave the rail), and the pads of U22 that stand over
the VBUS strip. Everything else is the copper of v3-reroute (new_layout_copper.py) or a join of
new_layout_join.py. Currents: the cell fuse F2 holds 2.6 A, the
charger takes 2.27 A from USB (R-V3-21). Widths from PWR-60 (1 oz outer: 2 A needs 0.78 mm for 10 K),
vias from PWR-52 (1 A a via, never fewer than two).

Coordinates here are board mm as KiCad shows them; route.json is local (minus the outline's corner).

usage: python3 new_layout_routes.py        (writes route.json beside this file)
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGIN = (100.511559, 58.790008)        # pcb_route.py's origin: the top-left corner of the outline's centre lines

GROUPS: dict[str, dict] = {}


def loc(p):
    return [round(p[0] - ORIGIN[0], 4), round(p[1] - ORIGIN[1], 4)]


def group(name: str, why: str) -> str:
    GROUPS[name] = {"_why": why, "tracks": [], "vias": []}
    return name


def track(g: str, net: str, layer: str, width: float, pts) -> None:
    GROUPS[g]["tracks"].append({"net": net, "layer": layer, "width": width, "path": [loc(p) for p in pts]})


def via(g: str, net: str, at, size: float = 0.6, drill: float = 0.3) -> None:
    GROUPS[g]["vias"].append({"net": net, "at": loc(at), "size": size, "drill": drill})


BT1_PLUS = (161.2008, 82.3215)
R8_1, R8_2 = (156.537, 94.772), (159.462, 94.772)

g = group("bat-plus",
          "BAT+ from the contact to the sense resistor R8: 15 mm (81 mm on v3-reroute). B.Cu 1.25 mm as before round the "
          "contact (C75 and C82 stand below the pad on F.Cu; the strap passes 0.9 mm east of the clip plate), then three "
          "0.6/0.3 vias north-west of R8 pad 1, outside the pad (v3-reroute had two half inside it), and 1.1 mm of F.Cu "
          "into the pad's north edge. The vias stand west of x 156.9 so that the +3.3V plane on In2 keeps a neck of "
          "1.6 mm between them and the BAT+_RS island: it is the only way of +3.3V from the regulator to the top of the "
          "board. The current enters R8 from the north; the sense row (R5, R9, C5, C10) leaves pad 1 to the south, as it "
          "did. R6, which feeds the gauge's BAT pin (no current), hangs on that row by 0.2 mm of F.Cu.")
track(g, "/BAT+", "B.Cu", 1.25, [BT1_PLUS, (161.2008, 90.6), (159.0508, 92.75), (154.837, 92.75)])
for x in (154.837, 155.687, 156.537):
    via(g, "/BAT+", (x, 92.75))
track(g, "/BAT+", "F.Cu", 1.2, [(154.837, 92.75), (155.687, 92.75)])
track(g, "/BAT+", "F.Cu", 1.2, [(155.687, 92.75), (156.537, 92.75)])
track(g, "/BAT+", "F.Cu", 1.1, [(156.537, 92.75), R8_1])
track(g, "/BAT+", "F.Cu", 0.2, [(154.665, 96.322), (152.5, 96.322), (152.15, 96.672), (152.15, 102.112), (153.41, 103.372)])

g = group("bat-rs",
          "BAT+_RS from R8 pad 2 to Q3: four 0.5/0.3 vias east of the pad into the In2 island (new_layout_planes.py), joined "
          "to the pad's east and north edges by an F.Cu zone and by 0.5 mm tracks (on v3-reroute the sense tap and the "
          "current shared one zone; the tap is the group bat-rs-sense now).")
for at in ((160.75, 93.0), (161.5, 93.0), (160.75, 93.75), (161.5, 93.75)):
    via(g, "/BAT+_RS", at, 0.5, 0.3)
# the zone's job once more as tracks (drawn for the Freerouting trial, which does not see an F.Cu zone; they stay as
# the pad's solid link to its vias)
track(g, "/BAT+_RS", "F.Cu", 0.5, [R8_2, (160.484, 93.75), (160.75, 93.75)])
track(g, "/BAT+_RS", "F.Cu", 0.5, [(160.75, 93.75), (161.5, 93.75)])
track(g, "/BAT+_RS", "F.Cu", 0.5, [(160.75, 93.75), (160.75, 93.0)])
track(g, "/BAT+_RS", "F.Cu", 0.5, [(160.75, 93.0), (161.5, 93.0)])

g = group("bat-rs-sense",
          "PWR-70: the sense tap of BAT+_RS (C73, and R12 to the gauge's SRP pin) is its own 0.2 mm track from the south "
          "side of R8 pad 2. The current leaves the pad on its north and east side (group bat-rs).")
track(g, "/BAT+_RS", "F.Cu", 0.2, [R8_2, (159.33, 94.904), (159.33, 96.382)])
track(g, "/BAT+_RS", "F.Cu", 0.2, [(159.33, 96.382), (159.27, 96.322), (158.385, 96.322)])

g = group("pack-plus",
          "Pack+ from Q3 to the charger's BAT pin, 2 A of charge current. Q3 ball A2 with R13 and C72: F.Cu 1.0 mm to three "
          "0.6/0.3 vias where the board is free east of C38. Ball C2, west of the gate ball: its own two vias. B.Cu 1.25 mm "
          "south of the two ground vias of C38 (the converter's input capacitor keeps them), then 1.5 mm west under the "
          "cable area of CN1 (the way the BAT+ strap took on v3-reroute, 1.0 mm there), 1.0 mm past the charger's "
          "capacitors, three vias into the F.Cu zone at C22 and U5 pin 8. 47 mm, about 16 mOhm.")
track(g, "Pack+", "F.Cu", 1.0, [(159.33, 102.932), (160.0, 103.602), (160.0, 104.6)])
track(g, "Pack+", "F.Cu", 1.0, [(160.0, 104.6), (160.9, 104.6)])
track(g, "Pack+", "F.Cu", 1.0, [(160.9, 104.6), (161.8, 104.6)])
for x in (160.0, 160.9, 161.8):
    via(g, "Pack+", (x, 104.6))
track(g, "Pack+", "B.Cu", 1.25, [(161.8, 104.6), (160.9, 104.6)])
track(g, "Pack+", "B.Cu", 1.25, [(160.9, 104.6), (160.0, 104.6)])
track(g, "Pack+", "B.Cu", 1.25, [(160.0, 104.6), (158.5, 106.1), (155.45, 106.1)])
track(g, "Pack+", "B.Cu", 1.25, [(155.45, 106.1), (154.8, 106.1)])
track(g, "Pack+", "B.Cu", 1.25, [(154.8, 106.1), (152.6, 106.1), (151.1, 104.6), (149.6, 104.6)])
track(g, "Pack+", "B.Cu", 1.5, [(149.6, 104.6), (148.4, 103.4), (128.2, 103.4)])
track(g, "Pack+", "B.Cu", 1.0, [(128.2, 103.4), (118.6, 103.4), (117.6, 102.4), (117.6, 100.3)])
for y in (100.3, 101.2, 102.1):
    via(g, "Pack+", (117.6, y))
# through the neck of the F.Cu zone (0.6 mm between the QON track and the vias of PMID_GD, REGN and QON) to C22: the
# zone's job once more as a track (drawn for the Freerouting trial; it stays as the solid link through the neck)
track(g, "Pack+", "F.Cu", 0.4, [(117.6, 101.2), (117.855, 101.455), (122.2316, 101.455)])
track(g, "Pack+", "F.Cu", 0.3, [(155.86, 103.067), (155.45, 103.477), (155.45, 103.75)])
track(g, "Pack+", "F.Cu", 0.5, [(155.45, 103.75), (154.8, 103.75)])
for x in (155.45, 154.8):
    via(g, "Pack+", (x, 103.75), 0.5, 0.3)
    track(g, "Pack+", "B.Cu", 0.5, [(x, 103.75), (x, 106.1)])

g = group("usb-in",
          "The unfused supply from USB1's west VBUS pad to F1, on F.Cu as before (RT-04). JP3 stands where the track ran, "
          "and east of JP3 lie the vias of the D+/D- pair, so it goes round the west and north of the jumper, between it "
          "and TF1's shield pad (0.3 mm to each), 0.6 mm wide (0.5 before) because it is twice as long as the east pad's.")
track(g, "Net-(F1-Pad1)", "F.Cu", 0.6, [(150.6616, 129.9), (149.9, 129.1384), (149.9, 126.1),
                                        (150.65, 125.35), (152.642, 125.35), (153.642, 126.35), (153.642, 127.59)])

g = group("vbus-stitch",
          "VBUS runs on In2 and on In3, on In3 in four pieces (new_layout_planes.py). Vias join the two layers at the "
          "ends of the pieces: where the piece at the charger ends before the gauge's lines (four, in the one place of "
          "that leg that is free on F.Cu, In3 and B.Cu: between the BAT+_RS line on B.Cu and the gauge's ground "
          "reference on In3), at the west end of the piece under the cable area, at the opening for the signals "
          "(x 143.2), and on each side of the opening for the switched rail (y 118.9 to 120.9): between U16 pad 1 and "
          "TF1's shield pad in the north, under TF1's body in the south. At the charger, at R35/R46 and at F1 the vias "
          "of the F.Cu zones do it.")
for at in ((130.4, 97.85), (131.05, 97.85), (130.4, 98.5), (131.05, 98.5),
           (132.7, 102.1), (133.4, 102.1), (134.1, 102.1), (142.3, 102.0), (142.9, 102.0),
           (146.95, 118.3), (147.6, 118.3), (147.0, 121.5), (147.95, 121.5)):
    via(g, "VBUS", at, 0.5, 0.3)

g = group("sys",
          "SYS at the DC/DC end: three vias from the In2 strip up into the F.Cu zone at U19 pin 6 and C66. The three of "
          "v3-reroute stood where R32 and C66 stand now.")
for x in (151.5, 152.15, 152.8):
    via(g, "SYS", (x, 113.4), 0.5, 0.3)

g = group("u5-ts",
          "The charger's TS line at R18: its via stood south of R18 inside the F.Cu zone of SYS, and with C23 in its new "
          "place the two cut that zone off from its In2 vias. The via is on the F.Cu lane north-west of R18 now, 2.5 mm "
          "further from the switch node (PWR-14), and the line runs on B.Cu east of the TS_BIAS via to its old track at "
          "y 101.265.")
via(g, "Net-(U5-TS)", (127.9516, 95.4771), 0.5, 0.3)
track(g, "Net-(U5-TS)", "B.Cu", 0.25, [(127.9516, 95.4771), (128.5787, 95.4771), (129.4, 96.2984), (129.4, 100.4),
                                       (128.535, 101.265), (127.2183, 101.265)])

g = group("s12-supply",
          "The via of the S12's supply stood in the middle of the VBUS strip. It stands at the east end of U16 pad 2 now, "
          "0.06 mm clear of the strip, behind C50 as seen from the jumper.")
via(g, "VDD_S12", (148.92, 113.75), 0.5, 0.3)
track(g, "VDD_S12", "F.Cu", 0.25, [(148.2216, 114.53), (148.2216, 114.4484), (148.92, 113.75)])

g = group("gauge-lines",
          "The gauge's three lines to the west side of the board, 0.15 mm at 0.45 mm pitch: BAT- (its ground reference, "
          "tied to the rest of BAT- at Q6 by this one track of 0.2 mm: the gauge draws under 1 mA, the cell's return "
          "current stays in the ground planes and NT1), and TS and REG25 to the thermistor NTC2 at the cell's minus "
          "contact. Their vias stand north-west of the BMS, outside the neck that the +3.3V plane has on In2 west of the "
          "BAT+_RS island; on F.Cu they come up the block's west side as lanes (REG25, TS, and the BAT+ feed of R6 west of "
          "them). From the BMS to the west end of the cut-out's tab they run on B.Cu, past U11's pads and the slot and "
          "0.45 mm and more below the tab: B.Cu has the Pack+ strap across it there anyway, and In3 stays open for the "
          "signals that come down the right rail. West of the tab they go down to In3, between the planes In2 and In4: "
          "round the south-east corner of the charger (PWR-14: not under its switch node, the lanes keep out of x 120.8 to "
          "128.3, y 95.5 to 102.2), BAT- north to the via at NT1 and Q6, the other two on to the left rail and up it "
          "under the minus contact, where no clip can reach an inner layer. The order of the lanes (BAT-, TS, REG25 from "
          "the north) is the one in which none crosses another.")
via(g, "/BAT-", (153.45, 97.0), 0.5, 0.3)
# to the corner of v3-reroute's track between C26 and C13, which it meets square
track(g, "/BAT-", "F.Cu", 0.25, [(153.45, 97.0), (153.45, 97.4508), (153.9996, 98.0004)])
track(g, "/BAT-", "B.Cu", 0.2, [(153.45, 97.0), (151.15, 94.7), (147.7, 94.7), (146.6, 95.8), (146.6, 97.4), (146.2, 97.8),
                                (132.85, 97.8)])
via(g, "/BAT-", (132.85, 97.8), 0.4, 0.2)
track(g, "/BAT-", "In3.Cu", 0.2, [(132.85, 97.8), (127.75, 102.9), (118.8716, 102.9), (118.2216, 102.25), (118.2216, 94.01)])
via(g, "Net-(U3-TS)", (152.55, 96.95), 0.4, 0.2)
track(g, "Net-(U3-TS)", "F.Cu", 0.15, [(154.365, 100.072), (153.587, 100.85), (152.85, 100.85), (152.55, 100.55), (152.55, 96.95)])
track(g, "Net-(U3-TS)", "B.Cu", 0.15, [(152.55, 96.95), (151.15, 98.35), (149.65, 98.35), (149.4, 98.6), (147.0, 98.6),
                                       (146.65, 98.25), (133.5, 98.25)])
via(g, "Net-(U3-TS)", (133.5, 98.25), 0.4, 0.2)
track(g, "Net-(U3-TS)", "In3.Cu", 0.15, [(133.5, 98.25), (132.95, 98.25), (127.9, 103.3), (115.4, 103.3), (104.65, 92.55),
                                         (104.65, 77.0204), (103.9296, 76.3)])
via(g, "Net-(U3-REG25)", (152.95, 97.45), 0.4, 0.2)
track(g, "Net-(U3-REG25)", "F.Cu", 0.15, [(153.45, 100.062), (153.15, 100.062), (152.95, 99.862), (152.95, 97.45)])
track(g, "Net-(U3-REG25)", "B.Cu", 0.15, [(152.95, 97.45), (152.95, 98.35), (151.15, 100.15), (148.05, 100.15), (146.6, 98.7),
                                          (134.15, 98.7)])
via(g, "Net-(U3-REG25)", (134.15, 98.7), 0.4, 0.2)
track(g, "Net-(U3-REG25)", "In3.Cu", 0.15, [(134.15, 98.7), (133.0, 98.7), (128.05, 103.65), (115.25, 103.65), (104.4, 92.8),
                                            (104.4, 78.9704), (103.9296, 78.5)])
# NTC2 on the bottom side lies under the five ePaper lanes of F.Cu: its vias stand between it and NTC1
for net, pad, at in (("Net-(U3-REG25)", (104.5996, 77.83), (103.9296, 78.5)), ("Net-(U3-TS)", (104.5996, 76.97), (103.9296, 76.3))):
    via(g, net, at, 0.4, 0.2)
    track(g, net, "B.Cu", 0.15, [pad, at])

g = group("ntc1",
          "The charger's thermistor line from R18 to NTC1 at the cell's minus contact: F.Cu 0.3 mm inside the south edge "
          "of the cell cut-out, where v3-reroute had it, to a via west of NT1 (it stands in the battery-return zone of "
          "In2, 3.9 mm wide there, as the via of v3-reroute did), then In3 south of the holder's hole. Up the left rail "
          "it goes on B.Cu, from a via south of the rail to NTC1's pad, which is on that side: the gauge's two lines "
          "already end west of the rail on In3, and a third line beside them that turns east south of the rail shuts "
          "In3 off between the rail and the rest of the board, which the sensor rail needs (group sensor-rail). The line "
          "lies under the minus clip plate for 5.2 mm, as a thermistor line did on v3-reroute (R-V3-42, open point): a "
          "clip that reaches it pulls TS to the cell's minus, which the charger reads as too hot and stops.")
# the F.Cu lane itself is v3-reroute's copper (new_layout_copper.py carries it); it ends at (116.35, 92.25)
track(g, "Net-(U5-TS)", "F.Cu", 0.15, [(116.35, 92.25), (116.3, 92.3), (116.3, 92.45)])
via(g, "Net-(U5-TS)", (116.3, 92.45), 0.4, 0.2)
track(g, "Net-(U5-TS)", "In3.Cu", 0.15, [(116.3, 92.45), (114.0, 94.75), (111.45, 94.75), (110.9, 95.3), (110.9, 97.2)])
via(g, "Net-(U5-TS)", (110.9, 97.2), 0.4, 0.2)
track(g, "Net-(U5-TS)", "B.Cu", 0.15, [(110.9, 97.2), (109.8, 97.2), (105.0, 92.4), (105.0, 80.4), (103.1996, 78.5996),
                                       (103.1996, 77.83)])
# NTC1's ground via: north-west of pad 2, clear of the INT lane that passes on F.Cu at x 103.5 (pcb_route.py's spot
# for it stood in that lane)
via(g, "GND", (103.0, 76.2), 0.5, 0.3)
track(g, "GND", "B.Cu", 0.2, [(103.1996, 76.97), (103.0, 76.7704), (103.0, 76.2)])

g = group("sensor-rail",
          "VDD_SW has In3 (R-V3-41), but in both rails In3 now carries signal lines, and the pour no longer joins the "
          "jumpers north of the cell (JP5 for the GNSS, JP6) to the load switch. So the rail gets a track of its own "
          "through the left rail, 0.3 mm on In3 between the gauge's lines and the cut-out, past the holder's hole "
          "(0.27 mm from it) to a via south of the rail; 0.4 mm of B.Cu carries it over the gauge's two lines to a via "
          "in the pour of the board's south-west part. The pour fills in beside the track.")
track(g, "VDD_SW", "In3.Cu", 0.3, [(105.3, 74.5), (105.3, 92.3), (111.6, 98.6)])
via(g, "VDD_SW", (111.6, 98.6), 0.5, 0.3)
track(g, "VDD_SW", "B.Cu", 0.4, [(111.6, 98.6), (110.4, 99.8)])
via(g, "VDD_SW", (110.4, 99.8), 0.5, 0.3)

g = group("bms-local",
          "C72 to C73, the series pair across Q3: on v3-reroute 0.25 mm on the far side of the gate vias; turned with the "
          "block it would lie 0.18 mm from the notch in the east edge. Now 0.15 mm, 0.28 mm from the edge and 0.1 mm "
          "from the vias.")
# from the end of v3-reroute's stub at C73 to the end of its stub at C72 (the two stubs differ by 0.036 mm)
track(g, "Net-(C72-Pad2)", "F.Cu", 0.15, [(159.7796, 97.342), (160.4496, 98.012), (160.4496, 101.338), (159.8156, 101.972)])

g = group("u5-i2c",
          "The charger's SDA and SCL run as on v3-reroute: from U5 on B.Cu north-west round the charger to where the gauge "
          "stood, and from the gauge's two vias on In2 under the Pack+ strap to the vias south of it, from which the rest "
          "of the bus hangs. The carried copper has the two ends; the middle (inside the block that moved away with the "
          "gauge) and the two vias, 0.3 mm west of the strap, are drawn here, each point as it was.")
track(g, "/SDA", "B.Cu", 0.15, [(115.62, 96.94), (115.62, 100.0), (116.46, 100.84), (116.62, 100.84)])
via(g, "/SDA", (116.62, 100.84), 0.4, 0.2)
track(g, "/SDA", "In2.Cu", 0.15, [(116.62, 100.84), (116.62, 100.93), (115.65, 101.9), (115.65, 104.2)])
track(g, "/SCL", "B.Cu", 0.15, [(115.322, 96.84), (115.322, 101.29), (116.172, 102.14), (116.41, 102.14)])
via(g, "/SCL", (116.41, 102.14), 0.4, 0.2)
track(g, "/SCL", "In2.Cu", 0.15, [(116.41, 102.14), (116.05, 102.5), (116.05, 104.1)])

U5_SCL, U5_SDA, U5_INT, U5_CE = (123.8616, 97.89), (123.8616, 98.29), (123.8616, 98.69), (123.8216, 97.44)   # pads 13, 12, 11, 14
VIA_SCL, VIA_SDA, VIA_INT = (125.89, 95.38), (126.5, 95.55), (126.95, 95.98)

g = group("u5-lines",
          "SCL, SDA and CHG_INT at the charger (Tanapat, 2026-11-23: the vias go up north of the coil and the SW island "
          "runs straight). Their vias stood in a column between U5's east pads and the coil, across the In2 island that "
          "carries the coil current from the chip to L1, and CHG_INT went north through that island on In2: the island "
          "went round them, 9.4 mOhm from pin 16 to the coil, a quarter of the coil's own 35 mOhm, where TI asks for a "
          "wide trace whose resistance is negligible against the coil's (SLUSEG4C 11.1 item 5). "
          "Now the three leave their pads east on F.Cu, go up between U5 and the coil (0.3 mm further east, plan.py) "
          "at x 124.53, 124.83 and 125.13 in the order of the pads, turn north-east 0.28 mm apart past the corner of "
          "the coil's SW pad, and fan out to their vias north of the coil: SCL's below R4, SDA's and CHG_INT's east of "
          "it, each line passing south of the via before it. CE, the pad above the three, leaves its pad to the north "
          "and keeps west of them to R4 (it ran at x 124.92, where they go up). From the vias SCL goes west on B.Cu to "
          "its old diagonal, SDA west at y 96.05 (south of SCL's via and of the PMID via) to the end of its old one, "
          "and CHG_INT east on In2 to its old track at (128.2, 96.35). The three still cross the island, as their pads lie "
          "over it: on F.Cu for 1.3 to 2.7 mm, with the ground plane of In1 between (before: under it on B.Cu, and their "
          "vias through it). "
          "Item 8 of the same section (SDA and SCL away from the SW node) gives no distance: beside the coil's SW pad "
          "SDA keeps 0.5 mm and SCL 0.9 mm, CHG_INT, the outer lane, 0.23 mm, all three over the ground plane of In1.")
track(g, "/CE", "F.Cu", 0.15, [U5_CE, (124.02, 97.44), (124.15, 97.31), (124.15, 96.13), (125.3816, 94.8984), (125.3816, 94.76)])
track(g, "/SCL", "F.Cu", 0.15, [U5_SCL, (124.38, 97.89), (124.53, 97.74), (124.53, 96.146), (125.296, 95.38), VIA_SCL])
track(g, "/SDA", "F.Cu", 0.15, [U5_SDA, (124.68, 98.29), (124.83, 98.14), (124.83, 96.242), (125.242, 95.83), (126.22, 95.83), VIA_SDA])
track(g, "/CHG_INT", "F.Cu", 0.15, [U5_INT, (124.98, 98.69), (125.13, 98.54), (125.13, 96.338), (125.368, 96.1), (126.83, 96.1), VIA_INT])
for net, at in (("/SCL", VIA_SCL), ("/SDA", VIA_SDA), ("/CHG_INT", VIA_INT)):
    via(g, net, at, 0.5, 0.3)
track(g, "/SCL", "B.Cu", 0.175, [VIA_SCL, (123.162, 95.38), (121.872, 94.09)])
track(g, "/SDA", "B.Cu", 0.175, [VIA_SDA, (126.0, 96.05), (122.33, 96.05), (122.02, 95.74)])
track(g, "/CHG_INT", "In2.Cu", 0.15, [VIA_INT, (127.83, 95.98), (128.2, 96.35)])

g = group("sw-coil",
          "The coil's end of the switch node: the three 0.5/0.3 vias between L1's pads, from the F.Cu zone at pad 1 down "
          "to the In2 island, as on v3-reroute and 0.3 mm east with the coil (a plane via is not carried when its pad "
          "moved alone). The ground link of R19 pad 1 (it stands over the VBUS strip, where no via may be) passed "
          "between the coil and R18; with the coil 0.3 mm nearer it is drawn here, 0.13 mm from the coil's pad and from "
          "R18's: the same way to R4 pad 1 as the joiner had found, 0.27 mm further east beside the coil.")
for x in (125.9, 126.6848, 127.5516):
    via(g, "/SW", (x, 97.94), 0.5, 0.3)
track(g, "GND", "F.Cu", 0.15, [(126.4016, 94.76), (127.92, 96.2784), (127.92, 96.87), (128.05, 97.0), (128.9, 97.0),
                               (129.35, 97.45), (129.4016, 97.52)])

g = group("uart-fan",
          "The UART series resistors R74 and R75 stand in a column: the MCU side leaves the two inner pads to the west on "
          "F.Cu. The GNSS side comes on In3 through the opening of the VBUS strip and surfaces beside the two outer pads: "
          "MCU_TX north-west of R74 pad 2, MCU_RX south-west of R75 pad 1. Both vias stand south of the VBUS strip of In2 "
          "(y 105) and west of it (x 146.34).")
via(g, "/MCU_TX", (144.75, 105.55), 0.4, 0.2)
track(g, "/MCU_TX", "F.Cu", 0.15, [(144.75, 105.55), (145.29, 106.09), (145.5996, 106.09)])
via(g, "/MCU_RX", (144.9, 110.0), 0.4, 0.2)
track(g, "/MCU_RX", "F.Cu", 0.15, [(144.9, 110.0), (144.9, 109.9096), (145.5996, 109.21)])

g = group("rail-east",
          "Five lines go down the right rail, drawn here from west of the rail's entrance to the BMS, where they fan out "
          "in the order they need further on, so that none crosses another. "
          "The entrance is one gap: between the antenna keep-out's slanted side (x - y = 87.07) and the holder's "
          "locating hole (2.04 mm at 155.47, 71.15) there is 0.92 mm of board, which is three tracks of 0.15 mm on a "
          "layer. v3-reroute has its three there on In2 (LED4's supply and two colours). In3 takes the lines with fast "
          "edges, between two planes beside the antenna: from the keep-out inwards the GNSS's data to the MCU, the MCU's "
          "data to the GNSS, and the display's reset. F.Cu takes SDA and SCL, whose edges are slow (100 kOhm pull-ups): "
          "they come along the cut-out's north edge, south of the GNSS module, and turn up west of the hole. "
          "West of the gap the three of In3 pass between two ground vias of the GNSS input; the southern one moves "
          "0.12 mm south for it, so that the three keep 0.13 mm there. In the rail the lanes stand at x 157.9, 158.16 and "
          "158.42; LED4's red via moves 0.1 mm east, in line with its two neighbours, for the third. "
          "At the south end the three of In3 turn south-west one after the other and pass south-east of the gauge's "
          "three vias; SDA and SCL go on between the pads of R8, change to In3 there, and end on the gauge's two vias. "
          "No line is on B.Cu under the BAT+ clip plate, where SDA and SCL lay on v3-reroute (R-V3-42, open point).")
via(g, "GND", (153.4616, 69.87), 0.45, 0.2)
via(g, "/LED_4_R", (158.8, 72.8), 0.4, 0.2)
track(g, "/LED_4_R", "In2.Cu", 0.15, [(157.7515, 72.8), (158.8, 72.8)])
track(g, "/LED_4_R", "B.Cu", 0.15, [(158.8, 72.8), (158.35, 72.35)])
# In the gap the lanes are 0.26 mm apart, measured across (x - y = 86.95, 86.58, 86.21): 0.11 mm between them, the
# outer one's edge on the keep-out's side, the inner one 0.24 mm from the hole.
# South of the rail the three fan out (x + y = 251.1, 251.5, 251.9, which clears the gauge's ground via at
# (153.45, 97.0) by 0.135 mm), step 0.2 to 0.28 mm west to pass between U11's pads 2 and 3 (250.90, 251.26, 251.62:
# 0.11 mm to pad 2, 0.125 mm to pad 3), and step west again under U22 to reach their vias through the opening the
# VBUS strip has on In3: the reset passes north-west of R74's via, the two UART lines end at R74 and R75.
track(g, "/MCU_RX", "In3.Cu", 0.15, [(152.9, 68.88), (153.80, 68.88), (154.22, 69.3), (156.25, 69.3), (158.42, 71.47),
                                     (158.42, 93.48), (152.6, 99.3), (152.32, 99.3), (149.3, 102.32), (148.88, 102.32),
                                     (144.9, 106.3), (144.9, 110.0)])
track(g, "/MCU_TX", "In3.Cu", 0.15, [(152.9, 69.16), (153.71, 69.16), (154.10, 69.55), (156.13, 69.55), (158.16, 71.58),
                                     (158.16, 93.34), (152.6, 98.9), (152.36, 98.9), (149.3, 101.96), (148.88, 101.96),
                                     (145.29, 105.55), (144.75, 105.55)])
track(g, "/ePaper RES", "In3.Cu", 0.15, [(152.9, 69.44), (153.62, 69.44), (154.01, 69.83), (156.04, 69.83),
                                         (157.9, 71.69), (157.9, 93.2), (152.6, 98.5), (152.4, 98.5), (149.3, 101.6),
                                         (148.15, 101.6), (142.0, 107.75), (142.0, 111.05), (141.984, 111.12)])
GAUGE_SDA, GAUGE_SCL = (156.2596, 100.7704), (154.9596, 100.5604)       # the gauge's two vias, from v3-reroute
track(g, "/SDA", "F.Cu", 0.15, [(150.9, 71.15), (153.15, 71.15), (154.75, 69.55), (156.13, 69.55), (158.16, 71.58),
                                (158.16, 94.3), (158.3, 94.44), (158.3, 94.6)])
via(g, "/SDA", (158.3, 94.6), 0.4, 0.2)
track(g, "/SDA", "In3.Cu", 0.15, [(158.3, 94.6), (158.3, 98.7296), GAUGE_SDA])
track(g, "/SCL", "F.Cu", 0.15, [(150.9, 71.42), (153.26, 71.42), (154.85, 69.83), (156.04, 69.83), (157.9, 71.69),
                                (157.9, 95.25)])
via(g, "/SCL", (157.9, 95.25), 0.4, 0.2)
track(g, "/SCL", "In3.Cu", 0.15, [(157.9, 95.25), (157.9, 97.62), GAUGE_SCL])

g = group("u9-feed",
          "Pack+ for U9, the regulator of the GNSS's backup supply (microamperes). It cannot take the left rail: the "
          "charger's thermistor line closes In3 south of it, and the display's five lines fill F.Cu. So it takes the "
          "third lane of B.Cu in the gap of the right rail (LED4's blue line and PRTRG have the other two), goes round "
          "the west side of LED4's pads, changes to In3 before the BAT+ clip plate and runs down the rail east of the "
          "three lines of 'rail-east', to a via on the Pack+ strap south of the BMS. v3-reroute had it on In2.")
track(g, "Pack+", "B.Cu", 0.15, [(152.6, 71.4), (153.3, 71.4), (154.0, 70.7), (154.0, 70.0), (154.17, 69.83),
                                 (156.04, 69.83), (157.3, 71.09), (157.3, 72.7), (158.5, 73.9), (158.8, 73.9)])
via(g, "Pack+", (158.8, 73.9), 0.4, 0.2)
track(g, "Pack+", "In3.Cu", 0.15, [(158.8, 73.9), (158.8, 103.4), (158.95, 103.55), (158.95, 105.65)])
via(g, "Pack+", (158.95, 105.65), 0.5, 0.3)

g = group("prtrg",
          "PRTRG keeps v3-reroute's way on B.Cu through the gap and round the east side of LED4. Its via stood where "
          "Pack+ now comes down the rail: it moves 0.65 mm east, to the corner of its B.Cu track, and the line goes "
          "down the rail on In3 east of Pack+, past the Pack+ strap's via.")
via(g, "/PRTRG", (159.6, 75.45), 0.5, 0.3)
track(g, "/PRTRG", "In3.Cu", 0.15, [(159.6, 75.45), (159.4, 75.65), (159.4, 105.9), (159.0, 106.3)])

g = group("co-supply",
          "VDD_CO at U22 (the CO read-out, not fitted). U22 stands over the VBUS strip, where no via of another net may "
          "be: a supply track round the part on F.Cu shuts the pads of both columns in. So pads 6 and 11 get the supply "
          "on B.Cu, under the part and north of the Pack+ strap, from a via east of the strip; on F.Cu that via joins "
          "C76 and R70 by one track south of the part, which leaves both pad columns open.")
track(g, "VDD_CO", "F.Cu", 0.2, [(146.61, 104.9), (147.72, 104.9)])
track(g, "VDD_CO", "F.Cu", 0.2, [(147.72, 104.9), (147.72, 104.55), (148.02, 104.25), (150.0, 104.25), (150.5, 103.75), (150.5, 103.25)])
via(g, "VDD_CO", (150.5, 103.25), 0.4, 0.2)
track(g, "VDD_CO", "B.Cu", 0.2, [(150.5, 103.25), (149.85, 102.6), (149.85, 100.65), (149.75, 100.55)])
via(g, "VDD_CO", (149.75, 100.55), 0.4, 0.2)
track(g, "VDD_CO", "F.Cu", 0.15, [(149.11, 100.5), (149.7, 100.5), (149.75, 100.55)])
track(g, "VDD_CO", "B.Cu", 0.2, [(149.75, 100.55), (149.1, 101.2), (144.15, 101.2), (144.1, 101.25)])
via(g, "VDD_CO", (144.1, 101.25), 0.4, 0.2)
track(g, "VDD_CO", "F.Cu", 0.15, [(145.29, 101.5), (144.35, 101.5), (144.1, 101.25)])

g = group("pour-links",
          "C45 and L3, the supply of the display's boost converter, hung on the +3.3V plane by a via that reaches In2 "
          "between the LED lanes, a strip that a via of the GNSS's data line now cuts: 1.6 mm of F.Cu joins C45 to JP5 "
          "pad 3, whose via is on the plane north of the lanes.")
track(g, "+3.3V", "F.Cu", 0.3, [(137.98, 62.0), (137.98, 60.2), (137.95, 59.9)])

g = group("co-ground",
          "Ground at U22 and C76 (not fitted). U22's pads 1 and 7 join its centre pad; the centre pad gets one via in "
          "its north part, which is north of the VBUS strip (the strip begins at y 101.7, the via stands at 100.6). C76 "
          "goes to the ground via south of it, which is v3-reroute's.")
track(g, "GND", "F.Cu", 0.2, [(149.11, 103.0), (148.4, 103.0)])
track(g, "GND", "F.Cu", 0.2, [(148.4, 100.0), (149.11, 100.0)])
via(g, "GND", (147.2, 100.6), 0.4, 0.2)
track(g, "GND", "F.Cu", 0.2, [(148.68, 104.9), (148.91, 105.13), (148.91, 106.55)])

g = group("co-analog",
          "U22's reference and electrode pins (not fitted), by hand because the order of the pads does not match the "
          "order of C77 and R69 north of the part: C1 and C2 go north on F.Cu in the order of their pads; the working "
          "electrode, the pad below them, changes to B.Cu north of the VBUS strip and comes up beside R69 from under "
          "the part; the sense line goes from R69 east to U11, south of the slot.")
track(g, "Net-(U22-WE)", "F.Cu", 0.15, [(145.29, 102.0), (144.25, 102.0), (143.65, 101.4), (143.65, 100.9)])
via(g, "Net-(U22-WE)", (143.65, 100.9), 0.4, 0.2)
track(g, "Net-(U22-WE)", "B.Cu", 0.15, [(143.65, 100.9), (145.35, 99.2), (145.94, 99.2)])
via(g, "Net-(U22-WE)", (145.94, 99.2), 0.4, 0.2)
track(g, "Net-(U22-WE)", "F.Cu", 0.15, [(145.94, 99.2), (145.49, 98.75), (145.49, 98.4)])
# C1 turns in to C77 south of the board's inner corner at (144.06, 96.85): 0.4 mm from the edge
track(g, "Net-(U22-C1)", "F.Cu", 0.15, [(145.29, 101.0), (144.75, 101.0), (144.5, 100.75), (144.5, 97.75), (144.95, 97.3),
                                        (145.52, 97.3)])
track(g, "Net-(U22-C2)", "F.Cu", 0.15, [(145.29, 100.5), (145.0, 100.5), (144.75, 100.25), (144.75, 98.25), (145.15, 97.85),
                                        (145.85, 97.85), (146.48, 97.22)])
track(g, "/CO_S", "F.Cu", 0.15, [(146.51, 98.4), (146.9, 98.4), (147.05, 98.55), (149.7494, 98.55), (150.6009, 99.4015)])

g = group("zone-exits",
          "Two pads that stand inside an F.Cu zone of another net get their way out of it by hand, as on v3-reroute: "
          "new_layout_join.py does not cut a zone. R46 pad 2 (U19's status line; R46 is not fitted): south and east out "
          "of the VBUS zone at R35/R46, which keeps a neck of 0.4 mm to R35 pad 1 (not fitted either): the first "
          "0.8 mm are v3-reroute's track, this goes on east from its end. R44 pad 2 (the S12's enable pull-up to "
          "VDD_S12): south out of the +3.3V zone to v3-reroute's track and via.")
track(g, "Net-(U19-ST)", "F.Cu", 0.15, [(147.837, 108.1355), (147.9015, 108.2), (148.95, 108.2)])
track(g, "VDD_S12", "F.Cu", 0.2, [(161.2516, 112.16), (161.2516, 112.7516)])

g = group("jp3",
          "JP3 pad 3 (+3.3V): its via east of the pad, 0.05 mm south of the VBUS strip. The spot pcb_route.py would pick "
          "lies in the strip.")
via(g, "+3.3V", (152.1, 126.5), 0.5, 0.3)
track(g, "+3.3V", "F.Cu", 0.3, [(151.0, 126.5), (152.1, 126.5)])

g = group("jp4",
          "JP4 pad 3 (+3.3V) to the In2 plane: a via west of the pad, clear of the VBUS strip that begins 0.36 mm east of "
          "the pad's centre. On v3-reroute the pad stood in an F.Cu pour of +3.3V, where U19 stands now.")
via(g, "+3.3V", (145.1, 113.47), 0.5, 0.3)
track(g, "+3.3V", "F.Cu", 0.3, [(146.2, 113.47), (145.1, 113.47)])

g = group("s12-gnd",
          "The S12's ground pad (U16 pad 1, bottom side): its via stood west of the pad, in the VBUS strip. Now east of "
          "the pad, with 0.3 mm of B.Cu to it.")
via(g, "GND", (149.5, 116.91), 0.5, 0.3)
track(g, "GND", "B.Cu", 0.3, [(149.5, 116.91), (147.872, 116.91)])

# Plane vias for the pads that came to a new place (GEN-02; LS-06 for the jumpers' rail pads): pcb_route.py finds the spot.
# GND stitching: what v3-reroute had is carried where it still fits; this fills the places the new blocks opened.
STITCH = {"net": "GND", "pitch": 5.0, "margin": 0.8, "edge_pitch": 6.0}

# The second row of ground pads stood in a pour of F.Cu or B.Cu on v3-reroute that reached a via; the new tracks cut
# those pours off, so each gets a via of its own (the last six belong to parts that are not fitted). R19 pad 1 and
# U19's pads 1 and 4 with C67 lie over the VBUS strip, where no via may be: the last join pass
# (new_layout_route.sh) gives them a track to ground.
PAD_VIAS = {"pads": ["D6.1", "Q7.1", "R78.1", "JP2.3", "JP6.3", "JP7.1",                  # +3.3V
                     "JP2.1", "JP3.1", "JP6.1", "JP7.3",                                  # VDD_SW
                     "C40.1",                                                             # GND
                     "CN3.1", "R49.1",
                     "C23.2", "C80.2", "U23.3", "U24.2", "R73.2", "C81.2"],
            "max_gap": 0.5, "width": 0.3}

if __name__ == "__main__":
    (HERE / "route.json").write_text(json.dumps({"groups": GROUPS, "pad_vias": PAD_VIAS, "stitch": STITCH}, indent=1))
    print(f"route.json: {len(GROUPS)} groups, {sum(len(v['tracks']) for v in GROUPS.values())} runs, "
          f"{sum(len(v['vias']) for v in GROUPS.values())} vias")

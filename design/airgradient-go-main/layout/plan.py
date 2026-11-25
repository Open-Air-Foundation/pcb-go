"""Placement plan of the new layout (branch v3-fixed-parts, Tanapat 2026-11-20).

Start: where each part stood on v3-reroute at f7fcb4b (placement_v3_reroute.json). A block that keeps its
area keeps those places. A block that moves is moved as a whole, so the distances inside it (capacitor to
pin, loop areas) stay what the earlier checks passed:

  BMS, plus side    turned a quarter (R8 north, Q3 south) into the right column below the BAT+ contact
  DC/DC, switch     2.3 mm south, to make room for it
  CO read-out       U22 at U11's pads, the ADC and its regulator below the load switch
  CN1's cable       nothing between CN1's mouth and the cut-out's tab (rule area cn1-cable)
  CN3               beside CN2 in the top-left corner, mouth at the top edge: no plug corridor on the board
  jumpers           JP3, JP6 and JP7 nearer to their parts
  NTC1, NTC2        north of the minus pad, out from under F2

The charger stands where it stood. A first plan of the day had it beside USB1, in the place of the microSD
socket TF1 and the second flash U2, which were to leave the board; Tanapat then asked for both on the board.

Writes placement.json for pcb_place.py (board-local mm).  usage: python3 plan.py > placement.json
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
ORIGIN = (100.511559, 58.790008)                 # pcb_place.py's origin: the top-left corner of the outline's centre lines, KiCad mm
FIXED = {"U16", "BT1", "FPC1", "CN1", "CN2", "SW1", "SW2", "USB1", "U12", "U4"}

old = json.load(open(HERE / "placement_v3_reroute.json"))                       # ref -> [x, y, rot, side]
place = {r: list(v) for r, v in old.items() if r not in FIXED}


def turn(refs, centre_old, centre_new, quarter_turns_cw):
    """Move a block as a whole: quarter turns clockwise as seen on screen, about its centre."""
    for r in refs:
        x, y, rot, side = old[r]
        dx, dy = x - centre_old[0], y - centre_old[1]
        for _ in range(quarter_turns_cw % 4):
            dx, dy = -dy, dx
        place[r] = [round(centre_new[0] + dx, 3), round(centre_new[1] + dy, 3), (rot - 90 * quarter_turns_cw) % 360, side]


def shift(refs, dx, dy):
    for r in refs:
        x, y, rot, side = old[r]
        place[r] = [round(x + dx, 3), round(y + dy, 3), rot, side]


def at(ref, x, y, rot=None, side=None):
    cur = place.get(ref, [0, 0, 0, "F"])
    place[ref] = [x, y, cur[2] if rot is None else rot, cur[3] if side is None else side]


def nudge(ref, dx, dy):
    x, y, rot, side = place[ref]
    place[ref] = [round(x + dx, 3), round(y + dy, 3), rot, side]


BMS_PLUS = ["U3", "R8", "Q3", "R5", "R6", "R9", "R12", "R13", "R17", "R20", "C5", "C7", "C9", "C10", "C13", "C16",
            "C26", "C27", "C72", "C73"]
# The DC/DC converter, the load switch and the unfitted bulk capacitor C25 go 2.3 mm south: the BMS block
# needs the height between the battery holder's rim (its model has material above the board down to y 93.0,
# up to 2.2 mm high) and U8's input capacitor C38.
DCDC = ["U19", "R32", "C66", "C28", "U8", "L2", "C38", "C36", "C37", "R22", "R24", "R29", "U25", "R76", "R77", "C89", "C90", "C25"]
turn(BMS_PLUS, (114.55, 100.5), (156.6, 98.7), 1)       # R8 0.8 mm clear of the holder's rim; east side at x 160.3, the edge notch at 160.8
shift(DCDC, 0, 2.3)
shift(["R44"], 0, 0.4)                                  # the S12's enable pull-up, clear of L2

# CN3 beside CN2 in the top-left corner, mouth at the top edge: nothing of the board lies before its mouth.
at("CN3", 106.9, 62.35, rot=180)
at("JP6", 104.0, 66.6, rot=0); at("C40", 106.6, 66.6, rot=0)            # at CN3 pin 5

# The cable of the SPS30 runs north from CN1's mouth to the tab of the cell cut-out (Tanapat, 2026-11-20, drawn on
# the 3D view: wires pass there, nothing may stand there; rule area 'cn1-cable', x 132.6 to 144.5, y 97.4 to 107.7).
# v3-reroute had R74, R75 and the unfitted C23 in it; the first placement of this layout had put the CO read-out's
# ADC there as well.
at("R74", 145.6, 106.6, rot=90); at("R75", 145.6, 108.7, rot=90)        # UART0 series resistors: east of the cable
at("C23", 130.2, 101.3, rot=0)                                          # unfitted second +5V capacitor: above Q1 and C20

# The CO read-out (not fitted). At U11's pads (x 150.6; through-hole, so nothing stands on them on this side
# either): U22 with its electrode parts R69 and C77 between the cut-out and the slot, C76 and R70 south of it.
# Its ADC U23 with the dividers and the 3.0 V regulator U24 stand in the right column below the load switch,
# where CN3 and its plug were: 22 mm from U22, with only the amplified signal and the supply between them.
for ref, x, y, *rot in [("U22", 147.2, 101.5), ("R69", 146.0, 98.4, 0), ("C77", 146.0, 97.2, 0), ("C76", 148.2, 104.9, 0), ("R70", 146.1, 104.9, 0),
                        ("U23", 155.6, 121.9, 0), ("R71", 151.0, 120.6, 0), ("C80", 151.0, 121.7, 0), ("R72", 151.0, 122.8, 0),
                        ("R73", 160.0, 120.6, 0), ("C81", 160.0, 121.7, 0), ("C79", 160.0, 122.8, 0),
                        ("U24", 162.0, 122.5), ("C85", 162.0, 120.8, 90), ("C84", 162.2, 118.6, 90)]:
    at(ref, x, y, rot=rot[0] if rot else None)

# Jumpers.
at("JP3", 151.0, 127.4, rot=90)       # 8 mm from U13 (12 before): between TF1's shield pad and F1, where CN3's plug used to need the room
at("JP7", 122.3, 126.2, rot=0)        # 2 mm from U17 pins 14 and 15, beside C63 and C70
at("JP2", 127.6, 134.9, rot=0)        # between the buttons, as before: the tab's root lies in the module's antenna clearance
                                      # (x < 106) and under the buzzer, and the tab's neck takes four tracks and no more

# R-V3-44 and R-V3-45.
at("D6", 117.2, 130.6, rot=90, side="F")                     # between the buzzer and the expander, 4 mm from U6 pin 2
at("Q7", 127.9, 132.3, rot=0, side="F")                      # 5 mm from SW1 pin 1, where JP7 stood
at("R78", 127.9, 129.6, rot=0, side="F")

# The charger's coil 0.3 mm east (Tanapat, 2026-11-23: the vias of SCL, SDA and CHG_INT go north of the coil, the SW
# island runs straight, "the coil may move"). The three lines pass on F.Cu between U5's east pads and the coil's SW
# pad, 0.9 mm apart before; no more than 0.3 mm, because the ground link of R19 passes between the coil and R18.
nudge("L1", 0.3, 0)

# The thermistors north of the minus pad, 6 mm from F2, side by side: the holder's model has a wall on this side
# along the cut-out (x 106 to 107.5) and material down to y 75.0.
at("NTC1", 103.2, 77.4, rot=90, side="B"); at("NTC2", 104.6, 77.4, rot=90, side="B")

parts = [{"ref": r, "at": [round(x - ORIGIN[0], 3), round(y - ORIGIN[1], 3)], "rot": rot, "side": "bottom" if side == "B" else "top"}
         for r, (x, y, rot, side) in sorted(place.items())]
print(json.dumps({"parts": parts}, indent=0))

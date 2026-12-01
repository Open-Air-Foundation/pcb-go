"""Ground vias beside the GNSS feed, as a hand.py plan (2026-11-26, R-V3-56; Tanapat: "แก้ที่เหลือเลย").
usage: python3 gnd_vias_plan.py OUT.json      then KPY ../hand/hand.py check|apply BOARD OUT.json
Run it after led4_east_plan.py: LED4's old In2 run stood where nothing here goes, the new one is counted.

The check of 2026-11-26 found 2 ground vias with their centre within 1 mm of the feed's copper (3 with the one under
U18), where R-V3-31 states four and R-V3-34 six. gnd_via_spots.py lists what the board allows now:
- (152.95, 66.70), north of C86 pad 1: the only free patch in the ground area (0.67 mm from the feed).
- U18 pin 10's centre (151.202, 70.103), 0.70 mm from the feed: rule 7 allows a via at a pad's centre. ePaper MOSI
  (B.Cu, y 69.74) was 0.06 mm too near, so it steps 0.16 mm north for 1.5 mm (the blocker, moved the least). Pin 10 is
  U18's ground pin beside RF_IN: its two vias so far stand 1.2 and 1.3 mm from the pad's centre.
- (161.30, 71.06), the stitching via of R-V3-31 south of the clear area: back where it was.
Not possible: U18 pin 12's centre (U20 pin 24 is under it on B.Cu); the east ends of U18 pins 10 and 12, where b8e23c4
had two (they touch the pad: rule 7; the gap to C86 is 0.44 mm, 0.01 mm short for the smallest via); (153.46, 69.75),
where MOSI and ePaper BUSY (In3) pass and MCU_TX leaves MOSI no way round; and anything east of x 154.30, where no
layer has ground. That makes five within 1 mm, and seven within 1.2 mm.
"""
import json, sys

plan = {"remove": [], "tracks": [], "vias": []}
V = lambda net, x, y, d, dr: plan["vias"].append({"net": net, "at": [x, y], "d": d, "drill": dr})

V("GND", 152.950, 66.700, 0.45, 0.2)
V("GND", 151.202, 70.103, 0.45, 0.2)
V("GND", 161.300, 71.060, 0.45, 0.2)
plan["remove"].append({"t": "T", "net": "/ePaper MOSI", "layer": "B.Cu", "a": [155.962, 69.740], "b": [140.612, 69.740]})
plan["tracks"].append({"net": "/ePaper MOSI", "layer": "B.Cu", "w": 0.2,
                       "pts": [[140.612, 69.740], [150.440, 69.740], [150.600, 69.580], [151.800, 69.580], [151.960, 69.740], [155.962, 69.740]]})

json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d out, %d track pieces, %d vias" % (len(plan["remove"]), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"])))

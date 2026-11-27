"""VDD_SW's neck beside USB1 on In3, as a hand.py plan (2026-11-26; Tanapat: "แก้ที่เหลือเลย").
usage: python3 vdd_sw_usb_neck.py OUT.json     then KPY ../hand/hand.py check|apply BOARD OUT.json

The plane check found that the main VDD_SW pour (In3, 2036 mm2) hangs together through one neck 0.254 mm wide at
(149.49, 134.63): the west part (1343 mm2: JP2, JP3 and the sensors behind them) meets U25's part only there. The
zone's own minimum is 0.25 mm, so 0.005 mm less and the pour is in two.
The neck lies between the clearance of USB1 pad 4 (the shell's slot, 0.25 mm round a 1.0 x 1.8 mm pad) and that of
C44.1's ground via at (149.962, 134.29). The via moves 0.235 mm east to (150.197, 134.29), straight above C44.1, and
the pad's lead becomes one straight piece (0.62 mm, was 0.72 mm with a 45-degree step).
"""
import json, sys

plan = {"remove": [{"t": "V", "net": "GND", "at": [149.962, 134.29]},
                   {"t": "T", "net": "GND", "layer": "B.Cu", "a": [149.962, 134.59], "b": [149.962, 134.29]},
                   {"t": "T", "net": "GND", "layer": "B.Cu", "a": [150.197, 134.825], "b": [149.962, 134.59]},
                   {"t": "T", "net": "GND", "layer": "B.Cu", "a": [150.197, 134.825], "b": [150.197, 134.91]}],
        "tracks": [{"net": "GND", "layer": "B.Cu", "w": 0.3, "pts": [[150.197, 134.91], [150.197, 134.29]]}],
        "vias": [{"net": "GND", "at": [150.197, 134.29], "d": 0.4, "drill": 0.2}]}
json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d out, 1 track piece, 1 via" % len(plan["remove"]))

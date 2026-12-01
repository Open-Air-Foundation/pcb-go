"""C75-C82 middle node as a hand.py plan (2026-11-26; Tanapat: "ทำจนครบทั้งหมด"). C75 and C82 are two 0.1 uF in series
from BAT+ to GND; their middle node is one straight 0.3 mm F.Cu track between the facing pads, as b8e23c4 had it.
usage: python3 c75_plan.py OUT.json        then KPY ../hand/hand.py check|apply BOARD OUT.json"""
import json, sys
plan = {"remove": [], "vias": [], "tracks": [{"net": "Net-(C75-Pad2)", "layer": "F.Cu", "w": 0.3, "pts": [[161.402, 85.580], [160.470, 85.580]]}]}
json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: 1 track")

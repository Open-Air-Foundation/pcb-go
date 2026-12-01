"""PM bus (U15 pins 4/5 to CN1 pins 2/3) as a hand.py plan (2026-11-26; Tanapat: "ทำจนครบทั้งหมด").
usage: python3 pm_plan.py OUT.json        then KPY ../hand/hand.py check|apply BOARD OUT.json
F.Cu, 0.2 mm as b8e23c4 had it, every bend 45 degrees. PM_SCL drops from CN1.3 and turns into U15.5 through a 45-degree
cut. PM_SDA drops from CN1.2 and runs on the parallel diagonal x + y = 253.15, 0.14 mm from that cut, into U15.4.
"""
import json, sys

plan = {"remove": [], "tracks": [], "vias": []}
T = lambda net, pts, w=0.2: plan["tracks"].append({"net": net, "layer": "F.Cu", "w": w, "pts": [[round(x, 4), round(y, 4)] for x, y in pts]})
T("/PM_SCL", [(138.692, 112.653), (138.692, 113.980), (138.492, 114.180), (138.142, 114.180)])
T("/PM_SDA", [(139.692, 112.653), (139.692, 113.458), (138.570, 114.580), (138.142, 114.580)])
json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d tracks" % len(plan["tracks"]))

"""Copper for Q6 and NT1 beside the cell fuse, as a hand.py plan (2026-11-27, R-V3-57; after q6_to_f2_board.py).
usage: python3 q6_to_f2_plan.py OUT.json     then KPY ../hand/hand.py check|apply BOARD OUT.json

Out: /CELL-'s eight vias and the five F.Cu pieces from F2 pad 2 to three of them (the In2 zone they fed is gone),
and the gate's two pieces at Q6's old place.
In, all on F.Cu:
- Gate: a Y from Q6's two gate pads (B1, B2) to (102.732, 90.52), south between the pads C1 and C2 (0.11 mm each side,
  0.12 mm track), down the strip on x 102.732 to y 100.8, then to R68 pad 1 as before. R68 stays where it is.
- /BAT- sense: from NT1 pad 1 east and down x 104.6 to the via at (110.40, 99.90), where the B.Cu line to the gauge
  starts. It carries no load current.
- Four ground vias 0.5/0.3 round NT1 pad 2: the cell's return enters In1 and In4 here.
The power copper itself is the three F.Cu zones of q6_to_f2_board.py. Through vias stay west of x 103.95: In3 has
INT at x 104.512 and B.Cu has VDD_BAK at x 104.40 (the east pair stands at x 103.90: 0.15 mm to VDD_BAK).
"""
import json, sys

plan = {"remove": [], "tracks": [], "vias": []}
T = lambda net, w, pts: plan["tracks"].append({"net": net, "layer": "F.Cu", "w": w, "pts": [list(p) for p in pts]})
R = lambda net, *segs: [plan["remove"].append({"t": "T", "net": net, "layer": "F.Cu", "a": list(a), "b": list(b)}) for a, b in segs]

for at in ((102.332, 88.5), (102.732, 89.2), (103.132, 88.5), (107.75, 102.25), (107.75, 101.55), (110.6, 100.98), (111.3, 100.98), (112.0, 100.98)):
    plan["remove"].append({"t": "V", "net": "/CELL-", "at": list(at)})
R("/CELL-", ((102.332, 87.79), (102.332, 88.5)), ((102.732, 87.39), (102.332, 87.79)), ((102.732, 87.39), (103.132, 87.79)),
  ((102.732, 87.39), (102.732, 89.2)), ((103.132, 87.79), (103.132, 88.5)))
R("Net-(Q6-G-PadB1)", ((109.16, 100.33), (109.16, 100.97)), ((109.16, 100.97), (109.16, 102.4)))

G = "Net-(Q6-G-PadB1)"
T(G, 0.12, [(102.412, 90.20), (102.732, 90.52)])
T(G, 0.12, [(103.052, 90.20), (102.732, 90.52)])
T(G, 0.12, [(102.732, 90.52), (102.732, 100.8), (104.332, 102.4), (109.16, 102.4)])
T("/BAT-", 0.2, [(103.55, 91.50), (104.25, 91.50), (104.6, 91.85), (104.6, 98.6), (105.9, 99.9), (110.4, 99.9)])
for at in ((103.22, 93.20), (103.90, 93.20), (103.22, 93.95), (103.90, 93.95)):
    plan["vias"].append({"net": "GND", "at": list(at), "d": 0.5, "drill": 0.3})

json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d out, %d tracks (%d pieces), %d vias" % (len(plan["remove"]), len(plan["tracks"]), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"])))

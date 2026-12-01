"""The GNSS feed as a hand.py plan (2026-11-26, GPS step; Tanapat: "ลากที่ละส่วน ... ต่อไปทำ GPS").
usage: python3 gps_plan.py OUT.json        then KPY ../hand/hand.py check|apply BOARD OUT.json

The feed of R-V3-31 and R-V3-34 as the board had it before the copper was cleared (b8e23c4); the parts have not moved.
- AE1.1 to L4.1 and L4.2 to L5.1 (the T node): 0.5 mm on F.Cu at y 67.89, 0.25 mm north of AE1.1's centre line.
  RT-10 (2026-11-26) wants the end at the pad's centre, so a 45-degree piece inside AE1.1 takes it there; the feed
  outside the pad is unchanged.
- L5.1 to C86.1: 0.25 mm, a 0.25 mm step north between the parts. C86.2 to U18 pin 11: 0.25 mm, 0.4 mm down to pin 11's
  centre line.
- Ground vias beside the feed as before at (153.55, 68.45) and (153.50, 66.25). U18 pin 10's east via moves from
  (152.202, 70.103) to (152.40, 70.50): south of ePaper MOSI (B.Cu, y 69.74), 0.07 mm off the pad (rule 7).
  Not returned: (153.462, 69.75), where ePaper BUSY (In3, y 69.19) and MOSI pass now; (152.162, 68.155), which would
  touch U18 pin 12 (rule 7); pin 12 keeps its via under the module.
- The checker flags the feed (Net-(AE1-A), GNSS_T) inside AE1's 2.0 mm: R-V3-31 allows the feed and L4 there.
"""
import json, sys

plan = {"remove": [], "tracks": [], "vias": []}
T = lambda net, layer, pts, w: plan["tracks"].append({"net": net, "layer": layer, "w": w, "pts": [[round(x, 4), round(y, 4)] for x, y in pts]})
V = lambda net, x, y, d, dr: plan["vias"].append({"net": net, "at": [x, y], "d": d, "drill": dr})

T("Net-(AE1-A)", "F.Cu", [(157.945, 67.890), (159.819, 67.890), (160.068, 68.139)], 0.5)
T("/GNSS_T", "F.Cu", [(156.975, 67.890), (154.172, 67.890)], 0.5)
T("/GNSS_T", "F.Cu", [(154.172, 67.890), (153.630, 67.890), (153.380, 67.640), (152.850, 67.640)], 0.25)
T("/GNSS_RF", "F.Cu", [(152.850, 68.600), (152.448, 69.002), (151.202, 69.002)], 0.25)
V("GND", 153.550, 68.450, 0.45, 0.2)
V("GND", 153.500, 66.250, 0.5, 0.3)
V("GND", 152.400, 70.500, 0.45, 0.2)
T("GND", "F.Cu", [(151.202, 70.103), (152.003, 70.103), (152.400, 70.500)], 0.3)

json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d tracks (%d pieces), %d vias" % (len(plan["tracks"]), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"])))

"""Bends the nine-agent check of 2026-11-26 found, as a hand.py plan (Tanapat: "แก้ที่เหลือเลย"; his rule: every bend 45
degrees). usage: python3 bends_plan.py OUT.json     then KPY ../hand/hand.py check|apply BOARD OUT.json

The checker (check_bends.py beside this file) reads two things angles.py does not: a turn of 90 or 135 degrees that
stands beside a via instead of in its centre, and a 45-degree piece shorter than the track is wide, which looks like a
square corner. All of it is copper from before 2026-11-26. IDs are the checker's.
- F001 ePaper CS, F.Cu: the line ran past its via (131.295, 70.607) and came back. Now straight into it.
- F002 +3.3V, F.Cu: R39.1 and R40.1 met in a V 0.2 mm south of their via. A 0.2 mm piece takes the V into the via's
  centre, so each leg turns 45 degrees.
- F003 SDA, F.Cu: a square corner 0.2 mm below the via (151.35, 70.95). Now a 45-degree piece from the via's centre.
- F004, F007 VDD_EXP, F.Cu: the lines met U17 pins 14 and 15 0.025 and 0.075 mm off the pads' centre lines, with stubs
  of 0.035 and 0.106 mm into the centres. Now they run on the centre lines.
- F005, F008 GND, F.Cu: C39.1 to U12.4 went past the pad and hooked back in three short pieces. Now one diagonal into
  the pad's centre.
- F009 +3.3V, F.Cu: CN2.1 to its via bulged east (0.325 mm between two diagonals, 0.5 mm wide). Now it turns inside the
  pad and runs straight down into the via.
- F010 Q3 gate, B.Cu; F011 GND at C32.1, F.Cu: the 45-degree piece was 0.184 and 0.198 mm for a 0.2 mm track. Longer.
- F012 SDA, F.Cu at the via (153.579, 104.321): a 0.108 mm jog and a 0.029 mm piece in, a 0.152 mm stub out. Now one
  bend 0.108 mm before the via on the way in, and a diagonal straight out of its centre.
- F013 C48.2 to D4.2 and on to the via (138.85, 66.20), B.Cu: 0.184 and 0.170 mm pieces at the far ends. Now each line
  turns inside the pad it starts from and runs straight.
Not changed: F006, the USB shell's 1.0 mm track into USB1.3: its 0.29 mm piece lies wholly inside the pad, and the
track ends at the pad's centre (RT-10). F014 to F026 are branches at pad centres, 95 to 100 % under the pad.
"""
import json, sys

plan = {"remove": [], "tracks": [], "vias": []}
T = lambda net, layer, w, pts: plan["tracks"].append({"net": net, "layer": layer, "w": w, "pts": [list(p) for p in pts]})
R = lambda net, layer, *segs: [plan["remove"].append({"t": "T", "net": net, "layer": layer, "a": list(a), "b": list(b)}) for a, b in segs]

# F001
R("/ePaper CS", "F.Cu", ((130.24, 71.15), (130.90, 71.15)), ((130.90, 71.15), (131.412, 70.638)),
  ((131.412, 70.638), (131.3266, 70.638)), ((131.3266, 70.638), (131.2953, 70.6067)))
T("/ePaper CS", "F.Cu", 0.2, [(130.24, 71.15), (130.752, 71.15), (131.2953, 70.6067)])
# F002
T("+3.3V", "F.Cu", 0.2, [(121.60, 69.15), (121.60, 68.95)])
# F003
R("/SDA", "F.Cu", ((151.35, 70.95), (151.35, 71.15)), ((151.35, 71.15), (153.15, 71.15)))
T("/SDA", "F.Cu", 0.17, [(151.35, 70.95), (151.55, 71.15), (153.15, 71.15)])
# F004, F007
R("VDD_EXP", "F.Cu", ((113.347, 96.905), (113.112, 97.14)), ((113.112, 97.14), (113.062, 97.19)),
  ((113.062, 97.19), (112.3375, 97.19)), ((112.3375, 97.19), (112.2625, 97.265)), ((112.2875, 97.79), (112.2625, 97.765)),
  ((112.2875, 97.79), (112.662, 97.79)), ((112.662, 97.79), (112.762, 97.79)), ((112.762, 97.79), (113.162, 98.19)))
T("VDD_EXP", "F.Cu", 0.3, [(113.347, 96.905), (112.987, 97.265), (112.2625, 97.265)])
T("VDD_EXP", "F.Cu", 0.3, [(112.2625, 97.765), (112.737, 97.765), (113.162, 98.19)])
# F005, F008
R("GND", "F.Cu", ((108.3516, 144.4559), (108.3516, 144.26)), ((108.7056, 144.81), (108.3516, 144.4559)),
  ((109.06, 144.81), (108.7056, 144.81)), ((109.4141, 145.1641), (109.06, 144.81)), ((109.4141, 145.2218), (109.4141, 145.1641)),
  ((109.3158, 145.32), (109.4141, 145.2218)), ((109.2391, 145.32), (109.3158, 145.32)))
T("GND", "F.Cu", 0.25, [(108.3516, 144.26), (108.3516, 144.4325), (109.2391, 145.32)])
# F009
R("+3.3V", "F.Cu", ((112.4916, 66.615), (112.3216, 66.445)), ((112.4916, 66.615), (112.4916, 66.94)), ((112.4916, 66.94), (112.1616, 67.27)))
T("+3.3V", "F.Cu", 0.5, [(112.3216, 66.445), (112.1616, 66.605), (112.1616, 67.27)])
# F010
R("Net-(Q3-G-PadB2)", "B.Cu", ((158.02, 103.15), (156.64, 103.15)), ((156.64, 103.15), (156.5096, 103.2804)), ((156.5096, 103.2804), (156.5096, 103.467)))
T("Net-(Q3-G-PadB2)", "B.Cu", 0.2, [(158.02, 103.15), (156.8266, 103.15), (156.5096, 103.467)])
# F011
R("GND", "F.Cu", ((122.2816, 113.76), (122.2816, 114.0003)), ((122.2816, 114.0003), (122.4212, 114.14)), ((122.4212, 114.14), (123.0416, 114.14)))
T("GND", "F.Cu", 0.2, [(122.2816, 113.76), (122.2816, 113.98), (122.4416, 114.14), (123.0416, 114.14)])
# F012
R("/SDA", "F.Cu", ((151.80, 102.65), (153.45, 104.30)), ((153.45, 104.30), (153.5583, 104.30)), ((153.5791, 104.3208), (153.5583, 104.30)),
  ((153.5791, 104.3208), (153.5791, 104.4729)), ((153.5791, 104.4729), (153.012, 105.04)), ((153.012, 105.04), (153.012, 107.49)))
T("/SDA", "F.Cu", 0.2, [(151.80, 102.65), (153.4708, 104.3208), (153.5791, 104.3208)])
T("/SDA", "F.Cu", 0.2, [(153.5791, 104.3208), (153.012, 104.8879), (153.012, 107.49)])
# F013
R("Net-(C48-Pad2)", "B.Cu", ((138.0616, 65.31), (138.0616, 66.19)), ((138.0616, 66.19), (138.1916, 66.32)),
  ((138.192, 66.32), (138.73, 66.32)), ((138.73, 66.32), (138.85, 66.20)))
T("Net-(C48-Pad2)", "B.Cu", 0.2, [(138.0616, 65.31), (138.1916, 65.44), (138.1916, 66.32)])
T("Net-(C48-Pad2)", "B.Cu", 0.2, [(138.1916, 66.32), (138.3116, 66.20), (138.85, 66.20)])

json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d out, %d tracks (%d pieces)" % (len(plan["remove"]), len(plan["tracks"]), sum(len(t["pts"]) - 1 for t in plan["tracks"])))

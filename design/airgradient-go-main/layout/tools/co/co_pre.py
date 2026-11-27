"""CO step, hand copper laid before the router (2026-11-26). usage: python3 co_pre.py OUT.json
- R70.2 and C76.1 stand over B.Cu VDD_BAK (y 105.0): a 0.3/0.15 via in each pad's centre joins them to it (rule 7 allows
  a via at a pad's centre).
- U22's two VDD_BAK pins (6 VDD, 11 VREF) are boxed in by the sensor lines once those are drawn, so they go first:
  - Pin 11 leaves west to a via at (144.55, 101.35), 0.19 mm above ePaper MOSI (B.Cu, y 101.79).
  - From there B.Cu runs under U22 at y 101.35 (0.24 mm from MOSI, 0.45 mm from the EP's GND via) to a via at
    (149.75, 100.60), clear of pin 5 and of MOSI's via (0.41 mm), and up to pin 6.
  - One In2 run takes the pair from the first via down to R70.2's via (In2 has no other copper there).
"""
import json, sys
plan = {"remove": [], "tracks": [], "vias": []}
V = lambda x, y: plan["vias"].append({"net": "VDD_BAK", "at": [x, y], "d": 0.3, "drill": 0.15})
T = lambda layer, pts: plan["tracks"].append({"net": "VDD_BAK", "layer": layer, "w": 0.2, "pts": pts})
V(146.61, 104.9); V(147.72, 104.9); V(144.55, 101.35); V(149.75, 100.6)
T("F.Cu", [[145.29, 101.5], [144.70, 101.5], [144.55, 101.35]])
T("B.Cu", [[144.55, 101.35], [149.00, 101.35], [149.75, 100.60]])
T("F.Cu", [[149.75, 100.60], [149.65, 100.50], [149.11, 100.50]])
T("In2.Cu", [[144.55, 101.35], [144.55, 102.84], [146.61, 104.90]])
json.dump(plan, open(sys.argv[1], "w"), indent=1)

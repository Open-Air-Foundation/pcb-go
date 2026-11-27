"""L3 away from the GNSS module's UART pads: L3 and C45 change sides (2026-11-27, R-V3-58).
Tanapat: "L3 อยู่ใกล้กับ uart เกินไปไหม", "ย้ายจากฝั่งขวามาอยู่ฝั่งซ้ายได้ไหม", then "ทำเลย".
usage: python3 l3_swap_plan.py OUT.json IN.json     two hand.py plans; the order matters:
  1. KPY ../hand/hand.py apply BOARD OUT.json    the old copper out, while the parts stand where they were
  2. move L3 to (138.45, 62.95) and C45 to (139.75, 63.03), rotations unchanged
  3. KPY ../hand/hand.py check|apply BOARD IN.json
Out first: a pad moved onto a track of another net gives that track the pad's net when the board is saved and loaded
again (three GND pieces of C45 became Net-(Q5-D) under L3's pad in the first try, and could not be found by net).
The whole thing in one run is ../../relayout_2026-11-27_l3_swap.py.

Before: L3's pads stood 0.41 mm from U18's pads 2 and 3 (MCU_RX, MCU_TX), its switching pad 0.49 mm from pad 3;
on v2 the gap is 1.01 mm. West of L3 stood C45, then the board's edge (the notch, x 136.992).
Now, from the edge: L3 (pads x 137.76-139.14), C45 (x 139.44-140.06), U18's pads (x 140.60).
A first version had C45 at x 139.902 and L3 at y 63.14: C45's courtyard lay 0.10 mm inside U18's, and D5's silk outline
on L3 pad 2. DRC showed both; the summary read in the trial had cut those lines off.
- +3.3V: from the via in JP5 pad 3 down x 137.95 into L3 pad 1, and on to C45 pad 2, 0.5 mm wide.
- The +3.3V via at (139.902, 63.51) goes; a ground via 0.5/0.3 stands in the centre of C45 pad 1 at (139.75, 63.51). L3 is fed
  through one via now, the one at JP5. C45's old ground via (137.662, 63.49) would stand under L3 pad 2 and goes.
- Switch node: from L3 pad 2 east to the via that was in the pad's centre before (139.502, 64.58) and down to D5.2.
  That via and Q5's lead stay. No new via: In2 has LED1's and LED2's six lanes under x 138.03-139.13.
"""
import json, sys

out = {"remove": [], "tracks": [], "vias": []}
inn = {"remove": [], "tracks": [], "vias": []}
R = lambda net, *segs: [out["remove"].append({"t": "T", "net": net, "layer": "F.Cu", "a": list(a), "b": list(b)}) for a, b in segs]
T = lambda net, w, pts: inn["tracks"].append({"net": net, "layer": "F.Cu", "w": w, "pts": [list(p) for p in pts]})
R("+3.3V", ((137.980, 59.930), (137.950, 59.900)), ((138.862, 62.000), (137.982, 62.000)), ((139.502, 62.640), (138.862, 62.000)),
  ((139.902, 63.040), (139.502, 62.640)), ((139.902, 63.510), (139.902, 63.040)), ((137.980, 62.000), (137.980, 59.930)))
R("GND", ((137.892, 62.960), (137.982, 62.960)), ((137.662, 63.190), (137.662, 63.490)), ((137.892, 62.960), (137.662, 63.190)))
R("Net-(Q5-D)", ((139.502, 64.580), (138.442, 64.580)), ((138.248, 65.240), (138.248, 64.774)), ((138.248, 64.774), (138.442, 64.580)))
out["remove"] += [{"t": "V", "net": "GND", "at": [137.662, 63.490]}, {"t": "V", "net": "+3.3V", "at": [139.902, 63.510]}]
inn["vias"].append({"net": "GND", "at": [139.750, 63.510], "d": 0.5, "drill": 0.3})
T("+3.3V", 0.5, [(137.950, 59.900), (137.950, 61.480), (138.450, 61.980)])
T("+3.3V", 0.5, [(138.450, 61.980), (139.180, 61.980), (139.750, 62.550)])
T("Net-(Q5-D)", 0.25, [(138.450, 63.920), (138.842, 63.920), (139.502, 64.580)])
T("Net-(Q5-D)", 0.25, [(138.450, 63.920), (138.450, 64.838), (138.248, 65.040), (138.248, 65.240)])
json.dump(out, open(sys.argv[1], "w"), indent=1)
json.dump(inn, open(sys.argv[2], "w"), indent=1)
print("out: %d pieces; in: %d tracks, %d via" % (len(out["remove"]), len(inn["tracks"]), len(inn["vias"])))

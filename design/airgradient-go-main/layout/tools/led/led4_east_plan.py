"""LED4 from U20 pins 16-18 (OUT15-17) as a hand.py plan (2026-11-26, R-V3-55; Tanapat: "v1 เลือก3").
usage: python3 led4_east_plan.py OUT.json     then KPY ../hand/hand.py check|apply BOARD OUT.json
Run it on a board whose pads already carry the new nets (eco/sch_eco_2026-11-26_led4_out15.py, then pcb_import).

What goes: LED4's copper from pins 10-12: the B.Cu lanes at y 61.85-62.55, the vias at x 154.75-155.45 and the In2 run
down x 154.75-155.45. That run lay in the antenna's clear area and crossed under the feed (L5 to L4, y 67.89) east of
the In1 ground's edge (x 154.30), with nothing between it and the feed.

What comes (0.12 mm, vias 0.3/0.15 as before):
- B.Cu: each pad straight east to its via: R (152.47, 65.63), G (152.81, 65.23), B (153.15, 64.83). The step in x is
  0.34 mm, so a line passes the next via's hole at 0.205 mm. The vias stand 1.6 mm or more from the feed's copper.
- In2: a step south-west, then south on x 151.99 / 152.22 / 152.45 (west of the ground vias at x 153.5), under the feed
  at C86 where In1 is ground, then east on y 69.46 / 69.23 / 69.00, south of the rule area's edge (y 68.81), and into
  the neck on the old diagonals. In2 is the only layer left in the neck: F.Cu has SCL/SDA, B.Cu MCU_TX/RX and MOSI,
  In3 BUSY and VDD_SW.
- The neck diagonals sit on x - y = 86.189 / 86.501 / 86.813: 0.312 apart, not 0.311, so the gap between two 0.12 mm
  lines is 0.1006 mm (it was 0.0999). R's drop to its via and B's last straight start 0.001 mm off for that.
Order: heading south and turning east, the east line (B) becomes the north one; heading east and turning south-east in
the neck, the north line (B) is the outer one, as LED4's pads want it.
"""
import json, sys

plan = {"remove": [], "tracks": [], "vias": []}
W, VD, VH = 0.12, 0.3, 0.15
T = lambda net, layer, pts: plan["tracks"].append({"net": net, "layer": layer, "w": W, "pts": [[round(x, 4), round(y, 4)] for x, y in pts]})
V = lambda net, x, y: plan["vias"].append({"net": net, "at": [x, y], "d": VD, "drill": VH})
RT = lambda net, layer, a, b: plan["remove"].append({"t": "T", "net": net, "layer": layer, "a": list(a), "b": list(b)})
RV = lambda net, x, y: plan["remove"].append({"t": "V", "net": net, "at": [x, y]})

# out: the old copper from pins 10-12 to the neck
RV("/LED_4_B", 155.450, 61.850)
RT("/LED_4_B", "B.Cu", (150.082, 63.367), (150.082, 62.050))
RT("/LED_4_B", "B.Cu", (150.082, 62.050), (150.282, 61.850))
RT("/LED_4_B", "B.Cu", (150.282, 61.850), (155.450, 61.850))
RT("/LED_4_B", "In2.Cu", (155.450, 61.850), (155.450, 68.638))
RT("/LED_4_B", "In2.Cu", (155.450, 68.638), (157.702, 70.890))
RT("/LED_4_B", "In2.Cu", (157.702, 70.890), (159.750, 70.890))
RV("/LED_4_G", 155.100, 62.200)
RT("/LED_4_G", "B.Cu", (150.482, 63.367), (150.482, 62.400))
RT("/LED_4_G", "B.Cu", (150.482, 62.400), (150.682, 62.200))
RT("/LED_4_G", "B.Cu", (150.682, 62.200), (155.100, 62.200))
RT("/LED_4_G", "In2.Cu", (155.100, 62.200), (155.100, 68.599))
RT("/LED_4_G", "In2.Cu", (155.100, 68.599), (157.611, 71.110))
RV("/LED_4_R", 154.750, 62.550)
RT("/LED_4_R", "B.Cu", (150.882, 63.367), (150.882, 62.750))
RT("/LED_4_R", "B.Cu", (150.882, 62.750), (151.082, 62.550))
RT("/LED_4_R", "B.Cu", (151.082, 62.550), (154.750, 62.550))
RT("/LED_4_R", "In2.Cu", (154.750, 62.550), (154.750, 68.560))
RT("/LED_4_R", "In2.Cu", (154.750, 68.560), (157.300, 71.110))
RT("/LED_4_R", "In2.Cu", (157.300, 71.110), (157.300, 71.950))

# in
T("/LED_4_B", "B.Cu", [(151.844, 64.830), (153.150, 64.830)])
T("/LED_4_G", "B.Cu", [(151.844, 65.230), (152.810, 65.230)])
T("/LED_4_R", "B.Cu", [(151.844, 65.630), (152.470, 65.630)])
V("/LED_4_B", 153.150, 64.830)
V("/LED_4_G", 152.810, 65.230)
V("/LED_4_R", 152.470, 65.630)
T("/LED_4_B", "In2.Cu", [(153.150, 64.830), (153.150, 65.750), (152.450, 66.450), (152.450, 68.700), (152.750, 69.000),
                         (155.813, 69.000), (157.703, 70.890), (159.750, 70.890)])
T("/LED_4_G", "In2.Cu", [(152.810, 65.230), (152.810, 65.770), (152.220, 66.360), (152.220, 68.930), (152.520, 69.230),
                         (155.731, 69.230), (157.611, 71.110)])
T("/LED_4_R", "In2.Cu", [(152.470, 65.630), (151.990, 66.110), (151.990, 69.160), (152.290, 69.460), (155.649, 69.460),
                         (157.300, 71.111), (157.300, 71.950)])

json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d out, %d tracks (%d pieces), %d vias" % (len(plan["remove"]), len(plan["tracks"]), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"])))

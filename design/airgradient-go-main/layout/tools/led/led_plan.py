"""The LED step's hand routes as a hand.py plan (2026-11-26; Tanapat: "ต่อ LED ให้เสร็จ", In2 for LED1/LED2/LED4 as he chose).
usage: python3 led_plan.py OUT.json        then KPY ../hand/hand.py check|apply BOARD OUT.json

All lines 0.12 mm, all vias 0.3/0.15 unless said. Every bend is 45 degrees. Lane pitch 0.22 mm (0.12 + 0.1).
- U20's top row, B.Cu: pins 1-6 (LED1/LED2) drop to In2 in two rows (pins 1, 3, 5 at y 62.75; 2, 4, 6 at y 62.60,
  0.427 mm apart, 0.055 mm from the pads). LED3 (pins 7-9) is drawn again on B.Cu above the rows (B y 62.25, G y 62.03,
  R y 60.62) and its two F.Cu hop vias go. LED3's anode via (146.20, 61.22) becomes 0.3/0.15 so the sixth In2 lane passes.
- LED1/LED2, In2: six lanes west under U18 (y 61.59-62.69), south beside the notch (x 138.03-139.13), round its SE corner
  on the diagonal x + y = 202.97 (+0.311 per lane), west along the band south of the notch (y 66.54-67.64).
  The booster's Q5-D via moves into L3.2's centre and its C48-Pad2 via to (138.85, 66.20): both stood in the lanes.
  FPC1.26's GND via moves into the pad's centre for the same reason.
- LED2 rises on In2 at x 121.05-121.49, just west of the notch, to three vias under its pads.
- LED1 surfaces at x 118.7-119.4 (south-west of SCLK's F.Cu diagonal), runs west on B.Cu at y 67.75/68.20/68.65 and drops
  into its pads; VDD_BAK hops onto In2 between (103.90, 70.55) and (107.00, 70.05) to let it through.
- ADDR0: U20 pin 38 to R48.2 on B.Cu; C69's GND via moves into C69.1's centre to open the way, and F.Cu VDD_BAK
  above C69 is redrawn straight to make room for it.
- LED4: B.Cu north of the MCU vias to three vias east of x 154.4 (no pour there), In2 down x 154.75-155.45 and through the
  neck between BT1's screw hole and AE1.1's 2 mm area on x - y = 86.19/86.50/86.81, into vias in pads 2 and 3 and west
  of pad 4. The 0.15 mm +3.3V track in the neck goes (the neck holds 0.64 mm: LED4's three lines or that track, not
  both); a 0.2 mm +3.3V track under the screw hole takes its place as the top band's link to the rest of the plane.
  LED4's anode via moves to (158.80, 72.80), south of the pads, where the pour reaches it.
"""
import json, sys

W = 0.12
plan = {"remove": [], "tracks": [], "vias": []}
T = lambda net, layer, pts, w=W: plan["tracks"].append({"net": net, "layer": layer, "w": w, "pts": [[round(x, 4), round(y, 4)] for x, y in pts]})
V = lambda net, x, y, d=0.3, dr=0.15: plan["vias"].append({"net": net, "at": [round(x, 4), round(y, 4)], "d": d, "drill": dr})
RT = lambda net, layer, a, b: plan["remove"].append({"t": "T", "net": net, "layer": layer, "a": list(a), "b": list(b)})
RV = lambda net, x, y: plan["remove"].append({"t": "V", "net": net, "at": [x, y]})

# ---- old copper out ----
for net, layer, a, b in [
    ("/LED_3_B", "B.Cu", (148.762, 62.940), (148.882, 63.060)), ("/LED_3_B", "B.Cu", (145.412, 62.690), (148.612, 62.690)),
    ("/LED_3_B", "B.Cu", (143.870, 61.390), (144.112, 61.390)), ("/LED_3_B", "B.Cu", (148.762, 62.840), (148.762, 62.940)),
    ("/LED_3_B", "B.Cu", (148.612, 62.690), (148.762, 62.840)), ("/LED_3_B", "B.Cu", (148.882, 63.060), (148.882, 63.367)),
    ("/LED_3_B", "B.Cu", (143.870, 61.390), (143.700, 61.220)), ("/LED_3_B", "B.Cu", (144.112, 61.390), (145.412, 62.690)),
    ("/LED_3_G", "B.Cu", (144.112, 60.390), (144.362, 60.140)), ("/LED_3_G", "B.Cu", (143.882, 60.620), (144.112, 60.390)),
    ("/LED_3_G", "B.Cu", (144.362, 60.140), (146.512, 60.140)), ("/LED_3_G", "B.Cu", (149.162, 62.940), (149.282, 63.060)),
    ("/LED_3_G", "B.Cu", (143.882, 60.620), (143.700, 60.620)), ("/LED_3_G", "B.Cu", (149.282, 63.060), (149.282, 63.367)),
    ("/LED_3_G", "B.Cu", (149.162, 62.790), (149.162, 62.940)), ("/LED_3_G", "B.Cu", (146.512, 60.140), (149.162, 62.790)),
    ("/LED_3_R", "F.Cu", (148.412, 62.640), (149.562, 62.640)), ("/LED_3_R", "F.Cu", (148.012, 62.240), (148.412, 62.640)),
    ("/LED_3_R", "B.Cu", (149.562, 62.940), (149.682, 63.060)), ("/LED_3_R", "B.Cu", (146.462, 60.690), (148.012, 62.240)),
    ("/LED_3_R", "B.Cu", (145.370, 60.690), (145.300, 60.620)), ("/LED_3_R", "B.Cu", (149.562, 62.640), (149.562, 62.940)),
    ("/LED_3_R", "B.Cu", (145.370, 60.690), (145.712, 60.690)), ("/LED_3_R", "B.Cu", (149.682, 63.060), (149.682, 63.367)),
    ("/LED_3_R", "B.Cu", (145.712, 60.690), (146.462, 60.690)),
    ("Net-(Q5-D)", "B.Cu", (138.512, 64.740), (138.762, 64.990)), ("Net-(Q5-D)", "B.Cu", (138.512, 64.590), (138.512, 64.740)),
    ("Net-(Q5-D)", "B.Cu", (138.762, 64.990), (139.022, 65.250)), ("Net-(Q5-D)", "B.Cu", (139.022, 65.250), (139.022, 65.310)),
    ("Net-(C48-Pad2)", "F.Cu", (137.802, 66.090), (138.006, 65.886)), ("Net-(C48-Pad2)", "F.Cu", (137.802, 66.530), (137.802, 66.090)),
    ("GND", "B.Cu", (124.320, 68.598), (123.412, 67.690)), ("GND", "B.Cu", (123.412, 67.690), (123.412, 67.390)),
    ("GND", "B.Cu", (124.320, 68.598), (124.320, 68.700)),
    ("VDD_BAK", "B.Cu", (104.400, 70.050), (125.300, 70.050)), ("VDD_BAK", "B.Cu", (103.900, 70.550), (104.400, 70.050)),
    ("+3.3V", "In2.Cu", (158.150, 70.950), (158.800, 71.600)), ("+3.3V", "In2.Cu", (153.800, 69.297), (156.240, 69.297)),
    ("+3.3V", "In2.Cu", (157.893, 70.950), (158.150, 70.950)), ("+3.3V", "In2.Cu", (156.240, 69.297), (157.893, 70.950)),
    ("+3.3V", "B.Cu", (158.800, 71.600), (158.000, 71.600)),
]:
    RT(net, layer, a, b)
for net, x, y in [("/LED_3_R", 148.012, 62.240), ("/LED_3_R", 149.562, 62.640), ("Net-(Q5-D)", 138.512, 64.590),
                  ("Net-(C48-Pad2)", 138.006, 65.886), ("GND", 123.412, 67.390), ("+3.3V", 158.800, 71.600),
                  ("+3.3V", 146.200, 61.220)]:
    RV(net, x, y)

# ---- moved items ----
V("+3.3V", 146.200, 61.220)                                   # LED3's anode via, 0.3/0.15 now
V("Net-(Q5-D)", 139.502, 64.580, 0.4, 0.2)                     # in L3.2's centre
T("Net-(Q5-D)", "B.Cu", [(139.502, 64.580), (139.022, 65.060), (139.022, 65.310)], 0.2)
V("Net-(C48-Pad2)", 138.850, 66.200)
T("Net-(C48-Pad2)", "F.Cu", [(137.802, 66.530), (138.520, 66.530), (138.850, 66.200)], 0.2)
T("Net-(C48-Pad2)", "B.Cu", [(138.192, 66.320), (138.730, 66.320), (138.850, 66.200)], 0.2)
V("GND", 124.320, 68.700, 0.4, 0.2)                            # in FPC1.26's centre
V("VDD_BAK", 103.900, 70.550, 0.4, 0.2); V("VDD_BAK", 107.000, 70.050, 0.4, 0.2)
T("VDD_BAK", "In2.Cu", [(103.900, 70.550), (104.400, 70.050), (107.000, 70.050)], 0.2)
T("VDD_BAK", "B.Cu", [(107.000, 70.050), (125.300, 70.050)], 0.2)
# The neck track was the top band's only +3.3V link to the rest of the plane (DC solver: without it LED1.1 is not joined).
# Its replacement runs under BT1's screw hole on In2: hole bottom 72.171 + 0.2 hole clearance = 72.371, board edge
# 72.791 - 0.2 edge clearance = 72.591, so a 0.2 mm track at y 72.481 (0.01 mm spare each side), wider than the 0.15 it
# replaces. The pour cannot fill that gap itself (zone clearance 0.25 + minimum width 0.25).
T("+3.3V", "In2.Cu", [(153.600, 72.481), (157.000, 72.481)], 0.2)
V("+3.3V", 158.800, 72.800, 0.4, 0.2)                          # LED4's anode
T("+3.3V", "B.Cu", [(158.000, 71.600), (158.500, 71.600), (158.800, 71.900), (158.800, 72.800)], 0.2)

# ---- LED3, B.Cu ----
T("/LED_3_B", "B.Cu", [(148.882, 63.367), (148.882, 62.450), (148.682, 62.250), (144.320, 62.250), (143.700, 61.630), (143.700, 61.220)])
T("/LED_3_G", "B.Cu", [(149.282, 63.367), (149.282, 62.230), (149.082, 62.030), (144.700, 62.030), (144.500, 61.830), (144.500, 60.820), (144.300, 60.620), (143.700, 60.620)])
T("/LED_3_R", "B.Cu", [(149.682, 63.367), (149.682, 60.820), (149.482, 60.620), (145.300, 60.620)])

# ---- LED1/LED2 fan-out at U20 (B.Cu stubs, vias) ----
PIN = {1: ("/LED_1_B", 146.482), 2: ("/LED_1_G", 146.882), 3: ("/LED_1_R", 147.282), 4: ("/LED_2_B", 147.682), 5: ("/LED_2_G", 148.082), 6: ("/LED_2_R", 148.482)}
for n, (net, x) in PIN.items():
    vy = 62.75 if n % 2 else 62.60
    T(net, "B.Cu", [(x, 63.367), (x, vy)])
    V(net, x, vy)

# ---- LED1/LED2 on In2 ----
# lanes k = 0..5: pins 6, 5, 4, 3, 1, 2; channel y, corridor x, diagonal c (x + y), band y
LANES = [6, 5, 4, 3, 1, 2]
CH = {6: 61.59, 5: 61.81, 4: 62.03, 3: 62.25, 1: 62.47, 2: 62.69}
X0, C0, Y0, P, CP = 138.03, 202.97, 66.54, 0.22, 0.311
east = {  # from the via to the channel lane, heading west
    6: [(148.482, 62.60), (148.482, 61.79), (148.282, 61.59)],
    5: [(148.082, 62.75), (148.082, 62.01), (147.882, 61.81)],
    4: [(147.682, 62.60), (147.682, 62.23), (147.482, 62.03)],
    3: [(147.282, 62.75), (147.282, 62.45), (147.082, 62.25)],
    1: [(146.482, 62.75), (143.000, 62.75), (142.720, 62.47)],
    2: [(146.882, 62.60), (146.882, 62.95), (146.732, 63.10), (143.000, 63.10), (142.590, 62.69)],
}
west_end = {}
for k, pin in enumerate(LANES):
    net = PIN[pin][0]
    y, x, c, yb = CH[pin], X0 + k * P, C0 + k * CP, Y0 + k * P
    pts = east[pin] + [(x + 0.2, y), (x, y + 0.2), (x, c - x), (c - yb, yb)]
    west_end[pin] = (net, pts, yb)
# LED2 (pins 4, 5, 6): rise at x 121.05 / 121.27 / 121.49 to vias under LED2
rise = {6: 121.49, 5: 121.27, 4: 121.05}
for pin in (6, 5, 4):
    net, pts, yb = west_end[pin]; xr = rise[pin]
    pts = pts + [(xr + 0.2, yb), (xr, yb - 0.2)]
    if pin == 4:
        pts += [(xr, 62.65), (120.85, 62.45)]
    elif pin == 5:
        pts += [(xr, 62.30), (121.07, 62.10), (120.20, 62.10)]
    else:
        pts += [(xr, 61.95), (121.29, 61.75), (118.60, 61.75)]
    T(net, "In2.Cu", pts)
V("/LED_2_B", 120.85, 62.45); V("/LED_2_G", 120.20, 62.10); V("/LED_2_R", 118.60, 61.75)
T("/LED_2_B", "B.Cu", [(120.85, 62.45), (120.85, 60.77), (120.70, 60.62), (120.20, 60.62)])
T("/LED_2_G", "B.Cu", [(120.20, 62.10), (120.20, 61.22)])
T("/LED_2_R", "B.Cu", [(118.60, 61.75), (118.60, 61.22)])
# LED1 (pins 3, 1, 2): end at vias west of the LED2 risers
net, pts, yb = west_end[3]; T(net, "In2.Cu", pts + [(120.20, 67.20), (120.07, 67.07), (118.70, 67.07)])
net, pts, yb = west_end[1]; T(net, "In2.Cu", pts + [(119.40, 67.42)])
net, pts, yb = west_end[2]; T(net, "In2.Cu", pts + [(120.20, 67.64), (119.98, 67.86), (118.90, 67.86)])
V("/LED_1_R", 118.70, 67.07); V("/LED_1_B", 119.40, 67.42); V("/LED_1_G", 118.90, 67.86)
T("/LED_1_R", "B.Cu", [(118.70, 67.07), (118.02, 67.75), (104.80, 67.75), (104.60, 67.95), (104.60, 72.08), (104.72, 72.20), (105.40, 72.20)])
T("/LED_1_G", "B.Cu", [(118.90, 67.86), (118.56, 68.20), (106.25, 68.20), (106.05, 68.40), (106.05, 72.00), (106.25, 72.20), (107.00, 72.20)])
T("/LED_1_B", "B.Cu", [(119.40, 67.42), (119.40, 68.45), (119.20, 68.65), (106.47, 68.65), (106.27, 68.85), (106.27, 71.40), (106.47, 71.60), (107.00, 71.60)])

# ---- U20 ADDR0 (pin 38) ----
# Pin 38 sits in a pocket 0.45 mm wide between C69 and U20's west pads, closed by U20.40's +3.3V track to the north and
# C69's GND via (145.25, 67.72) with its track to the south. That via moves into C69.1's centre; ADDR0 then leaves pin 38
# west, turns down between C69.1 (0.17 mm) and pin 37 (0.17 mm), and runs on 45 degrees to R48.2.
RT("GND", "B.Cu", (144.744, 67.210), (145.250, 67.716)); RV("GND", 145.250, 67.716)
V("GND", 144.744, 67.210, 0.4, 0.2)
# F.Cu VDD_BAK zig-zagged over C69.1 (x 144.59-144.69); one straight run down x 144.30 clears the via in C69.1's centre
# (0.12 mm) and passes R47's +3.3V via at 0.14 mm.
for a, b in [((141.710, 66.590), (144.160, 66.590)), ((144.160, 66.590), (144.320, 66.750)), ((144.320, 66.750), (144.350, 66.750)),
             ((144.350, 66.750), (144.690, 67.090)), ((144.690, 67.090), (144.690, 67.560)), ((144.690, 67.560), (144.590, 67.660)),
             ((144.590, 67.660), (144.590, 70.090)), ((144.590, 70.090), (144.790, 70.290))]:
    RT("VDD_BAK", "F.Cu", a, b)
T("VDD_BAK", "F.Cu", [(141.710, 66.590), (144.100, 66.590), (144.300, 66.790), (144.300, 69.800), (144.790, 70.290)], 0.25)
T("Net-(U20-ADDR0)", "B.Cu", [(145.919, 67.230), (145.400, 67.230), (145.280, 67.350), (145.280, 67.650), (144.679, 68.251), (144.679, 69.060)], 0.15)

# ---- LED4 ----
T("/LED_4_B", "B.Cu", [(150.082, 63.367), (150.082, 62.05), (150.282, 61.85), (155.45, 61.85)])
T("/LED_4_G", "B.Cu", [(150.482, 63.367), (150.482, 62.40), (150.682, 62.20), (155.10, 62.20)])
T("/LED_4_R", "B.Cu", [(150.882, 63.367), (150.882, 62.75), (151.082, 62.55), (154.75, 62.55)])
V("/LED_4_B", 155.45, 61.85); V("/LED_4_G", 155.10, 62.20); V("/LED_4_R", 154.75, 62.55)
cR, cG, cB = 86.19, 86.501, 86.812
T("/LED_4_R", "In2.Cu", [(154.75, 62.55), (154.75, 154.75 - cR), (157.30, 157.30 - cR), (157.30, 71.95)])
T("/LED_4_G", "In2.Cu", [(155.10, 62.20), (155.10, 155.10 - cG), (71.11 + cG, 71.11), (159.08, 71.11), (159.20, 71.23), (159.20, 72.00), (159.40, 72.20), (159.60, 72.20)])
T("/LED_4_B", "In2.Cu", [(155.45, 61.85), (155.45, 155.45 - cB), (70.89 + cB, 70.89), (159.75, 70.89), (159.95, 71.09), (159.95, 71.40), (159.75, 71.60), (159.60, 71.60)])
V("/LED_4_R", 157.30, 71.95); V("/LED_4_G", 159.60, 72.20); V("/LED_4_B", 159.60, 71.60)
T("/LED_4_R", "B.Cu", [(157.30, 71.95), (157.55, 72.20), (158.00, 72.20)])

json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: %d removals, %d tracks (%d pieces), %d vias" % (len(plan["remove"]), len(plan["tracks"]), sum(len(t["pts"]) - 1 for t in plan["tracks"]), len(plan["vias"])))

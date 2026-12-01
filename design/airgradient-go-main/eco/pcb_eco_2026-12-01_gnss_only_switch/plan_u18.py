"""Hand plan for the GNSS UART parts under U18 (D9, R79, U27, C91): writes plan_u18.json for hand.py.
Every bend 45 degrees, pad entries at pad centres. Clearances reasoned in the session; hand.py check verifies."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = lambda v: round(v / 1e6, 6)
P = {}
for r in ["U18", "U27", "C91", "D9", "R79"]:
    for p in b.FindFootprintByReference(r).Pads():
        P[f"{r}.{p.GetNumber()}"] = (mm(p.GetPosition().x), mm(p.GetPosition().y))
x18 = P["U18.1"][0]
u3, u2, u4, u5, u1 = P["U27.3"], P["U27.2"], P["U27.4"], P["U27.5"], P["U27.1"]
c1, c2, k, a = P["C91.1"], P["C91.2"], P["D9.1"], P["D9.2"]
r1, r2 = P["R79.1"], P["R79.2"]
VG1, VR, VT, VA, VGND = (140.35, 59.85), (143.6, 60.1), (143.4, 63.55), (140.32, 64.1), (140.9, 60.3)
V5 = (u5[0], 64.29)
T = lambda net, layer, w, pts: {"net": net, "layer": layer, "w": w, "pts": [list(p) for p in pts]}
plan = {
 "remove": [
  {"t": "V", "net": "GND", "at": [140.262, 61.04]},
  {"t": "T", "net": "GND", "layer": "F.Cu", "a": [140.562, 61.04], "b": [140.262, 61.04]},
  {"t": "T", "net": "GND", "layer": "F.Cu", "a": [141.239059, 61.04], "b": [141.501559, 61.3025]},
  {"t": "T", "net": "GND", "layer": "F.Cu", "a": [141.239059, 61.04], "b": [140.562, 61.04]},
  {"t": "T", "net": "VDD_GPS", "layer": "In3.Cu", "a": [144.212, 64.29], "b": [142.262, 64.29]}],
 "tracks": [
  # F.Cu: U18 pad 2 (TXD1) east, north under the module, west along the top strip to VG1
  T("/GNSS/GNSS_TXD", "F.Cu", 0.15, [P["U18.2"], (142.4, 62.4025), (142.7, 62.1025), (142.7, 60.0), (142.4, 59.7), (140.5, 59.7), VG1]),
  # F.Cu: U18 pad 3 (RXD1) west, down the gap between C45 and the pad row to VA
  T("Net-(D9-A)", "F.Cu", 0.15, [P["U18.3"], (140.59, 63.5025), (140.32, 63.7725), VA]),
  # F.Cu: U18 pad 1 GND to the new via VGND (old via at 140.262/61.04 removed: it stood in U27's way)
  T("GND", "F.Cu", 0.3, [P["U18.1"], (140.9, P["U18.1"][1] - (x18 - 140.9)), VGND]),
  # F.Cu: ESP side MCU_RX ends in VR, MCU_TX goes down to VT
  T("/MCU_RX", "F.Cu", 0.15, [(144.0615, 60.39), (143.89, 60.39), VR]),
  T("/MCU_TX", "F.Cu", 0.15, [(144.912, 60.64), (143.65, 60.64), (143.4, 60.89), VT]),
  # In3: VDD_GPS horizontal split at V5
  T("VDD_GPS", "In3.Cu", 0.3, [(144.212, 64.29), V5]),
  T("VDD_GPS", "In3.Cu", 0.3, [V5, (142.262, 64.29)]),
  # B.Cu: U27
  # B.Cu: Y north, then east into VR above LED3 pad 3 (a diagonal into VR would cut the pad corner)
  T("/MCU_RX", "B.Cu", 0.15, [u4, (u4[0], VR[1] + 0.3), (u4[0] + 0.3, VR[1]), VR]),
  T("/GNSS/GNSS_TXD", "B.Cu", 0.15, [VG1, (140.35, u2[1] - 0.35), (140.7, u2[1]), u2]),
  T("GND", "B.Cu", 0.2, [u3, (u3[0], VGND[1] + (u3[0] - VGND[0])), VGND]),
  T("VDD_GPS", "B.Cu", 0.2, [u5, V5]),
  # B.Cu: C91 next to U27, VDD_GPS to V5, GND to the GND via of C45 (139.75, 63.51)
  T("VDD_GPS", "B.Cu", 0.2, [c1, (V5[0] - (V5[1] - c1[1]), c1[1]), V5]),
  T("GND", "B.Cu", 0.2, [c2, (c2[0] - (c2[1] - 63.51), 63.51), (139.75, 63.51)]),
  # B.Cu: D9 and R79
  T("Net-(D9-A)", "B.Cu", 0.15, [VA, (VA[0], a[1] - (a[0] - VA[0])), a]),
  T("Net-(D9-A)", "B.Cu", 0.15, [r2, (r2[0], a[1] + (r2[0] - a[0])), a]),
  T("/MCU_TX", "B.Cu", 0.15, [k, (VT[0] - 0.35, k[1]), (VT[0], k[1] - 0.35), VT]),
  T("VDD_GPS", "B.Cu", 0.2, [r1, (142.812 - (67.79 - r1[1]), r1[1]), (142.812, 67.79)])],
 "vias": [
  {"net": "/GNSS/GNSS_TXD", "at": list(VG1), "d": 0.3, "drill": 0.15},
  {"net": "/MCU_RX", "at": list(VR), "d": 0.3, "drill": 0.15},
  {"net": "/MCU_TX", "at": list(VT), "d": 0.3, "drill": 0.15},
  {"net": "Net-(D9-A)", "at": list(VA), "d": 0.3, "drill": 0.15},
  {"net": "GND", "at": list(VGND), "d": 0.4, "drill": 0.2},
  {"net": "VDD_GPS", "at": list(V5), "d": 0.3, "drill": 0.15}]}
for t in plan["tracks"]:
    print(t["net"], t["layer"], [tuple(round(c, 3) for c in p) for p in t["pts"]])
json.dump(plan, open(sys.argv[2], "w"), indent=1)

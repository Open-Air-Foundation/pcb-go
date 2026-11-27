"""Re-layout C, 2026-11-27: Q6 and NT1 beside the cell fuse F2; the In2 cell-return zone goes (R-V3-57).
Tanapat: "ถ้าหากว่าย้าย mosfet สีเหลืองแล้วลดขนาด zone ให้อยู่แถวนั้นหละ", then "ทำเลย".
usage: first  <KiCad python> tools/west/q6_to_f2_board.py BOARD.kicad_pcb   (parts, zones, logo, two labels)
       then   <KiCad python> relayout_2026-11-27_q6_to_f2.py BOARD.kicad_pcb (tracks and vias, refill; this file)
Plan of the copper: layout/tools/west/q6_to_f2_plan.py (hand.py).
- Q6 (109.155, 100.655) -> (102.732, 90.20), NT1 (108.0, 99.35) -> (103.55, 92.00), both turned to 270.
- F.Cu zones: /CELL- from F2 pad 2 to Q6, /BAT- round Q6 and NT1 pad 1, GND round NT1 pad 2 with four vias.
  The /CELL- zone bat-return on In2 (114 mm2) and /CELL-'s eight vias are gone.
- Gate to R68 (which stays) down the strip on x 102.732; the /BAT- sense line down x 104.6 to its via (110.40, 99.90).
Checks (scratch copies):
- DRC 172 -> 172, the same items; unconnected 0, parity 0. angles.py 0, bend check 0, AE1 and necks as before.
- 3D contact sweep (tools/clash_sweep.py, margin 0 and 0.3): the same lists as before; Q6 and NT1 meet nothing.
- +3.3V on In2: 2 pieces -> 1. The top band has two feeds now: the 0.2 mm track under BT1's screw and the west
  strip, 1.16 mm at its narrowest (beside BT1's minus pad). U8 to the top band's loads: 43.1 -> 16.8 mOhm.
- DC solver, 2 A charge: CELL- F2 to Q6 13.2 -> 1.4 mV; battery-side copper 28 -> 22 mOhm.
  Ground: 1.8 -> 2.3 mV (battery, 1.28 A), 5.6 -> 6.5 mV (charge, 2.91 A). +3.3V to the farthest load 8.3 -> 4.4 mV.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    if t.Type() == pcbnew.PCB_VIA_T:
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {}
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_ARC_T:
        have.setdefault(json.dumps(key(t)), []).append(t)
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", len(missing), missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)].pop())
not_free = [json.dumps(k) for k in d.get("not_free", [])]
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(json.dumps(k) not in not_free)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

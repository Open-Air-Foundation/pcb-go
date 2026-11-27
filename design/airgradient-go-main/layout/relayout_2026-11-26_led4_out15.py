"""Re-layout C, 2026-11-26: LED4 from U20 pins 16-18 and ground vias beside the GNSS feed (R-V3-55, R-V3-56;
Tanapat, after the check by nine agents: "v1 เลือก3แก้ที่เหลือเลย"). usage: <KiCad python>
relayout_2026-11-26_led4_out15.py BOARD.kicad_pcb (project files beside it).
Before it: eco/sch_eco_2026-11-26_led4_out15.py on the schematic, then pcb_import.py (6 pad nets set).
Plans: layout/tools/led/led4_east_plan.py and layout/tools/gps/gnd_vias_plan.py (hand.py), spots from
layout/tools/gps/gnd_via_spots.py.
- LED4's lines leave U20's east side, go down In2 at x 151.99-152.45 and east at y 69.00-69.46 into the neck. The old
  run down x 154.75-155.45 lay in the antenna's clear area and crossed under the feed with no ground between.
- Ground vias: (152.95, 66.70) north of C86, U18 pin 10's centre (151.202, 70.103), (161.30, 71.06) south of the
  clear area. ePaper MOSI (B.Cu, y 69.74) steps 0.16 mm north for 1.5 mm under U18 pin 10.
Checks:
- DRC 172 -> 172, the same items (scratch copies); unconnected 0, parity 0 with the changed schematic.
- angles.py 0, bend check 0, pad audit 0 off-centre. Twins, doubled pieces, necks and AE1 as before.
- Every crossing under the feed has In1 ground over it (LED4: 0% -> 100%; MCU_RX on B.Cu 83% as before).
- Ground vias with their centre within 1 mm of the feed: 3 -> 5; within 1.2 mm: 5 -> 7.
- +3.3V on In2 still 2 pieces (-9.7 mm2). DC solver: +3.3V 8.2 -> 8.3 mV, the rest unchanged.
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

"""Re-layout C, 2026-11-27: 18 more stitching vias between the two ground planes, under the larger parts (R-V3-59).
Tanapat, to "ถ้ายอมให้วางใต้ชิ้นส่วนได้ จะเพิ่มได้อีก": "ทำเลย".
usage: <KiCad python> relayout_2026-11-27_gnd_stitch_under.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-27_gnd_stitch.py). Positions: layout/tools/planes/gnd_stitch.py --plan OUT --under-parts
--keep-clear U12,U10,Y1.
- Vias 0.4/0.2 under parts of three pads or more: U26 (memory module) 5, U4 (ESP32-C5 module) 4, U6 (buzzer) 3,
  U16 (S12) 3, CN2 2, CN1 1. Those parts had 25, 42, 3, 49, 6 and 4 vias under them already.
- Kept clear: two-pad parts (F2 among them: no ground beside the cell's unfused node, R-V3-42), the SHT4x (SEN-02),
  the SGP41, the crystal (RF-22), every rule area, power copper as in the first step.
- Sources: ESP32-C5-MINI-1 datasheet v1.4 p52 (the EPAD may be soldered to the base board's ground) and Espressif
  hardware design guidelines 2026-10-12 p26 (dense ground vias on the base board); the S12 product specification
  PSP15871 Rev4 states no limit for the board under the sensor (its reflow instruction TDE16239 is not in
  documents/); memory module requirements R-10 (its bottom is covered by mask). The board tents vias on both sides.
Checks (scratch copies):
- Ties 236 -> 254. Distance to the nearest tie: median 1.74 -> 1.60 mm, 95 % 4.30 -> 3.95 mm. Area further than
  3.7 mm: 254 -> 178 mm2. Signal vias over 5.08 mm from a ground via: 8 -> 8.
- DRC 172 -> 172, item for item; unconnected 0, parity 0. angles.py 0, bend check 0, necks, twins, AE1 as before.
- +3.3V on In2 one piece (narrowest 0.84 mm), VDD_SW on In3 two pieces (0.36 mm), as before. DC solver: +3.3V
  5.9 -> 6.0 mOhm, 4.8 mV unchanged; ground unchanged.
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

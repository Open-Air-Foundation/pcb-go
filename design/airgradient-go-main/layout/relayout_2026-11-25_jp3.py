"""Re-layout C, 2026-11-25: JP3 (the VDD_SPL rail select) beside U13, the SPL07 it feeds (Tanapat: "เอา jumper ของแต่ละตัวไป
ไว้ใกล้กับ sensor ตัวนั้นอย่างของ U13 ยังอยู่ไกล").
usage: <KiCad python> relayout_2026-11-25_jp3.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-25_c90.py)

The jumpers and their loads, JP.2 to the load's nearest supply pad: JP1 -> U10 3.2 mm, JP2 -> U12 3.2, JP3 -> U13 16.2,
JP4 -> U16 1.8, JP5 -> U18 (GNSS) 9.5, JP6 -> CN3 3.5, JP7 -> U17 2.3, JP8 -> U14 4.5 (its caps 1.2-2.5). JP3 moves. JP5:
no spot within 8 mm of U18 on F.Cu, nor within 4 mm of C65 on B.Cu (courtyards of L3, C45, D3/D5, Q5, R43, U20, FPC1,
C48, D4, C64/C65; tracks and vias east of U18): it stays (tools/jumpers/jp_spot.py).
JP3: from (156.695, 123.495) to (143.1, 131.7) rot 90, the nearest spot (jp_spot.py) whose courtyard meets no other, whose
pads keep 0.15 mm from other copper, and whose in-pad vias (0.5/0.3, as JP1/JP5/JP8 have) land in In3 VDD_SW (pad 1) and
In2 +3.3V (pad 3). The spot beside C57 (142.8, 132.4) had no way into C57.2 past pad 3 and SDA's via. Pad 2 runs east,
then at 45 degrees down to (145.222, 133.47), where the old VDD_SPL via stood, onto the existing lead to U13.10, C52, C57
and U13.1. Removed: JP3's old leads and their two vias (VDD_SW, +3.3V), the VDD_SPL trunk (F.Cu 14 mm, In3 4.5 mm, two
vias). VDD_SPL 19.5 -> 6.3 mm, 2 -> 0 vias; JP3.2 to U13.1 16.2 -> 3.5 mm.
Checks: DRC 113 -> 113, no new item; parity 0; unconnected 104, the same items; zone pieces unchanged (planes +1.4 to
+3.8 mm2: four vias out, two in); no plane neck; bend check 0; no pad exit off the grid; no free end, loose via, doubled
piece or twin; new copper >= 0.184 mm and holes >= 0.284 mm from other copper; DC solver: VDD_SPL JP3 to U13
48.0 -> 6.2 mOhm, GND charging unchanged (4.9 mV; the A1B12 north via 0.83 -> 0.85 A, 85 % of PWR-52).
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
N = lambda v: int(round(v * 1e6))


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


fp = b.FindFootprintByReference("JP3")
assert abs(fp.GetPosition().x - N(156.695)) < 2000 and abs(fp.GetPosition().y - N(123.495)) < 2000, "JP3 is not at its old place (already applied?)"
have = {json.dumps(key(t)): t for t in b.GetTracks()}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board", missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
fp.SetPosition(pcbnew.VECTOR2I(N(143.1), N(131.7))); fp.SetOrientationDegrees(90)
for k in d["add"]:
    k = k[:-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added, JP3 at (143.1, 131.7) rot 90" % (len(d["remove"]), len(d["add"])))

"""Re-layout C, 2026-11-25: SDA through the SGP41's pin 3 (U10.3) as Tanapat drew it in green (screenshot of step 32's result:
"ทำไมไม่ลากแบบเส้นเขียว"; after I said it would not fit: "ถ้าลงไม่ได้ก็ฃองขยัง via อื่น").
usage: <KiCad python> relayout_2026-11-25_sgp_sda.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-25_twins.py)

Before: SDA came down from its via (151.05, 131.75) on B.Cu at x 151.414 to a T at (151.414, 133.808), and U10.3 hung off it
on a 0.64 mm stub. Now (scratch step51, tools/sgp_sda/): from the via at 45 degrees to the pad centre's x, straight down into
U10.3 from the north, out of the pad to the west, at 45 degrees up to the trunk at y 133.8077; the pad sits on the line.
Two vias stood in the way, and each moved the least that clears it:
- the 'usb' group's GND via beside the D- via, (152.1, 132.45) -> (152.35, 132.375), 0.26 mm: the nearest spot with copper
  >= 0.15 mm and hole >= 0.2 mm to everything (find_gnd.py). It is 0.63 mm from the D- via now (was 0.87).
- Net-(U10-VDD)'s via, (151.112, 134.29) -> (150.762, 134.29), 0.35 mm west onto its own B.Cu lead (the lead's 45-degree
  kink goes; its F.Cu run along y 134.29 is 0.35 mm longer).
SDA 255.3 -> 256.0 mm, Net-(U10-VDD) 9.15 -> 9.36 mm.
Checks: clearances of the moved vias and the new SDA (local_clear.py): copper >= 0.170 mm (rule 0.10), hole to copper
>= 0.270 (rule 0.20), hole to hole >= 0.378 (rule 0.20). DRC 115 -> 115, no new item; parity 0; unconnected 104, the same
items; zone pieces unchanged (+3.3V and VDD_SW fill +0.06 mm2); bend check 0; no pad exit off the grid; twin and in-pad
scans 0; DC solver output unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks()}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
groups = {g.GetName(): g for g in b.Groups()}
for k in d["add"]:
    k, gname = k[:-1], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

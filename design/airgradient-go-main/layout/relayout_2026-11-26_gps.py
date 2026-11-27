"""Re-layout C, 2026-11-26: GPS step (Tanapat: "ลากที่ละส่วน เช่นตอนนี้ทำ LED ต่อไปทำ GPS").
usage: <KiCad python> relayout_2026-11-26_gps.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-26_led_part2.py). The routes are layout/tools/gps/gps_plan.py, drawn by layout/tools/hand/hand.py.

The GNSS feed of R-V3-31 and R-V3-34, as the board had it before the copper was cleared (7a187ca); the parts have not
moved.
- 0.5 mm from AE1.1 through L4 to L5 (the T node), at y 67.89; a 45-degree piece inside AE1.1 takes the end to the
  pad's centre (RT-10).
- 0.25 mm on into C86, and from C86 into U18 pin 11.
- Ground vias beside it at (153.55, 68.45) and (153.50, 66.25), and U18 pin 10's at (152.40, 70.50).
- Two old ground vias do not return:
  - (153.462, 69.75): ePaper BUSY (In3) and MOSI (B.Cu) pass there now.
  - (152.162, 68.155): it would touch U18 pin 12 (rule 7).
Checks:
- DRC 172 -> 172, the same items (scratch copies); parity 0; unconnected 30 -> 26.
- angles.py 0, bend check 0, pad audit 0.
- No other F.Cu signal or via within 1 mm of the feed. 2 ground vias within 1 mm (6 in R-V3-34).
- AE1: GNSS_T at 1.34 mm, the feed that R-V3-31 allows; VDD_SW (In3) 1.96 mm as before.
- DC solver: VDD_SW to JP5 +2.0 mOhm.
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

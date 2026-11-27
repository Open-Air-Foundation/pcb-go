"""Re-layout C, 2026-11-27: 73 stitching vias between the two ground planes (R-V3-59).
Tanapat: "ตรวจหน่อยว่าต้องเชื่อม GND1 กับ GND2 เข้าด้วยกันไหม ถ้าต้องเชื่อม via ทำเลย".
usage: <KiCad python> relayout_2026-11-27_gnd_stitch.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-27_l3_swap.py). Where the vias stand comes from layout/tools/planes/gnd_stitch.py (--plan).
- In1 "GND" and In4 "GND2" were tied by 163 ground vias and plated ground holes, with wide gaps: a point of the
  planes up to 11.3 mm from the nearest tie, 36 signal vias with no ground via within 5.08 mm (HS-21).
- 73 vias 0.4/0.2 added: none under a part, none in a rule area (battery contacts, antenna), none into power copper;
  inside the +3.3V and VDD_SW planes only with 0.6 mm of that plane's copper round the clearance hole.
Checks (scratch copies):
- Ties 163 -> 236. Distance to the nearest tie: median 2.42 -> 1.74 mm, 95 % 7.04 -> 4.30 mm. Area further than
  3.7 mm: 790 -> 254 mm2. Signal vias over 5.08 mm from a ground via: 36 -> 8.
- DRC 172 -> 172, item for item; unconnected 0, parity 0. angles.py 0, bend check 0, necks, twins, AE1 as before.
- +3.3V on In2 one piece, VDD_SW on In3 two pieces, as before; their narrowest widths unchanged (see intake.md).
  DC solver: +3.3V to the farthest load 4.7 -> 4.8 mV, VDD_SW 18.2 -> 18.4 mOhm, ground unchanged.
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

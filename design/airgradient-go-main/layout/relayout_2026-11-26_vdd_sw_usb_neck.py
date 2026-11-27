"""Re-layout C, 2026-11-26: VDD_SW's neck beside USB1 on In3 (Tanapat: "แก้ที่เหลือเลย"). usage: <KiCad python>
relayout_2026-11-26_vdd_sw_usb_neck.py BOARD.kicad_pcb (project files beside it; after relayout_2026-11-26_bends2.py).
Plan: layout/tools/planes/vdd_sw_usb_neck.py.
- The main VDD_SW pour hung together through one neck 0.254 mm wide at (149.49, 134.63), between the clearances of
  USB1 pad 4 and of C44.1's ground via. The zone's minimum width is 0.25 mm.
- The via moves from (149.962, 134.29) to (150.197, 134.29), straight above C44.1; the lead is one straight piece.
Checks:
- The pour stays in one piece with every neck under 0.45 mm opened (before: two pieces from 0.26 mm).
- DRC 172 -> 172, the same items (scratch copies); unconnected 0, parity 0.
- angles.py 0, bend check 0, pad audit, twins, doubled pieces, necks, AE1 and the DC solver as before.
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

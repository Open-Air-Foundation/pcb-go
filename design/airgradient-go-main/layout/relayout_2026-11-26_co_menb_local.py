"""Re-layout C, 2026-11-26: CO_MENB between R70.1 and U22.2 on In3 (Tanapat: "ใช้ IN3 แทน"). usage: <KiCad python>
relayout_2026-11-26_co_menb_local.py BOARD.kicad_pcb (project files beside it; after relayout_2026-11-26_vdd_sw_neck.py).
Plan: layout/tools/co/menb_local.py.
- A via in U22.2's centre. A F.Cu stub from R70.1 to a via at (144.60, 104.60). In3 between them.
- The link to U17.10 is not drawn: U17.10 has no way out on any layer (Reports/.../co-2026-11-26/HANDOFF.md).
Checks:
- DRC 172 -> 172, the same items (scratch copies); unconnected 2 -> 1.
- angles.py 0, bend check 0, pad audit 0.
- Twins, doubled pieces, necks and AE1 as before. VDD_SW (In3) -3.9 mm2, still 3 pieces. DC solver unchanged.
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

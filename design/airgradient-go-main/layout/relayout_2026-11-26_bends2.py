"""Re-layout C, 2026-11-26: twelve bends the nine-agent check found (Tanapat: "แก้ที่เหลือเลย"; his rule: every bend 45
degrees). usage: <KiCad python> relayout_2026-11-26_bends2.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-26_led4_out15.py). Plan: layout/tools/bends/bends_plan.py, which says what each one was.
- Turns of 90 and 135 degrees beside a via: ePaper CS (131.295, 70.607), +3.3V at R39/R40, SDA (151.35, 70.95).
- 45-degree pieces shorter than the track is wide: VDD_EXP at U17 pins 14/15, GND from C39.1 to U12.4, +3.3V at CN2.1,
  Q3's gate, GND at C32.1, SDA at the via (153.579, 104.321), C48.2 to D4.2 and its via.
- Left: the USB shell's 1.0 mm track into USB1.3 and USB1.4. Its 0.29 mm pieces lie inside the pads, and the straight
  line between the pads' centres is closed by the GND via at (151.262, 134.84).
Checks:
- DRC 172 -> 172, the same items (scratch copies); unconnected 0, parity 0.
- The bend checker of the check (layout/tools/bends/check_bends.py): turns to fix 3 -> 0, short pieces to fix 10 -> 1
  (the USB shell). angles.py 0, bend check 0, pad audit as before.
- Twins, necks, AE1 and the planes as before; one more same-net pair, the leads of U17 pins 14 and 15 (0.5 mm pitch).
- DC solver: VDD_EXP 2.9 -> 3.6 mOhm at 0 A, the rest unchanged.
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

"""Re-layout C, 2026-11-26: EN_PM1 from U17 (Tanapat: "ลากของ U17"; then, shown that INT, PRTRG and EN_SW cannot get out of
U17's corner, he chose "หาที่ใหม่ให้ U17": EN_PM1 now, the place for U17 next).
usage: <KiCad python> relayout_2026-11-26_en_pm1.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-26_esp_signals.py)

EN_PM1: U17 pin 3 (P1) to R38.1 and U15.8 (the PM sensor's enable). The router on F.Cu and B.Cu (In3 closed, the crystal
guarded: tools/esp_sig/prep_esp.py): 42.9 mm, 4 vias 0.3/0.15; pad exits, angles, pad centres. Its via by R38 stood 0.195 mm
(hole) from R38.2: moved 0.015 mm (tools/pad_fix/via_off_pad.py, VOP_DETECT=0.125 VOP_GAP=0.13 --only /EN_PM1).
Not done, and why (scratch step66): INT (pin 7) is closed in by CHG_INT and U5-TS on F.Cu and B.Cu, NT1's GND pour and BT1's
pad; EN_SW (pin 9) by the /BAT- pour under the pad row and, past it, ePaper MOSI and ACC_INT on B.Cu and Q6/R68; PRTRG
(pin 2) gets out north but both ways past the battery cut-out are full (F/B; In2 there is the +3.3V plane's only link
north; In3 closed). In2 under U17 is the /CELL- pour. CO_MENB (pin 10) waits for the CO step (R70, U22 not fitted).
Checks: DRC 172 -> 172, the same items; parity 0; unconnected 55 -> 53; angles.py all 0, bend check 0, pad audit 0; no free
end, loose via, loop, twin or doubled piece; zones the same pieces (In1/In4 GND -2 mm2, In3 VDD_SW -2 mm2); no plane neck.
20 pieces in (16 tracks, 4 vias), none out; no group, unlocked.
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

"""Re-layout C, 2026-11-26: every track that meets a pad ends at its centre, and no via stands in or on the edge of a pad.
Tanapat, after the pad-centre fix on U26: "เช็คทุกตัวที่อยู่ใน pcb ทุก pad", was shown the audit of all 811 pads and the vias on
pads, then: "แก้ทั้งหมด".
usage: <KiCad python> relayout_2026-11-26_pad_entries.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-26_pad_centres.py)

Start: board c6b06365. Audit (Reports/GO-v3-new-layout-2026-11-21/check-2026-11-26-c6b06365/pad_audit): of the tracks meeting a
pad, 229 ended inside it off the centre, 14 reached the centre and left a stub, 1 ended on the pad's edge (C25.1), 2 ran
through a pad (C20.2 turning 90 degrees inside it, L3.1), 2 joined on a T inside a pad (CN1.1, R42.2), 3 crossed a pad and
never reached its centre (C6.2, R77.2, U10.7); 2 GND pieces lay wholly inside U22.15 joined to nothing; 40 vias stood in or
within 0.05 mm of a small pad (rule 7). How (scratch step64, tools/pad_fix/README.md):
1. U22.15's two loose pieces out.
2. tools/angles/pad_centres.py (ends more than 0.01 mm off: the router grid leaves up to 0.007 mm, a jog that short is junk).
3. tools/pad_fix/pad_fix_hand.py stubs: 13 stubs, and U4.21's dangling two-piece /EEPA stub, out; pad_centres.py again.
4. pad_fix_hand.py hand: C25.1, C20.2, L3.1, C1.1, CN1.1, R42.2, R77.2, U10.7 carried through the centre; the PMID via
   between C3.2 and C6.2 (0.4 mm gap, a 0.5 mm via) to C6.2's centre, the 0.75 mm track from C3.2 run on to it.
5. tools/pad_fix/via_off_pad.py: 21 vias moved off their pads (0.005-0.525 mm), the tracks carried; D4.2, FPC1.5, FPC1.12,
   U15.1 (signals), U8's GND via between its pin rows and C11.1's lower GND via (0.11 and 0.02 A) dropped to 0.3/0.15 to
   fit; R47.1 (+3.3V to an address resistor) and R66.1 (/MOSI) to their pad's centre, nothing off the pad fitting.
6. pad_fix_hand.py vias: C9.1 (U3-BAT) under its pad, R18.1 (TS) onto its track left of the pad.
Left in their pads, on purpose: U5.15/U5.16 (charger GND and SW pins, 2 + 4 vias: the SW current, 95 % of PWR-52 already,
no room outside a 2.5 x 3 WQFN pin), L1.1's two vias inside the inductor pad (SW), U17.17/U20.47/U22.15 thermal pads, and
the vias at a pad's centre (C30.2, C66.2, R19.1, U3.C2, U9.5, now C6.2, R47.1, R66.1, the jumpers): filled and capped.
Checks: pad audit 0 off-centre / edge / stub / through / junction / over; angles.py 0 / 0 / 0 / 0 / 0 / 0; bend check 0;
DRC 172 -> 172 (all severities), the same items (USB pair uncoupled length 9.134 -> 9.140 mm, over its 9 mm before); parity
0; unconnected 67, the same; no pad exit off the grid, in-pad sliver, free end, loose via, loop, twin or doubled piece;
zones the same pieces (In3 VDD_SW +2.3 mm2, In1/In4 GND +0.5/+0.7, In2 Pack+ -0.12); no plane neck; return path one run
shorter (U3-BAT); DC solver: no change over 0.3 mW, the GND via at USB1 (149.86, 129.65) 0.85 -> 0.88 A (88 % of PWR-52).
301 pieces out (277 tracks, 24 vias), 510 in (486, 24), groups and lock flags kept.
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
groups = {g.GetName(): g for g in b.Groups()}
not_free = [json.dumps(k) for k in d.get("not_free", [])]
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(json.dumps(k) not in not_free)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

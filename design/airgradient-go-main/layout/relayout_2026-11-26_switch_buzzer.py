"""Re-layout C, 2026-11-26: the two push buttons and the buzzer (Tanapat: "เิดิน routing ของ switch กับ buzzer"). New group 'ui',
75 items, added only.
usage: <KiCad python> relayout_2026-11-26_switch_buzzer.py BOARD.kicad_pcb    (project files beside it)

Start: the board as Tanapat saved it (72bb4460: ePaper D/C at (117.5, 108.4) straightened by hand). Nets: SW1 /QON
(SW1.1, Q7.3, U5.7) and /QON_3V3 (Q7.2, R78.2, U4.9); SW2 /IO28 (SW2.1, C34.2, R36.1, U4.4); buzzer /BUZZ (U4.20,
R23.1), Net-(Q4-B) (R23.2, Q4.1), Net-(Q4-C) (Q4.3, U6.2, D6.2). How (scratch step57, tools/switch_buzzer/):
1. ccd19ab5's copper of /IO28, /BUZZ, Q4-B and Q4-C (every part on them stands as there), what clashes dropped, and its
   In3 pieces dropped (In3 stays closed to signals: the VDD_SW pour). Q4-B and Q4-C come whole from there.
2. The gaps by the grid router (tools/epaper_router/route.py), In3 closed, no via within 0.07 mm of a pad.
3. U5.7 (/QON) is closed in: the Pack+ pour on F.Cu to the west, the SW pour to the east, and no 0.4 via fits by the pad
   (a Pack+ via 0.16 mm off its west end, between U5's pads and U16's GND pad on B.Cu). A 0.3/0.15 via under U5's body at
   the pad's inner end, (150.85, 117.53): copper >= 0.175 mm to U5.8, U5.6 and the SW vias; In2 there is the SW strip.
   From it the router reaches Q7 on B.Cu and F.Cu.
4. Pad exits onto the 45-degree grid (tools/bends/pad_exits.py, 10 fixed); a 0.05 mm sliver in R78.2 out; Q4-C's D6
   branch, which stopped 0.09 mm off the Q4-U6 diagonal, now meets it end to end (a perpendicular T).
Lengths: /QON 38.3 mm (4 vias), /QON_3V3 20.1 mm (4), /IO28 26.8 mm (0), /BUZZ 18.1 mm (2), Q4-B 1.5 mm, Q4-C 9.1 mm.
Checks: DRC 113 -> 113, no new item; parity 0; unconnected 104 -> 93 (the six nets, no other net changed); zone pieces
unchanged (planes -6 mm2 each for the new vias; In2's SW strip 13.2 -> 12.5 mm2, one piece); no plane neck; bend check 0;
no pad exit off the grid; no free end, loose via, doubled piece, twin or loop; no new copper off its GND plane; DC solver:
the buzzer path U6 to Q4 0.8 mV at 0.13 A; SW charger to L1 1.8 mOhm unchanged, its worst via 1.06 -> 1.11 A (0.35 mm,
95 % of PWR-52, 4 K); +3.3V 6.4 -> 6.5 mV; GND unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
assert not any(g.GetName() == "ui" for g in b.Groups()), "group 'ui' is on the board (already applied?)"
assert not d["remove"]
g = pcbnew.PCB_GROUP(b); g.SetName("ui"); b.Add(g)
for k in d["add"]:
    k = k[:-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o); g.AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d added to group 'ui'" % len(d["add"]))

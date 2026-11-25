"""Re-layout C, 2026-11-25: the GND pads still off the planes, all 130 on 71 parts, each joined to In1/In4 (Tanapat: "เดิน GND
ที่เหลือต่อเลย"). New group 'gnd': 99 vias and 261 tracks (145.5 mm), added only; nothing else on the board changes.
usage: <KiCad python> relayout_2026-11-25_gnd.py BOARD.kicad_pcb    (project files beside it)

Start: the board as Tanapat saved it (080c786a: C40 0.09 mm down, its VDD_CN3 and GND leads redrawn by hand). The routed
board ccd19ab5 joined these pads through GND pours on F.Cu and B.Cu; this layout has no outer pours, so each pad gets a lead
and a via (as in the display GND step). How (scratch step44, tools/gnd_step/, run_gnd.sh):
1. ccd19ab5's GND leads, pad to first via, for the 105 pads whose part stands where it stood there; copies that clash per
   DRC, that hang on nothing, that stand in or within 0.35 mm of an inner power strip (a copied via had cut PMID's In2 strip
   in two), or that put a via in or within 0.05 mm of a pad other than an exposed pad, left out. 24 pads joined this way.
2. By hand:
   - U4 (ESP32-C5-MINI-1): vias in the gaps of the 3 x 3 EPAD as the module datasheet's land pattern shows (v1.4 Fig. 11-1,
     "via for thermal pad"); there the EPAD is one copper, in this footprint nine pads, so a 0.3 mm track through each row
     joins them and the row's two 0.3/0.15 gap vias. The west column (pads 46-60, next to the antenna keepout that ends at
     x 106.77) on a 0.3 mm spine at x 108.55 under the module, a 0.4/0.2 via at every second pad; corner pads 65 and 62
     joined inside the column, 62-1-2 along the south row with a via between 1 and 2, 42 and 43 a via each.
   - U17 (TCA6408A): pins 6 and 16 into the exposed pad; U17 stands inside In2's 'bat-return' (/CELL-), so no via of its
     own: pin 6 runs out west to the BMS GND via at (107.75, 98.3).
   - U20 (LP5036, bottom side): pin 37 to a via at the exposed pad's corner as ccd19ab5 had for pin 46; six 0.3/0.15 vias
     in the exposed pad (2.8 x 3.8 mm).
3. The rest by the grid router (tools/display_gnd/gnd_route.py) to a via where In1 and In4 both hold GND, or to GND copper
   already joined to the planes: first 0.3 mm leads with 0.4/0.2 vias, then 0.15 mm leads with 0.3/0.15 vias for the fine
   pads (U14, U15, U12, U22, U23) and the three the first pass missed; no via within 0.07 mm of any pad, none in an inner
   power strip. Lead ends redrawn as single straight or 45-degree pieces, pad to pad where two GND pads stand side by side
   (C68-C69, C17-C21, C57-C52, U14 6-5 and 8-7).
Long leads, and why: U12.4 and C39.1 (6.0 and 4.7 mm) run out through the neck of the SHT4x tab, which has no plane under
it; C39 to U12 is 0.5 mm. C50.1 (3.1 mm) and C47.1 (2.0 mm): In2's PMID strip and U25 leave no via spot nearer.
Checks on the installed board: DRC 115 -> 115, no new item; parity 0; unconnected 245 -> 115 (GND 130 -> 0, no other net
changed); In2's +3.3V plane and In3's VDD_SW pour keep their pieces (1 and 3; 2.4 % of fill area goes to via clearances);
every inner power strip's fill unchanged; vias in a pad only in U20's and U22's exposed pads; no via within 0.05 mm of a
pad; bend check unchanged; no loop or spur in 'gnd' (the U4 EPAD rows show as loops only because its nine pads share one
number).
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
assert not any(g.GetName() == "gnd" for g in b.Groups()), "group 'gnd' is on the board (already applied?)"
assert not d["remove"]
g = pcbnew.PCB_GROUP(b); g.SetName("gnd"); b.Add(g)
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
print("done: %d added to group 'gnd'" % len(d["add"]))

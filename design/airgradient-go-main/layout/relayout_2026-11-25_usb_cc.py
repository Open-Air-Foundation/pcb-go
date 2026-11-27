"""Re-layout C, 2026-11-25: the rest of USB (Tanapat: "ลากส่วนของ usb ให้เสร็จ"): CC1 (USB1.A5 to R7, 5.1K), CC2 (USB1.B5 to
R11, 5.1K) and the shield net Net-(C1-Pad2) (USB1's four shell legs, R1 and C1). D+/D-, VBUS and GND were done before
(D+/D- as Tanapat routed them). New group 'usb-cc', 4 vias and 25 tracks, added only.
usage: <KiCad python> relayout_2026-11-25_usb_cc.py BOARD.kicad_pcb    (project files beside it)

How (scratch step46, tools/usb_cc/): USB1, R7, R11, R1 and C1 stand as on the routed board ccd19ab5; its copper of the three
nets copied (40 pieces), what clashes per DRC dropped (10: CC1/CC2's B.Cu runs under the connector against the USB GND vias,
two 1.0 mm pieces of the shell ring against A1B12's new vias); the gaps by the grid router with In3 closed to them (it
had put CC2 on In3, across VDD_SW's pour), no via within 0.07 mm of a pad, CC2 before CC1 (the other order sent CC2 16 mm
round the charger); dangling copper by contact; ends redrawn straight or at 45 degrees into pads and via centres.
- CC1: A5 north on F.Cu, a 0.4/0.2 via between the VBUS runs, B.Cu along y 129.19 to the via at R7; 9.2 mm.
- CC2: B5 down, F.Cu at 45 degrees under the connector body, a via at (150.012, 133.29), B.Cu to the via at R11; 13.8 mm.
- Shield: shell legs 1-4 (0.2 mm, x 148.66), 4-3 (0.2 mm, y 135.29) and 2-3 (1.0 mm, from ccd19ab5); R1.2 and C1.2 to
  leg 1 as on ccd19ab5. The legs are joined by the metal shell too; the tracks make the netlist whole.
Checks: DRC 115 -> 115, no new item; parity 0; unconnected 115 -> 108 (the three nets 7 -> 0, no other net changed); every
pour's pieces and fill unchanged; no via in or within 0.05 mm of a pad or in an inner power strip; bend check unchanged;
no loop or spur in 'usb-cc'.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
assert not any(g.GetName() == "usb-cc" for g in b.Groups()), "group 'usb-cc' is on the board (already applied?)"
assert not d["remove"]
g = pcbnew.PCB_GROUP(b); g.SetName("usb-cc"); b.Add(g)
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
print("done: %d added to group 'usb-cc'" % len(d["add"]))

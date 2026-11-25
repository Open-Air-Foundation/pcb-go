"""Re-layout C, 2026-11-25: the e-paper panel's own nets (Tanapat: "เดิน signal ของ e-paper ต่อเลย"). New group 'epaper'.
usage: <KiCad python> relayout_2026-11-25_epaper.py BOARD.kicad_pcb    (project files beside it)

Nets: GDR, RESE, PREVGH, PREVGL, VCOM, the boost switch node Net-(Q5-D), the charge pump node Net-(C48-Pad2) and the nodes of
C41, C51, C53, C58 to FPC1 (the SPI lines to the panel were routed in step 16). Every part of them (L3, Q5, D3-D5, C48, R42,
R43, the 1 uF capacitors) stands as on the routed board ccd19ab5. The copper is replayed from relayout_2026-11-25_epaper.json
(nm; 'remove' and 'add', each added item with its group). How it was made (scratch step41, tools as in tools/spi_i2c_router/
with this step's nets, width 0.2 mm, the planes not counted as obstacles):
  1. ccd19ab5's copper of these nets on F.Cu, In3 and B.Cu (its GDR and RESE ran 13-15 mm on In2, the +3.3V plane now:
     left out); what DRC finds clashing dropped, then chains that reach no pad (83 copied, 64 kept).
  2. SDA (step 16) ran on B.Cu between C48.2 and D4.2, both on the charge pump node, and 0.3 mm from C48.1 on the boost
     switch node: its five pieces from (144.138, 65.657) to (135.512, 66.64) go and it is rerouted with B.Cu closed under
     the converter: In3 along y 68.44, a via at (135.662, 68.44), B.Cu up between FPC1 pins 19 and 21 (11.2 mm, 256.0 ->
     258.5 mm). The routed board's link C48.2 - D4.2 on B.Cu and its via to D3.1 come back.
  3. VDD_BAK (step 13) ran on B.Cu along y 71.0 under FPC1, between the lower pad row and the vias of the capacitor nodes:
     its piece x 133.0-140.0 goes to In3 (two 0.4/0.2 vias); microamps, no matter for the drop.
  4. route.py joins the islands left, no via in or on the edge of any pad (they would draw solder from the FPC pins): the
     capacitor nodes, PREVGH, PREVGL, VCOM and the switch node first, then RESE (In3 along y 69.54, 17.7 mm in all) and GDR
     (In3 along y 67.04, 17.5 mm; ccd19ab5 had 20.5 and 21.8 mm).
  5. Dangling copper by what the copper touches (scratch step41/ep_cleanup.py), jogs under 0.2 mm, pcb_tidy on the group.
  6. The In3 lines through the top edge's notch for the display (x 127.6-137.2, where In3 is 5.5 mm high) cut VDD_SW's pour
     north-west of the cell cut-out (it feeds JP6, CN3 pin 5): a 0.2 mm link with two 0.3/0.15 vias, 13.1 mm, In3 along
     y 69.99, F.Cu over the FPC, In3 along y 67.49 (group power-rails).
Checks on the installed board: DRC 115 -> 115, no new item; parity 0; unconnected 283 -> 265, every net of the panel joined
(SDA's U5.12 and the CO block's VDD_BAK left as before); no loop, no spur in the group; bend check unchanged; PREVGH to
PREVGL 0.20 mm at the closest (IPC-2221 B4, 31-50 V: 0.13 mm). GND of these parts comes with the GND step.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks()}
for k in d["remove"]:
    t = have.get(json.dumps(k))
    assert t is not None, ("not on the board (already applied?)", k)
    b.Delete(t)
groups = {g.GetName(): g for g in b.Groups()}
if "epaper" not in groups:
    g = pcbnew.PCB_GROUP(b); g.SetName("epaper"); b.Add(g); groups["epaper"] = g
for k in d["add"]:
    k, gname = k[:-1], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

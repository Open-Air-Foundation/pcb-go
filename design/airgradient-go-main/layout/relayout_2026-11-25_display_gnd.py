"""Re-layout C, 2026-11-25: SCL away from L2, the planes closed under L2, and GND of the display's parts (Tanapat, on a
screenshot of L2 with SCL along its right side: "เอาออกห่างจาก inductor แล้วปิดรูinductor แล้วเดิน gnd ของ display ต่อเลย").
New group 'display-gnd'.
usage: <KiCad python> relayout_2026-11-25_display_gnd.py BOARD.kicad_pcb    (project files beside it)

1. L2 (XGL4020-471MEC, the DC/DC's shielded inductor): the rule area 'l2-noplane' kept every pour and via out of all six
   layers under it, so In1/In2/In3/In4 had a 4.4 x 4.4 mm hole there. It now covers F.Cu only (no pour, no via between
   the two switch-node pads); the planes run under the body.
2. SCL on In3 ran down x 135.35, 0.24 mm from L2's body: it goes, and runs down x 136.012 instead (1.0 mm from the body,
   9.9 mm, one 45-degree leg at each end; 257.54 -> 257.55 mm in all).
3. GND of FPC1 (pins 8, 17, 25, 26), C41, C43, C45, C49, C51, C53, C54, C55, C58, D4, R42 and R43, each to a GND via
   where In1 and In4 both hold GND (scratch step42/gnd_obst.py + gnd_route.py: no via within 0.05 mm of any pad):
   - the capacitor row under FPC1 (C43, C58, C53, C51, C49 at y 69.67, 1.0 mm apart) has no room for a via per pad:
     one 0.3 mm track joins their pads 1, C54.1 and C55.1 drop onto it, and C54.1 runs to a 0.3/0.15 via at
     (134.587, 67.99) that FPC1 pin 17 shares on B.Cu;
   - FPC1 pin 8 (lower row) is boxed in by BUSY's via and by RESE, VDD_SW and RES on In3: its 0.3/0.15 via sits under the
     pad at (129.62, 70.80), hole 0.285 mm from RES (rule 0.2 + drill/2 = 0.275); ePaper CS on F.Cu (y 71.15) dips
     0.2 mm and VDD_BAK on B.Cu (y 71.0) dips 0.3 mm around it, inside the notch's 0.2 mm edge clearance (y 71.541);
     VDD_BAK's old end, 0.14 mm past its via at (132.862, 70.99), is trimmed to the via;
   - D4.1 and FPC1 pin 25 share one B.Cu lead to a via at (137.412, 64.49); R43.1 (the boost's sense return) has its
     via 0.7 mm away.
The copper is replayed from relayout_2026-11-25_display_gnd.json (nm; 'remove' and 'add', each added item with its group).
Checks on the installed board: DRC 115 -> 115, no new item; parity 0; unconnected 265 -> 249 (GND 150 -> 134, every GND
pad of these parts joined); no loop, no spur in display-gnd, spi-i2c, one-ldo; bend check unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)

z = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "l2-noplane"]
assert len(z) == 1, "rule area l2-noplane not found"
assert len(z[0].GetLayerSet().Seq()) == 6, "l2-noplane is not on six layers (already applied?)"
ls = pcbnew.LSET()
ls.AddLayer(pcbnew.F_Cu)
z[0].SetLayerSet(ls)


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks()}
for k in d["remove"]:
    t = have.get(json.dumps(k))
    assert t is not None, ("not on the board", k)
    b.Delete(t)
groups = {g.GetName(): g for g in b.Groups()}
if "display-gnd" not in groups:
    g = pcbnew.PCB_GROUP(b); g.SetName("display-gnd"); b.Add(g); groups["display-gnd"] = g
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
print("done: l2-noplane on F.Cu only; %d removed, %d added" % (len(d["remove"]), len(d["add"])))

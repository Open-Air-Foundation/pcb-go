"""Re-layout C, 2026-11-25: the two notes of the whole check on board ac53bf7e (Reports/.../check-2026-11-25-ac53bf7e;
Tanapat: "เช็คทั้งวงจรอีกรอบ", then "แก้").
usage: <KiCad python> relayout_2026-11-25_check_notes.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-25_sgp_sda.py)

1. ePaper SCLK and D/C on In3 ran 3.9 / 3.3 mm through the keepout 'bt1-minus-pad' (x 100.76-104.71, y 80.34-84.30; no
   plane on any inner layer around BT1-'s clip pad) at x 104.662 / 104.312: no plane above or below them there. Both move
   east as far as CS (x 105.612, kept) allows with the old 0.15 mm gaps: SCLK to x 105.262 (a 45-degree step from its via
   at (104.662, 78.89)), D/C to x 104.912 (a 45-degree step at y 79.2, above the keepout); its edge is 0.10 mm outside the
   keepout. The diagonals below keep their lines and start lower. Lengths unchanged (D/C 74.08 mm, SCLK 69.96 mm).
2. In1 GND and In2 +3.3V each kept a 0.19 mm2 lobe between USB1.4's leg and the hole west of it, on a 0.034 mm neck (DRC:
   two connection-width warnings, 0.0366 mm). Rule area 'usb1-leg-sliver' (no zone fill, In1 and In2 only, x 147.85-148.76,
   y 136.25-136.95) takes the lobe out; In3 and In4 hold it on necks of 0.1 to 0.25 mm and keep it.
Checks: DRC 115 -> 113 (the two connection-width warnings gone, nothing new); parity 0; unconnected 104, the same items;
zone pieces unchanged (In1/In2 fill -0.32 mm2 each); no plane neck under 0.1 mm; moved tracks >= 0.15 mm from other copper
(the D/C diagonal keeps its 0.146 mm to a CELL- via); no ePaper copper off its GND plane; bend check 0; DC solver unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
N = lambda v: int(round(v * 1e6))


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


assert not any(z.GetIsRuleArea() and z.GetZoneName() == "usb1-leg-sliver" for z in b.Zones()), "rule area 'usb1-leg-sliver' is on the board (already applied?)"
have = {json.dumps(key(t)): t for t in b.GetTracks()}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board", missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
for k in d["add"]:
    k = k[:-1]
    o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
a = pcbnew.ZONE(b); a.SetIsRuleArea(True); a.SetDoNotAllowZoneFills(True)
for off in (a.SetDoNotAllowTracks, a.SetDoNotAllowVias, a.SetDoNotAllowPads, a.SetDoNotAllowFootprints):
    off(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In1_Cu); ls.AddLayer(pcbnew.In2_Cu); a.SetLayerSet(ls)
a.SetZoneName("usb1-leg-sliver")
o = a.Outline(); o.NewOutline()                       # the zone's own outline (SetOutline would leave it empty)
for x, y in ((147.85, 136.25), (148.76, 136.25), (148.76, 136.95), (147.85, 136.95)):
    o.Append(N(x), N(y))
b.Add(a)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added, rule area usb1-leg-sliver" % (len(d["remove"]), len(d["add"])))

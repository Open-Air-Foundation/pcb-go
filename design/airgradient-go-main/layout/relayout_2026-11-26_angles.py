"""Re-layout C, 2026-11-26: every track on the 45-degree grid and every 45-degree cut at least the track width (Tanapat asked
"มีอันไหนที่ไม่ได้หัก 90 องศาอีกไหม", was shown the pieces off the grid and the short cuts, then: "แก้ทุกมุมหักให้เป็น 45 องศาหรือเส้นโค้ง").
usage: <KiCad python> relayout_2026-11-26_angles.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-26_charger_s12.py)

Found by tools/angles/angles.py on board 62690e8e: no corner sharper than 45 degrees, but 62 pieces off the 45-degree grid
(28 visible, up to 0.2 mm sideways: ePaper CS at x 105.6, y 73.4-76.0; I2C, SPI by U4, ePaper, GND, power-pin stubs; 34 hidden
under their own via) and 10 cuts shorter than the track width (they read as square corners: GND at the tail, VDD_S12, SDA,
SCL, USB CC1/CC2, C28-Pad2 by U19). Fixed by tools/angles/fix_angles.py, least copper moved first:
- 69 runs (the fixer also takes pieces 0.1-0.5 degrees off): 62 slid (an end moves along its on-grid neighbour, no new
  piece; never off a via's centre), 7 split into a straight and a 45-degree piece; copper moved at most 0.097 mm;
- 11 cuts grown to 1.0-2.0 x the track width (one of them made by the BAT+_RS fix);
- 4 dead ends (5 pieces) lying wholly inside one via removed (SDA on B.Cu and In3, SCL, BUZZ): the In3 one blocked SDA's fix.
Each change keeps from other nets what the old copper kept or 0.12 mm (holes 0.2 mm), and every node turns <= 45 degrees.
Arcs: none drawn; the 8 on USB_D+ are its tuning pattern. 37 nets, 169 pieces out, 168 in, no via moved, groups and lock
flags kept.
Checks: angles.py 0 / 0 / 0 / 0 (corner, off-grid visible, hidden, short cut); bend check 0; DRC 113 -> 113, no new item;
parity 0; unconnected 77, the same connections; no pad exit off the grid, no in-pad sliver, free end, loose via, doubled
piece, twin or loop; zones unchanged but In3 VDD_SW -0.02 mm2; no plane neck; return path the same; DC solver: BAT+_RS
9.4 -> 9.3 mV, C28-Pad2 (U19 to R32) 1.0 -> 1.1 mOhm (+0.2 mV at 1.13 A: the two bigger cuts by U19 keep less copper on
the pour's edge), the rest unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", len(missing), missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
groups = {g.GetName(): g for g in b.Groups()}
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

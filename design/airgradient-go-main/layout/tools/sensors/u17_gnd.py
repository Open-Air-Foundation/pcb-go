"""U17's GND lead from pin 6 out west to the BMS via (107.75, 98.3) (relayout_2026-11-25_gnd.py) lay across the only way out
of pins 7 (/INT) and 8 (/ACC_INT), which NT1's GND pour (west) and /BAT-'s pour (south) close in on F.Cu. It goes; the
exposed pad gets its own 0.3/0.15 via in its corner at (111.263, 97.015), where pin 16's lead already ends (0.83 mm from the
three In3 lines under U17's middle). That via stands in In2's 'bat-return' (/CELL-), as three BMS GND vias already do.
usage: KPY u17_gnd.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "gnd")
items = list(g.GetItems())
for a, c in (((109.388, 97.265), (108.783, 97.265)), ((108.783, 97.265), (107.75, 98.3))):
    hit = [t for t in items if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND" and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not on the board (already applied?)", a, c); items.remove(hit[0]); b.Delete(hit[0])
v = pcbnew.PCB_VIA(b); v.SetPosition(V(111.263, 97.015)); v.SetWidth(nm(0.3)); v.SetDrill(nm(0.15)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
v.SetNet(b.FindNet("GND")); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("U17: west lead out, EP via in")

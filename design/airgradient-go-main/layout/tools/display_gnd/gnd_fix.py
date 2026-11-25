"""Tidy two router leads in 'display-gnd': C51.1's lead ran north through C54.1, which the bus drop already joins (a loop):
it starts at C54.1 instead, one 45-degree leg into the line to the via (134.587, 67.99). FPC1.17's lead took three pieces
from the pad centre: one straight piece from inside the pad. usage: KPY gnd_fix.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "display-gnd")
GONE = [((136.47, 69.67), (136.262, 69.365)), ((136.262, 69.365), (136.262, 68.415)), ((136.262, 68.415), (135.837, 67.99)),
        ((134.12, 67.58), (134.312, 67.94)), ((134.312, 67.94), (134.412, 67.94)), ((134.412, 67.94), (134.587, 67.99))]
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND"]
for a, c in GONE:
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (a, c)
    tr.remove(hit[0]); b.Delete(hit[0])
for a, c, L in (((136.47, 68.623), (135.837, 67.99), pcbnew.F_Cu), ((134.12, 67.99), (134.587, 67.99), pcbnew.B_Cu)):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(0.2)); t.SetLayer(L)
    t.SetNet(b.FindNet("GND")); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("tidied: %d out, 2 in" % len(GONE))

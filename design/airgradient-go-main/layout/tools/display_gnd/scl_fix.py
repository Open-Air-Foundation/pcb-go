"""SCL's new In3 run: the router's end (136.012,127.44)-(135.362,128.09)-(135.35,128.2) has a 0.11 mm jog; one 45-degree
leg (136.012,127.538)-(135.35,128.2) instead. usage: KPY scl_fix.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "spi-i2c")
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/SCL" and t.GetLayer() == pcbnew.In3_Cu]
for a, c in (((136.012, 118.74), (136.012, 127.44)), ((136.012, 127.44), (135.362, 128.09)), ((135.362, 128.09), (135.35, 128.2))):
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (a, c)
    tr.remove(hit[0]); b.Delete(hit[0])
for a, c in (((136.012, 118.74), (136.012, 127.538)), ((136.012, 127.538), (135.35, 128.2))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(0.2)); t.SetLayer(pcbnew.In3_Cu)
    t.SetNet(b.FindNet("/SCL")); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("SCL end straightened")

"""Ends of the sensor routes redrawn (group 'sensors'): router joins at odd angles and a dip near R41 replaced by single
straight or 45-degree pieces that start inside the pad or end in the via. usage: KPY sensors_tidy.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "sensors")
items = list(g.GetItems())
L = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
def gone(net, a, c):
    hit = [t for t in items if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (net, a, c, len(hit)); items.remove(hit[0]); b.Delete(hit[0])
def track(net, pts, layer):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(0.2)); t.SetLayer(L[layer])
        t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
VDD, CS, INT = "Net-(U10-VDD)", "Net-(U14-CS)", "/ACC_INT"
# SGP41 VDD: one straight run on F.Cu into R41's via (0.18 mm from the GND via above it), U10.1 - C44.2 one piece on B.Cu
for a, c in (((151.112, 134.29), (155.212, 134.29)), ((155.212, 134.29), (155.512, 134.59)), ((155.512, 134.59), (155.647, 134.63)), ((155.997, 134.28), (155.647, 134.63))): gone(VDD, a, c)
track(VDD, [(151.112, 134.29), (155.997, 134.29)], "F")
for a, c in (((151.867, 135.86), (151.247, 135.864)), ((151.247, 135.864), (150.197, 135.87))): gone(VDD, a, c)
track(VDD, [(151.867, 135.86), (150.197, 135.87)], "B")
# ACC_INT at U17.8: from the via one 45-degree piece into the pad
for a, c in (((108.762, 98.59), (108.912, 98.44)), ((108.912, 98.44), (108.912, 98.34)), ((108.912, 98.34), (109.388, 98.265))): gone(INT, a, c)
track(INT, [(108.762, 98.59), (109.012, 98.34)], "F")
# ACC_INT at U14.12: straight down out of the pad, 45 degrees, west
for a, c in (((141.652, 135.66), (141.512, 135.89)), ((141.512, 135.89), (141.512, 135.99)), ((141.512, 135.99), (141.112, 136.39)), ((141.112, 136.39), (136.562, 136.39))): gone(INT, a, c)
track(INT, [(141.652, 135.66), (141.652, 135.9), (141.162, 136.39), (136.562, 136.39)], "F")
# U14 CS: R59.1 one 45-degree piece; under U14 a 45-degree piece and a straight drop into the via
for a, c in (((137.312, 133.24), (137.512, 132.94)), ((137.512, 132.94), (137.512, 132.89)), ((137.512, 132.89), (138.362, 132.04))): gone(CS, a, c)
track(CS, [(137.312, 133.09), (138.362, 132.04)], "F")
for a, c in (((140.862, 133.24), (140.862, 133.54)), ((140.862, 133.54), (141.612, 134.29)), ((141.612, 134.29), (141.662, 134.59))): gone(CS, a, c)
track(CS, [(140.862, 133.24), (140.862, 133.39), (141.662, 134.19), (141.662, 134.59)], "B")
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("ends redrawn")

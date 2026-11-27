"""The 32 kHz crystal lines by hand, and BUZZ out of their way (blocked best path, RT rule 'Blocked best path').
Group 'esp-sig' is made if missing (the board has no groups since Tanapat's save 8a81b2b1; it is dissolved at the end).
usage: KPY hand_xtal.py BOARD
The crystal lines must stay on F.Cu without a via (RF-21) from U4 pads 16/17 east to Y1, and BUZZ ran down x 122.912 on
F.Cu between them (U4.20 to its via at (123.10, 127.76)). BUZZ's F.Cu run from U4.20 to that via goes; the router lays it
again around the crystal (prep_esp.py keeps it 0.5 mm off the crystal lines, RT-08, and off Y1's courtyard on every layer,
RF-22). The copied pieces of group 'esp-sig' go (the routed board's crystal lines clash with the U4.63 GND via now).
XTAL_32K_N as on the routed board (R-V3-38) but its 45-degree piece 0.03 mm east, 0.5 mm off U4.18 (NC) for RT-08: U4.17 east 0.61, 45 degrees up to y 120.35, east to Y1.2, then 45 degrees and
up to C88.1. XTAL_32K_P: U4.16 east 1.0, 45 degrees down to y 122.85 (clear of U4.63's GND via at (122.212, 122.54)), east
to Y1.1, then down and 45 degrees to C87.1. Width 0.2 mm, group 'esp-sig'."""
import math
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
near = lambda p, q: math.dist(p, q) < 0.003
P = lambda t: ((t.GetStart().x / 1e6, t.GetStart().y / 1e6), (t.GetEnd().x / 1e6, t.GetEnd().y / 1e6))
g = next((x for x in b.Groups() if x.GetName() == "esp-sig"), None)
if g is None:
    g = pcbnew.PCB_GROUP(b); g.SetName("esp-sig"); b.Add(g)
for i in list(g.GetItems()):
    b.Delete(i)
BUZZ = [((121.520, 118.520), (121.682, 118.520)), ((121.682, 118.520), (121.912, 118.290)), ((121.912, 118.290), (122.012, 118.190)),
        ((122.012, 118.190), (122.562, 118.190)), ((122.562, 118.190), (122.912, 118.540)), ((122.912, 118.540), (122.912, 126.590)),
        ((122.912, 126.590), (122.662, 126.840)), ((122.662, 126.840), (122.662, 127.290)), ((122.662, 127.290), (123.101, 127.729)),
        ((123.101, 127.729), (123.101, 127.761))]
kill = []
for t in b.GetTracks():
    if t.GetNetname() == "/BUZZ" and t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu:
        a, c = P(t)
        if any((near(a, x) and near(c, y)) or (near(a, y) and near(c, x)) for x, y in BUZZ):
            kill.append(t)
assert len(kill) == len(BUZZ), ("BUZZ pieces", len(kill))
for t in kill:
    b.Delete(t)
c16 = [p for p in b.FindFootprintByReference("U4").Pads() if p.GetNumber() == "16"][0].GetPosition()
c16 = (c16.x / 1e6, c16.y / 1e6)
y11 = 122.850
XTAL = {"/XTAL_32K_N": [(121.520, 121.070), (122.130, 121.070), (122.850, 120.350), (124.500, 120.350), (123.620, 119.470), (123.620, 119.030)],
        "/XTAL_32K_P": [c16, (122.520, c16[1]), (122.520 + (y11 - c16[1]), y11), (124.500, y11), (124.500, 123.920), (124.780, 124.200)]}
for net, pts in XTAL.items():
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(nm(a[0]), nm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(c[0]), nm(c[1])))
        t.SetWidth(nm(0.2)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("BUZZ pieces out %d; crystal lines in: N %.2f mm, P %.2f mm (U4 pad to Y1 pad)" % (len(kill),
      sum(math.dist(a, c) for a, c in zip(XTAL["/XTAL_32K_N"][:4], XTAL["/XTAL_32K_N"][1:4])),
      sum(math.dist(a, c) for a, c in zip(XTAL["/XTAL_32K_P"][:4], XTAL["/XTAL_32K_P"][1:4]))))

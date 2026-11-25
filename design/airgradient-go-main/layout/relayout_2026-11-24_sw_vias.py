"""Re-layout C, 2026-11-24: no via of the charger's switch node over its current (Tanapat: "แก้ via ให้มันไม่รับกระแสเกิน").
usage: <KiCad python> relayout_2026-11-24_sw_vias.py BOARD.kicad_pcb    (the board's .kicad_pro and .kicad_dru beside it)

The limit is PWR-52 (1 A in a 0.3 mm via, pcb-layout-rules), taken in proportion to the drill: 0.5 A at 0.15, 1.17 A at
0.35, 1.33 A at 0.4. Before (power-path solver, 2.83 A coil current): 0.89 A in a 0.15 mm via in pin 16 (1.77 x) and 1.05 A
in the 0.3 mm via at the south of the package's middle (1.05 x). The solver tried ten arrangements (scratch step33/sw);
this one leaves the hottest via at 0.90 x, the others at 0.80 x or less, and SW 2.67 -> 1.77 mOhm:
  - the package's middle (x 150.99 to 151.8 between the pad rows): three 0.5/0.3 -> three 0.55/0.35, spread to the pin
    clearances (y 117.17 to 118.40);
  - pin 16: four 0.3/0.15 at the JLC hole pitch (0.35) instead of three at 0.4, the east one at the pad's tip;
  - pin 15's two GND vias (TI's layout, SLUSEG4C 11.1 items 2 to 4) stay in pin 15 but move between pin 16's vias,
    x 152.25/152.65 -> 152.04/152.40, 0.2 mm hole clearance to their pads: their In2 clearance holes then sit under
    pin 16's west vias, which otherwise took most of the current;
  - In2 SW island: the step east of the strip between U5 and L1 filled (x to 153.05 from y 118.8 to 120.77), so L1's two
    north vias share (1.28 / 0.81 A -> 1.06 / 1.06 A).
Vias added to the group 'charger-power', locked, filled and capped like the other vias in pads.
"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
mm = lambda v: v / 1e6
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
grp = next(g for g in b.Groups() if g.GetName() == "charger-power")


def via(x, y, size, drill, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); v.SetLocked(True)
    b.Add(v); grp.AddItem(v)


def vias(net, test):
    return [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net
            and test(mm(t.GetPosition().x), mm(t.GetPosition().y))]


mid = vias("/SW", lambda x, y: abs(x - 151.395) < 0.01 and 116.9 < y < 118.5)
pin16 = vias("/SW", lambda x, y: abs(y - 117.965) < 0.01 and 151.9 < x < 153.0)
pin15 = vias("GND", lambda x, y: abs(y - 118.365) < 0.01 and 152.0 < x < 152.9)
assert (len(mid), len(pin16), len(pin15)) == (3, 3, 2), (len(mid), len(pin16), len(pin15))
for v in mid + pin16 + pin15:
    b.Delete(v)
for y in (117.17, 117.785, 118.40):
    via(151.395, y, 0.55, 0.35, "/SW")
for x in (151.87, 152.22, 152.57, 152.92):
    via(x, 117.965, 0.3, 0.15, "/SW")
for x in (152.04, 152.40):
    via(x, 118.365, 0.3, 0.15, "GND")

z = next(z for z in b.Zones() if z.GetNetname() == "/SW" and z.GetLayer() == pcbnew.In2_Cu)
o = z.Outline()
o.RemoveAllContours()
o.NewOutline()
for x, y in ((150.325, 116.923), (152.415, 116.923), (152.415, 117.6), (153.05, 117.6), (153.05, 120.773), (153.075, 120.773),
             (153.075, 123.073), (150.925, 123.073), (150.925, 119.773), (150.325, 119.173)):
    o.Append(nm(x), nm(y))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: SW vias 3 + 3 -> 3 x 0.55/0.35 + 4 x 0.3/0.15, pin 15 GND vias moved, In2 SW island filled east")

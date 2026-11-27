"""Escapes the router cannot place (its vias keep off every pad, its tracks are 0.2 mm): after charger_place.py.
- REGN: U5.2 straight up between R10's pads, a 45-degree step into R10.1, 0.15 mm (R10.2 0.105 mm away).
- ILIM: U5.4 out at 45 degrees north-west, 0.15 mm between U5.5 and R10.2, a 0.3/0.15 via at (150.73, 115.42) between R18.2 and R10.2.
- CE and SCL share the pocket under U5 pins 11-14 in two lanes: CE at y 119.85 east, down beside charger-pgnd's notch,
  into R4.2; SCL at y 120.35 to a 0.3/0.15 via at (153.55, 120.35) (In2 +3.3V there); 45-degree corners.
- TS's last stretch to the cell NTC (NTC1, B.Cu): a via at (105.5, 96.8) south of the B.Cu lines along y 95-96 (In3
  has no pour there), F.Cu north at x 105.5 (outside BT1-'s pad area, which has no plane on any inner layer), west at
  y 79.5 under SCLK's via, a via at (102.6, 79.1) west of the clip plate's area, B.Cu into NTC1.1.
- TS: a 0.3/0.15 via in R18.1's pad at (148.99, 115.64), over the B.Cu gap between U16's pads (0.24 mm each side).
usage: KPY hand_escapes.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
g = next(g for g in b.Groups() if g.GetName() == "chg-sig")
def via(net, x, y, d=0.3, h=0.15):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(N(x), N(y))); v.SetWidth(N(d)); v.SetDrill(N(h))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); v.SetNet(b.FindNet(net)); v.SetLocked(True); b.Add(v); g.AddItem(v)
def track(net, pts, w=0.2):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
        t.SetWidth(N(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
track("/REGN", [(151.84, 116.385), (151.84, 115.58), (151.99, 115.43), (152.41, 115.43)], 0.15)
track("Net-(U5-ILIM)", [(150.985, 116.385), (150.985, 115.93), (150.73, 115.675), (150.73, 115.42)], 0.15)
via("Net-(U5-ILIM)", 150.73, 115.42)
via("Net-(U5-TS)", 148.99, 115.64)
track("/CE", [(152.235, 119.145), (152.235, 119.7), (152.385, 119.85), (153.8, 119.85), (153.95, 120.0), (153.95, 120.555), (154.1, 120.705), (154.915, 120.705)])
track("/SCL", [(151.785, 119.185), (151.785, 120.2), (151.935, 120.35), (153.55, 120.35)])
via("/SCL", 153.55, 120.35)
via("Net-(U5-TS)", 105.5, 96.8)
track("Net-(U5-TS)", [(105.5, 96.8), (105.5, 79.9), (105.1, 79.5), (103.0, 79.5), (102.6, 79.1)])
via("Net-(U5-TS)", 102.6, 79.1)
for a, c in (((102.6, 79.1), (103.2, 78.5)), ((103.2, 78.5), (103.2, 77.83))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(0.2)); t.SetLayer(pcbnew.B_Cu); t.SetNet(b.FindNet("Net-(U5-TS)")); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print("hand escapes added")

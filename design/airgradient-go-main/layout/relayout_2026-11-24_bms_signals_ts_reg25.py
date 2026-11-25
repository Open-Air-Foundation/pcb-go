"""BMS signals: U3's TS and REG25 to the gauge's thermistor NTC2 (B.Cu, under F2 by the cell's minus contact), group
'bms-signals'. usage: <KiCad python> relayout_2026-11-24_bms_signals_ts_reg25.py (after _fix) BOARD.kicad_pcb

The routed board ran the long part on In3; this step kept off In3 (my reading, not Tanapat's word: his remark was about
VBUS's pour on In3 being cut; In3 is the signal layer, used by the SPI/I2C step). Both lines 0.15 mm,
0.45 mm apart, on B.Cu over In4 GND2:
  - from NTC2 down the board's left strip (x 105.3 / 105.75: between the contact's pad, 1.1 mm away, and the cell cut-out),
  - east along y 95.0 / 95.45, south of the holder's corner pad and north of U4's antenna keep-out (x < 106.77, y > 96.23),
  - over the gauge's BAT- reference line at x 121.5 / 121.95 on F.Cu (two vias a line, staggered),
  - east along y 100.85 / 101.3 between that line and BAT+_RS, up beside its jog, and into the routed board's B.Cu legs
    from x 133.5 / 134.15 to U3 (between U11's pins), with their vias and F.Cu ends to C27 and C26.
"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
grp = next(g for g in b.Groups() if g.GetName() == "bms-signals")
TS, REG = "Net-(U3-TS)", "Net-(U3-REG25)"
F, B = pcbnew.F_Cu, pcbnew.B_Cu


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def track(pts, net, layer, w=0.15):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        add(t)


def via(x, y, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(0.4)); v.SetDrill(nm(0.2)); v.SetLayerPair(F, B)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True)
    add(v)


# TS: NTC2 pad 2 -> left strip x 105.75 -> y 95.0 -> F.Cu hop at x 121.95 -> y 100.85 -> (133.5, 98.25) -> old legs -> C27.2
track([(104.6, 76.97), (105.5, 76.97), (105.75, 77.22), (105.75, 94.55), (106.2, 95.0), (121.236, 95.0), (121.95, 95.714),
       (121.95, 99.2)], TS, B)
via(121.95, 99.2, TS)
track([(121.95, 99.2), (121.95, 100.6)], TS, F)
via(121.95, 100.6, TS)
track([(121.95, 100.6), (122.2, 100.85), (130.9, 100.85), (133.5, 98.25), (146.65, 98.25), (147.0, 98.6), (149.4, 98.6),
       (149.65, 98.35), (151.15, 98.35), (152.55, 96.95)], TS, B)
via(152.55, 96.95, TS)
track([(152.55, 96.95), (152.55, 100.55), (152.85, 100.85), (153.59, 100.85), (154.36, 100.07)], TS, F)

# REG25: NTC2 pad 1 -> x 105.3 -> y 95.45 -> F.Cu hop at x 121.5 -> y 101.3 -> (134.15, 98.7) -> old legs -> C26.2
track([(104.6, 77.83), (105.05, 77.83), (105.3, 78.08), (105.3, 94.736), (106.014, 95.45), (121.05, 95.45), (121.5, 95.9),
       (121.5, 98.75)], REG, B)
via(121.5, 98.75, REG)
track([(121.5, 98.75), (121.5, 101.05)], REG, F)
via(121.5, 101.05, REG)
track([(121.5, 101.05), (121.75, 101.3), (131.086, 101.3), (133.686, 98.7), (146.6, 98.7), (148.05, 100.15), (151.15, 100.15),
       (152.95, 98.35), (152.95, 97.45)], REG, B)
via(152.95, 97.45, REG)
track([(152.95, 97.45), (152.95, 99.86), (153.15, 100.06), (153.45, 100.06)], REG, F)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
L = {}
for t in grp.GetItems():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() in (TS, REG):
        L[t.GetNetname()] = L.get(t.GetNetname(), 0) + t.GetLength() / 1e6
print("done; TS %.1f mm, REG25 %.1f mm" % (L[TS], L[REG]))

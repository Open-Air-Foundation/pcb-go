"""Re-layout C, 2026-11-24 (R-V3-49): U24, C84, C85 out; U9 with its input cap C35 and output cap C29 moves to U24's place
by the CO block; VDD_BAK from U9 to the GNSS module U18 (Tanapat: "ลบ u24 ออกแล้วใช้ u9 เป็น ldo ตัวเดียว"; keep 2.8 V, move
U9 to the CO block). Run after pcb_import.py with eco/sch_eco_2026-11-24_one_ldo.py's schematic. Group 'one-ldo'.
usage: <KiCad python> relayout_2026-11-24_one_ldo.py BOARD.kicad_pcb

U9 takes U24's exact pose (same footprint and pinout: OUT 1, GND 2, EN 3, IN 4, pad 5 GND), C35 and C29 those of C84 and
C85, turned so Pack+ faces R13 and VDD_BAK faces U9. Local copper on F.Cu: Pack+ from R13 pad 1 to C35 and down x 157.45 to
U9 pins 3/4; U9's pad 5 to GND by a 0.3/0.15 via in the pad (filled and capped, like U5's); C35/C29 ground on one via.
VDD_BAK to the GNSS backup pin (15 uA): 0.2 mm, about 125 mm on B.Cu, In3 left whole. The right side of the cell cut-out is
closed on every layer but In3 (BAT+ zones and strap, R8, and LED4 against the cut-out), so the line goes west: along y 105.0
south of BAT+_RS, over BAT+_RS and the gauge's BAT- line on F.Cu at x 117.9, west along y 95.9 beside TS/REG25 (north of
U4's antenna keep-out), up the left strip at x 104.4 and between NTC1 and NTC2 at x 103.9, east along y 70.05 and y 71.0
under FPC1's pads to C64 at U18. At U18 the routed board's copper (U18 pad 6 to the via at 144.79, 70.29 and on to C64)
is drawn again. The CO block's own supply copper is left for the CO step.
"""
import math
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
on = lambda p, q: math.dist(p, q) < 0.02
F, B = pcbnew.F_Cu, pcbnew.B_Cu
grp = pcbnew.PCB_GROUP(b)
grp.SetName("one-ldo")
b.Add(grp)


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def track(pts, net, layer, w):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        add(t)


def via(x, y, net, size=0.4, drill=0.2):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(F, B)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True)
    add(v)


def place(ref, want):
    """Front side; pads (number -> (x, y)) land where asked, at one of the four quarter turns."""
    f = b.FindFootprintByReference(ref)
    if f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    (n1, p1), (n2, p2) = list(want.items())[:2]
    for rot in (0, 90, 180, 270):
        f.SetOrientationDegrees(rot)
        a = next(p for p in f.Pads() if p.GetNumber() == n1)
        f.Move(V(*p1) - a.GetPosition())
        c = next(p for p in f.Pads() if p.GetNumber() == n2)
        if on(P(c.GetPosition()), p2):
            f.SetLocked(True)
            return
    raise RuntimeError("no turn puts %s where asked" % ref)


for ref in ("U24", "C84", "C85"):
    f = b.FindFootprintByReference(ref)
    assert f is not None, ref + " already gone"
    b.Delete(f)
place("U9", {"1": (158.71, 109.17), "3": (157.84, 108.53)})
place("C35", {"2": (158.47, 104.47), "1": (158.47, 105.44)})
place("C29", {"2": (158.28, 107.63), "1": (158.28, 106.67)})
for ref in ("U9", "C35", "C29"):                       # no room for their labels on silk (as for U24, C84 before): Fab only
    b.FindFootprintByReference(ref).Reference().SetVisible(False)

# U9's local copper
track([(158.38, 103.36), (158.38, 104.38), (158.47, 104.47)], "Pack+", F, 0.3)                       # R13.1 -> C35.2
track([(158.47, 104.47), (157.75, 104.47), (157.45, 104.77), (157.45, 108.53), (157.45, 108.9), (157.72, 109.17)],
      "Pack+", F, 0.25)                                                                                # -> U9 pin 4 (45-degree bends, RT-01)
track([(157.45, 108.53), (157.72, 108.53)], "Pack+", F, 0.25)                                         # T into pin 3
# (the stubs stop inside pins 3/4 short of their centres: past them they would come within 0.1 mm of pad 5, GND)
track([(158.71, 108.53), (158.38, 108.86)], "GND", F, 0.25)                                            # pin 2 -> pad 5
via(158.28, 108.86, "GND", 0.3, 0.15)                                                                   # in pad 5
track([(158.47, 105.44), (158.9, 105.87), (158.9, 106.05)], "GND", F, 0.3)
track([(158.28, 106.67), (158.9, 106.05)], "GND", F, 0.3)
via(158.9, 106.05, "GND", 0.5, 0.3)
track([(158.71, 109.17), (159.35, 109.17), (159.6, 108.92), (159.6, 107.88), (159.35, 107.63), (158.28, 107.63)],
      "VDD_BAK", F, 0.25)                                                                              # U9.1 -> C29.2

# VDD_BAK to the GNSS module, the long way round the cell cut-out
via(159.6, 108.4, "VDD_BAK")
track([(159.6, 108.4), (159.6, 105.3), (159.3, 105.0), (118.6, 105.0), (117.9, 104.3), (117.9, 103.7)], "VDD_BAK", B, 0.2)
via(117.9, 103.7, "VDD_BAK")
track([(117.9, 103.7), (117.9, 96.3)], "VDD_BAK", F, 0.2)
via(117.9, 96.3, "VDD_BAK")
track([(117.9, 96.3), (117.5, 95.9), (104.85, 95.9), (104.4, 95.45), (104.4, 79.3), (103.9, 78.8), (103.9, 70.55),
       (104.4, 70.05), (125.3, 70.05), (126.25, 71.0), (142.6, 71.0)], "VDD_BAK", B, 0.2)
# at U18: pad 6 to the via, via to C64 pad 2 (the routed board's copper)
track([(141.5, 66.8), (141.71, 66.59), (144.16, 66.59), (144.32, 66.75), (144.35, 66.75), (144.69, 67.08), (144.69, 67.56),
       (144.59, 67.66), (144.59, 70.09), (144.79, 70.29)], "VDD_BAK", F, 0.25)
via(144.79, 70.29, "VDD_BAK", 0.5, 0.3)
track([(144.79, 70.29), (144.59, 70.49), (144.59, 70.66), (144.34, 70.91), (142.87, 70.91)], "VDD_BAK", B, 0.25)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
L = sum(t.GetLength() for t in grp.GetItems() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "VDD_BAK") / 1e6
print("done; VDD_BAK copper %.1f mm" % L)

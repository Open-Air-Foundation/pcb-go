"""Re-layout C, 2026-11-24: Q1 (the SPS30's 5 V switch) under CN1 pin 1, C20 (its 47 uF) under Q1 (Tanapat: "ย้าย q1 มาแถวนี้").
usage: <KiCad python> s5_q1.py BOARD.kicad_pcb

Q1 at (141.34, 115.2), rotation 0: pins 6, 5, 4 in the top row, pin 6 straight under CN1 pin 1; gate pin 3 by R16's pad 2.
C20 standing below it, +5V pad up. +5V: CN1.1 -> Q1 (1 mm) and Q1 -> C20; C47's link kept. PMID: the via at (144.63, 114.6)
(on the In2 PMID strip) west to pins 4 and 7; the B.Cu leg stays for R15. Removed: the +5V run up the column and to C20's old
place, Q1's old PMID zone and one of its vias.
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
grp = next(g for g in b.Groups() if g.GetName() == "charger-power")


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def track(pts, w, net, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        add(t)


def via(x, y, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(0.5)); v.SetDrill(nm(0.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(False)
    add(v)


on = lambda p, q: math.dist(p, q) < 0.02
gone = []
for t in list(b.GetTracks()):
    net = t.GetNetname()
    ends = [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())]
    if (net == "+5V" and any(on(e, q) for e in ends for q in ((145.56, 124.78), (143.56, 124.78), (141.0, 124.78), (140.69, 124.47),
                                                                (145.56, 125.6), (145.12, 126.04))) and not on(ends[-1], (142.52, 113.06))) \
            or (net == "PMID" and t.GetClass() == "PCB_VIA" and on(ends[0], (143.67, 122.52))):
        gone.append((net, t.GetClass()))
        b.Delete(t)
for z in list(b.Zones()):
    if z.GetNetname() == "PMID" and z.GetLayer() == pcbnew.F_Cu and 143.0e6 < z.GetBoundingBox().GetCenter().x < 145.0e6 \
            and z.GetBoundingBox().GetCenter().y > 121.0e6:
        gone.append(("PMID", "zone"))
        b.Delete(z)
print("removed:", gone)

q1 = b.FindFootprintByReference("Q1")
q1.SetOrientationDegrees(0)
q1.SetPosition(V(141.34, 115.2))
c20 = b.FindFootprintByReference("C20")
c20.SetOrientationDegrees(90)
c20.SetPosition(V(140.15, 119.63))
assert on(P(next(p for p in c20.Pads() if p.GetNumber() == "2").GetPosition()), (140.15, 118.155))

track([(140.69, 112.65), (140.69, 114.2)], 0.5, "+5V")                    # CN1 pin 1 to Q1 pin 6
track([(140.69, 116.2), (140.69, 118.155)], 0.5, "+5V")                   # Q1 pin 1 to C20 pad 2
track([(144.63, 114.6), (142.0, 114.6)], 0.4, "PMID")                     # the PMID via to pins 4 and 7
track([(142.0, 114.6), (141.99, 115.1)], 0.3, "PMID")
track([(142.0, 114.6), (141.99, 114.2)], 0.3, "PMID")
track([(141.99, 116.2), (141.99, 116.6), (142.515, 117.125), (143.645, 117.125)], 0.2, "Net-(Q1-G)")   # gate to R16.2
track([(141.05, 121.105), (141.6, 121.105), (141.6, 121.45)], 0.5, "GND")  # C20's ground: two vias beside it
via(141.6, 121.45, "GND")
via(141.6, 122.1, "GND")
track([(141.6, 121.45), (141.6, 122.1)], 0.5, "GND")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

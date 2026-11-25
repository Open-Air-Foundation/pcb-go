"""Re-layout C, 2026-11-24: vias that cut the SYS path on In2, and C23 placed and wired (Tanapat: "via พวกนี้ทำให้ path มันขาด
หาทางแก้หน่อย แล้วก็ C23 ย้ายไปที่ที่เหมาะแล้วลาก trace เลย"). usage: <KiCad python> s9_fix.py BOARD.kicad_pcb

- C20's two GND vias stood in the SYS band where it turns north: they move west of the band (x 138.35), joined to C20 pad 1
  on F.Cu.
- PMID's B.Cu leg (to R15) ended in a via inside the SYS band: it ends at (144.63, 120.5), in the free strip between Pack+ and
  SYS, and an F.Cu track goes on to R15 pad 1.
- At U19, C66's GND via stands between the two SYS vias and the band (U19's pins and R29 leave it nowhere else): the band
  grows north over U19 (x 128.7 to 132.6, y 110.8 to 112.75), so the current passes round it and round the ST via.
- C23 (47 uF, not fitted, a second bulk capacitor for the SPS30's 5 V) under C20, the same way up: +5V from C20 pad 2 down
  C20's east side to C23 pad 1, two GND vias below its pad 2.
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
grp = next(g for g in b.Groups() if g.GetName() == "charger-power")


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def via(x, y, net, size=0.5, drill=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(False)
    add(v)


def track(pts, w, net, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        add(t)


gone = []
for t in list(b.GetTracks()):
    ends = [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())]
    net = t.GetNetname()
    if net == "GND" and any(on(e, q) for e in ends for q in ((141.6, 121.45), (141.6, 122.1), (141.6, 121.105))):
        gone.append((net, t.GetClass())); b.Delete(t)
    elif net == "PMID" and any(on(e, q) for e in ends for q in ((144.635, 122.515), (144.64, 122.52), (144.47, 122.34))) \
            and t.GetLayer() != pcbnew.B_Cu:
        gone.append((net, t.GetClass())); b.Delete(t)
    elif net == "PMID" and t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.B_Cu and abs(mm(t.GetStart().x) - 144.63) < 0.02:
        a, c = P(t.GetStart()), P(t.GetEnd())
        (t.SetEnd if a[1] < c[1] else t.SetStart)(V(144.63, 120.5))
print("removed:", gone)

# C20's ground west of the SYS band
track([(140.15, 121.105), (138.35, 121.105), (138.35, 121.8)], 0.5, "GND")
via(138.35, 121.105, "GND")
via(138.35, 121.8, "GND")
# PMID to R15 from a via between Pack+ and SYS
via(144.63, 120.5, "PMID")
track([(144.63, 120.5), (144.46, 120.9), (144.46, 121.73)], 0.3, "PMID")
# the SYS band north over U19
z = next(z for z in b.Zones() if z.GetNetname() == "SYS" and z.GetLayer() == pcbnew.In2_Cu)
o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
for x, y in ((149.75, 121.2), (149.75, 123.0), (138.9, 123.0), (138.9, 114.85), (129.2, 114.85), (129.2, 112.75), (128.7, 112.75),
             (128.7, 110.8), (132.6, 110.8), (132.6, 112.75), (141.0, 112.75), (141.0, 121.2)):
    o.Append(nm(x), nm(y))
# C23 under C20, pad 1 (+5V) up
c23 = b.FindFootprintByReference("C23")
c23.SetOrientationDegrees(-90)
c23.SetPosition(V(140.15, 124.675))
p1 = next(p for p in c23.Pads() if p.GetNumber() == "1")
assert on(P(p1.GetPosition()), (140.15, 123.2)), P(p1.GetPosition())
track([(140.69, 118.155), (141.55, 118.155), (141.55, 123.2), (140.15, 123.2)], 0.5, "+5V")
track([(140.15, 126.15), (140.15, 127.55)], 0.5, "GND")
track([(139.7, 127.55), (140.6, 127.55)], 0.5, "GND")
via(139.7, 127.55, "GND")
via(140.6, 127.55, "GND")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

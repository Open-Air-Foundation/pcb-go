"""Re-layout C, 2026-11-24: vias over PWR-52's 1 A a 0.3 mm via, made more or bigger (Tanapat: "ถ้ามี via ที่รับภาระกระแสเกิน
ให้เพิ่ม via หรือขยายรูหรือลดขนาดแล้วเพิ่ม via"). usage: <KiCad python> s7_vias.py BOARD.kicad_pcb

SW under U5 (1.91 A in one of two): the package's free middle (x 150.99 to 151.8) takes one column of three 0.5/0.3 vias
(0.105 mm copper and 0.205 mm hole from the pins); the GND via that stood there goes (pin 15 keeps the F.Cu ground zone to
C3/C6 and their vias); an F.Cu SW zone joins the column to pin 16; the bootstrap's B.Cu link starts at the top via.
SW at L1 (1.17 A): the two north vias 0.6/0.4 (between U5 and L1 room is kept for SDA, SCL and CE).
Pack+ at Q3 (1.10 A): two more 0.5/0.3 below the two there. Pack+ at U5 (0.82 A in a 0.2 mm via): two 0.5/0.3 west of C22,
where the bottom is clear of U16's pads, the F.Cu zone widened to them.
BAT+_RS by Q3 ball A1 (1.00 A in a 0.2 mm via): 0.5/0.3, moved 0.06 mm clear of C16 and R13, and a second 0.4/0.2 at A1.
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
groups = {g.GetName(): g for g in b.Groups()}


def find(cls, net, pts):
    for t in b.GetTracks():
        if t.GetNetname() != net or t.GetClass() != cls:
            continue
        if cls == "PCB_VIA" and on(P(t.GetPosition()), pts[0]):
            return t
        if cls == "PCB_TRACK" and {tuple(round(v, 2) for v in P(t.GetStart())), tuple(round(v, 2) for v in P(t.GetEnd()))} \
                == {tuple(round(v, 2) for v in q) for q in pts}:
            return t
    raise LookupError((cls, net, pts))


def add(item, group):
    item.SetLocked(True)
    b.Add(item)
    groups[group].AddItem(item)


def via(x, y, net, group, size=0.5, drill=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(False)
    add(v, group)


def track(pts, w, net, group, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        add(t, group)


def outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for q in pts:
        o.Append(nm(q[0]), nm(q[1]))


# --- SW under U5
for cls, net, pts in (("PCB_VIA", "/SW", [(151.375, 117.785)]), ("PCB_TRACK", "/SW", [(151.335, 117.785), (151.465, 117.785)]),
                      ("PCB_TRACK", "/SW", [(151.465, 117.785), (151.645, 117.965)]), ("PCB_VIA", "GND", [(151.395, 118.485)]),
                      ("PCB_TRACK", "GND", [(151.395, 118.485), (151.49, 118.39)]), ("PCB_TRACK", "GND", [(151.49, 118.39), (152.35, 118.39)])):
    b.Delete(find(cls, net, pts))
top = find("PCB_VIA", "/SW", [(151.525, 117.183)])
top.SetPosition(V(151.395, 117.14))
find("PCB_TRACK", "/SW", [(151.595, 117.125), (151.595, 116.71)]).SetStart(V(151.395, 117.14))
for y in (117.715, 118.29):
    via(151.395, y, "/SW", "charger-power")
sw = next(z for z in b.Zones() if z.GetNetname() == "/SW" and z.GetLayer() == pcbnew.F_Cu and abs(z.GetBoundingBox().GetCenter().y / 1e6 - 117.5) < 1.0)
outline(sw, [(151.15, 116.9), (151.7, 116.9), (151.7, 117.8), (152.3, 117.8), (152.3, 118.13), (151.7, 118.13), (151.7, 118.53), (151.15, 118.53)])
# --- SW at L1: the two north vias bigger
for q in ((151.735, 121.223), (152.525, 121.223)):
    v = find("PCB_VIA", "/SW", [q]); v.SetWidth(nm(0.6)); v.SetDrill(nm(0.4))
# --- Pack+ at Q3
for x in (155.45, 154.8):
    via(x, 104.45, "Pack+", "bms-power")
    track([(x, 103.75), (x, 104.45)], 0.5, "Pack+", "bms-power")
# --- Pack+ at U5: two vias west of C22 and the F.Cu zone out to them
for y in (116.3, 116.9):
    via(145.6, y, "Pack+", "charger-power")
pz = next(z for z in b.Zones() if z.GetNetname() == "Pack+" and z.GetLayer() == pcbnew.F_Cu and z.GetBoundingBox().GetCenter().y > 110e6)
outline(pz, [(145.3, 115.95), (149.8, 115.95), (149.8, 117.765), (150.5, 117.765), (150.5, 118.155), (147.69, 118.155), (147.69, 117.0),
             (146.05, 117.0), (146.05, 117.35), (145.3, 117.35)])
# --- BAT+_RS by Q3 ball A1
v = find("PCB_VIA", "/BAT+_RS", [(157.61, 102.102)])
v.SetPosition(V(157.65, 102.15)); v.SetWidth(nm(0.5)); v.SetDrill(nm(0.3))
find("PCB_TRACK", "/BAT+_RS", [(157.61, 102.102), (157.33, 102.102)]).SetStart(V(157.65, 102.15))
via(157.72, 102.72, "/BAT+_RS", "bms-power", 0.4, 0.2)              # a second one at ball A1, 0.145 mm from R13 pad 2
track([(157.16, 102.43), (157.72, 102.72)], 0.3, "/BAT+_RS", "bms-power")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

"""BMS signals, fixes to the copied copper (group 'bms-signals'). usage: <KiCad python> relayout_2026-11-24_bms_signals_fix.py (after _copy) BOARD.kicad_pcb
- U3 BAT (ball C2, in the middle of the WCSP): the copied 0.25/0.15 via between balls C2, C3, D2, D3 had a 0.05 mm ring and
  0.15 mm from its hole to three pads (JLC: 0.075 and 0.2). It becomes a 0.3/0.15 via in ball C2's pad, filled and capped as
  U5's and C30's in-pad vias are (ring 0.075; about 0.3 mm from hole to the next pads).
- Q3 gate B2 on B.Cu ran between the two BAT+_RS vias added by the via-current step (157.65, 102.15 / 157.72, 102.72):
  it now runs down x 158.27 and west along y 103.15, south of both.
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
grp = next(g for g in b.Groups() if g.GetName() == "bms-signals")


def find(net, pts, cls="PCB_TRACK"):
    for t in grp.GetItems():
        if t.GetClass() != cls or t.GetNetname() != net:
            continue
        if cls == "PCB_VIA" and on(P(t.GetPosition()), pts[0]):
            return t
        if cls == "PCB_TRACK" and ((on(P(t.GetStart()), pts[0]) and on(P(t.GetEnd()), pts[1])) or (on(P(t.GetStart()), pts[1]) and on(P(t.GetEnd()), pts[0]))):
            return t
    raise LookupError((net, pts, cls))


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def track(pts, net, layer, w=0.2):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        add(t)


def via(x, y, net, size, drill):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True)
    add(v)


BAT = "Net-(U3-BAT)"
for net, pts, cls in ((BAT, [(156.07, 100.09)], "PCB_VIA"), (BAT, [(156.07, 100.09), (156.31, 99.83)], "PCB_TRACK"),
                      (BAT, [(156.07, 100.09), (155.86, 100.3)], "PCB_TRACK")):
    b.Delete(find(net, pts, cls))
via(156.31, 99.83, BAT, 0.3, 0.15)
track([(156.31, 99.83), (155.86, 100.28), (155.86, 100.3)], BAT, pcbnew.B_Cu, 0.15)

B2 = "Net-(Q3-G-PadB2)"
for pts in (((158.27, 101.56), (158.08, 101.76)), ((158.08, 101.76), (158.08, 102.76)), ((158.08, 102.76), (157.97, 102.87)),
            ((157.97, 102.87), (156.82, 102.87)), ((156.82, 102.87), (156.51, 103.18)), ((156.51, 103.18), (156.51, 103.28))):
    b.Delete(find(B2, list(pts)))
track([(158.27, 101.56), (158.27, 102.9), (158.02, 103.15), (156.64, 103.15), (156.51, 103.28)], B2, pcbnew.B_Cu)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

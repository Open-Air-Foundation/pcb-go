"""/BAT- and the gate line of Q6 leave U4's antenna keepout.

U4's footprint carries a keepout on every copper layer (x 85.96 to 106.77, y 96.23 to 138.67: no tracks, vias, pads
or fills; ESP32-C5 Hardware Design Guidelines 2026-10-12, PDF p26-27, keepout zone for the module's antenna). Two
F.Cu tracks ran through its north-east corner: /BAT- (NT1 to the via at (110.40, 99.90)), 5.1 mm inside, and
Net-(Q6-G-PadB1) (Q6's gates to R68), 9.3 mm inside. KiCad's DRC does not report them.
On F.Cu there is no way round: /U5-TS runs along the keepout's edge east of both, and three ground vias stand at its
corner. In2 (PWR) is free of tracks here, so both go there:
  - Net-(Q6-G-PadB1): F.Cu from Q6 to a new via at (102.732, 92.00); In2 east to x 103.75, 45 degrees down to
    (109.16, 97.41), south to a new via at (109.16, 101.55); F.Cu 0.85 mm to R68 pad 1.
  - /BAT-: a new via in NT1 pad 1 (103.55, 91.50); In2 0.2 mm east, 45 degrees down to (110.75, 98.50), south to
    (110.75, 99.55), 45 degrees to the via that is there at (110.40, 99.90); B.Cu from there as before.
  - Net-(U5-TS) on F.Cu grazed the keepout: its run along y 96.14 by 0.01 mm and its diagonal to the via at
    (107.75, 97.09) by 0.015 mm at the corner. With the two tracks gone it runs along y 96.00 (0.13 mm clear) and
    reaches its via from the north.
Three vias of 0.3/0.15 mm are added. usage: KPY relayout_2026-12-02c_antenna_keepout.py BOARD   (written in place)"""
import math
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
mm = lambda v: v / 1e6
F, PWR = pcbnew.F_Cu, b.GetLayerID("PWR")
assert PWR == pcbnew.In2_Cu
GATE, BATM, TS = "Net-(Q6-G-PadB1)", "/BAT-", "Net-(U5-TS)"
KO = (85.96, 96.23, 106.77, 138.67)

OLD = {BATM: [((103.55, 91.5), (104.25, 91.5)), ((104.25, 91.5), (104.6, 91.85)), ((104.6, 91.85), (104.6, 98.6)),
              ((104.6, 98.6), (105.9, 99.9)), ((105.9, 99.9), (110.4, 99.9))],
       GATE: [((102.732, 90.52), (102.732, 100.8)), ((102.732, 100.8), (104.332, 102.4)), ((104.332, 102.4), (109.16, 102.4))],
       TS: [((105.8, 96.14), (105.5, 95.84)), ((105.8, 96.14), (106.8, 96.14)), ((106.8, 96.14), (107.75, 97.09))]}
TS_LONG = ((105.5, 79.9), (105.5, 95.84))          # this one is only shortened, to y 95.70
A, B_, C = (102.732, 92.00), (109.16, 101.55), (103.55, 91.50)
NEW = [(GATE, F, 0.12, [(102.732, 90.52), A]),
       (GATE, PWR, 0.12, [A, (103.75, 92.00), (109.16, 97.41), B_]),
       (GATE, F, 0.12, [B_, (109.16, 102.40)]),
       (BATM, PWR, 0.20, [C, (103.75, 91.50), (110.75, 98.50), (110.75, 99.55), (110.40, 99.90)]),
       (TS, F, 0.20, [(105.5, 95.70), (105.8, 96.00), (107.25, 96.00), (107.75, 96.50), (107.75, 97.09)])]
VIAS = [(GATE, A), (GATE, B_), (BATM, C)]

same = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.002
tracks = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
for net, segs in OLD.items():
    hit = []
    for t in tracks:
        if t.GetLayer() == F and t.GetNetname() == net:
            a, c = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
            if any((same(a, p) and same(c, q)) or (same(a, q) and same(c, p)) for p, q in segs):
                hit.append(t)
    assert len(hit) == len(segs), (net, len(hit), len(segs))
    for t in hit:
        b.Remove(t)
long = [t for t in tracks if t.GetLayer() == F and t.GetNetname() == TS and {(round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)),
        (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2))} == {TS_LONG[0], TS_LONG[1]}]
assert len(long) == 1, len(long)
if same((mm(long[0].GetStart().x), mm(long[0].GetStart().y)), TS_LONG[1]):
    long[0].SetStart(pcbnew.VECTOR2I(nm(105.5), nm(95.70)))
else:
    long[0].SetEnd(pcbnew.VECTOR2I(nm(105.5), nm(95.70)))
model = next(v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == "Net-(U5-TS)"
             and same((mm(v.GetPosition().x), mm(v.GetPosition().y)), (107.75, 97.09)))      # a 0.3/0.15 via of this board
assert (model.GetWidth(F), model.GetDrill()) == (nm(0.3), nm(0.15))
for net, at in VIAS:
    assert not any(v.Type() == pcbnew.PCB_VIA_T and same((mm(v.GetPosition().x), mm(v.GetPosition().y)), at) for v in b.GetTracks()), at
    v = pcbnew.Cast_to_PCB_VIA(model.Duplicate())
    v.SetPosition(pcbnew.VECTOR2I(nm(at[0]), nm(at[1]))); v.SetNet(b.FindNet(net))
    b.Add(v)
for net, layer, w, pts in NEW:
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(nm(p[0]), nm(p[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(q[0]), nm(q[1])))
        t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)

# what is still inside the keepout (DRC does not say): any track or via whose copper reaches into the rectangle
left = []
for t in b.GetTracks():
    r = t.GetWidth(F) / 2e6 if t.Type() == pcbnew.PCB_VIA_T else t.GetWidth() / 2e6
    ends = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    xs, ys = [mm(e.x) for e in ends], [mm(e.y) for e in ends]
    if min(xs) - r < KO[2] and max(xs) + r > KO[0] and min(ys) - r < KO[3] and max(ys) + r > KO[1]:
        # sample the centre line
        n = 200
        deep = 0.0
        for k in range(n + 1):
            x = xs[0] + (xs[-1] - xs[0]) * k / n
            y = ys[0] + (ys[-1] - ys[0]) * k / n
            deep = max(deep, min(KO[2] - x, y - KO[1], x - KO[0], KO[3] - y) + r)
        if deep > 0:
            left.append((round(deep, 3), t.GetNetname(), b.GetLayerName(t.GetLayer()), t.GetClass()))
print("copper of tracks and vias inside U4's keepout after the change:", sorted(left, reverse=True) if left else "none")

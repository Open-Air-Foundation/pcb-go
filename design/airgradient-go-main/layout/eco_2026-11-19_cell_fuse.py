"""R-V3-42 on the board: the cell fuse F2 at BT1's minus pad, and no pour round BT1's pads or under the holder's clips
(schematic: eco/sch_eco_2026-11-19_cell_fuse.py).
Runs under KiCad's Python after pcb_import, which adds F2 beside the board and gives BT1 pad 2 the net BT1-.

Why (GO v2.1, found 2026-11-16): a clip of the battery holder touched ground copper through scratched solder mask at
the BAT+ pad. The protector senses at R8 and switches at Q3, 81 mm of track away, so nothing limited that current.
v3 had the same copper: ground pour 0.25 mm from the BAT+ pad on F.Cu, B.Cu, In1 and In4.

What the holder's model shows (BT1's STEP in the board's 3D export, board bottom at z 0): each contact is a plate of
2.5 x 5.2 mm on the B.Cu side, 0.9 mm below the board, between the cell cut-out and the pad, with a tab of
0.5 x 1.25 mm through the pad's hole to the F.Cu side, where it is soldered. Plate at BAT+: x 157.2 to 159.7,
y 79.8 to 85.0. Plate at the minus pad: x 104.2 to 106.7, the same y.

1. F2 on F.Cu, upright, 0.2 mm south of BT1 pad 2: pad 1 on the net BT1- with a 1.2 mm track from the pad's centre,
   pad 2 on CELL- with two vias into the battery-return zone on In2. That zone ended on BT1's pad; it now begins south
   of the pad's rule area. BT1- is the pad, 2.2 mm of track and F2's pad, and nothing else.
2. Four rule areas, pour not allowed (tracks and vias are, so the nets that pass stay):
   - round each BT1 pad, 0.6 mm, on all six copper layers: 'bt1-plus-pad', 'bt1-minus-pad';
   - over each clip plate, 0.6 mm, on F.Cu and B.Cu: 'bt1-plus-clip', 'bt1-minus-clip'.
   The inner planes keep 1.4 mm between a pad's area and the cell cut-out on both sides of the board.
3. Ground vias that stood in those areas or against the pads:
   - minus pad: (102.51, 80.48) and (103.25, 80.51), 0.2 mm from the pad, go 1.2 to 1.6 mm north; they were the pad's
     ground vias when the pad was BAT- (before R-V3-15). NTC1's ground via stood where F2's upper pad is now, on the
     other side: a smaller one stands between the four pads of NTC1 and NTC2, under F2's body.
   - BAT+: C82's ground via lay under the edge of the clip plate; it goes 1.4 mm south, outside the area.
4. The minus mark on F.Cu silk, where F2's lower pad stands, goes 2.4 mm south.
What stays under the clip plates on B.Cu: SDA and SCL at BAT+, the two thermistor lines at the minus pad. The strips
beside the cell cut-out are 4.9 mm wide and leave them no other way.
"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
F, B = pcbnew.F_Cu, pcbnew.B_Cu
COPPER = (F, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, B)
TOL = 0.02
GND, BTM, CELL = "GND", "/BT1-", "/CELL-"


def v(x, y): return pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))
def mm(p): return (p.x / 1e6, p.y / 1e6)
def near(p, q, tol=TOL): return math.hypot(p[0] - q[0], p[1] - q[1]) <= tol


def net(name):
    n = b.FindNet(name)
    if not n:
        raise SystemExit(f"no net {name}")
    return n


def pad(ref, num):
    p = b.FindFootprintByReference(ref).FindPadByNumber(num)
    return mm(p.GetPosition()), p.GetNetname()


def one_track(netname, layer, a, z):
    hit = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == netname and t.GetLayer() == layer
           and sorted(near(mm(e), q) for e in (t.GetStart(), t.GetEnd()) for q in (a, z)) == [0, 0, 1, 1]]
    if len(hit) != 1:
        raise SystemExit(f"{netname}: {len(hit)} tracks from {a} to {z}")
    return hit[0]


def one_via(netname, at):
    hit = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == netname and near(mm(t.GetPosition()), at)]
    if len(hit) != 1:
        raise SystemExit(f"{netname}: {len(hit)} vias at {at}")
    return hit[0]


def track(netname, layer, pts, w=0.2):
    for a, z in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(v(*a))
        t.SetEnd(v(*z))
        t.SetWidth(int(round(w * 1e6)))
        t.SetLayer(layer)
        t.SetNet(net(netname))
        t.SetLocked(True)
        b.Add(t)


def via(netname, at, d=0.5, drill=0.3):
    t = pcbnew.PCB_VIA(b)
    t.SetPosition(v(*at))
    t.SetViaType(pcbnew.VIATYPE_THROUGH)
    t.SetWidth(F, int(round(d * 1e6)))
    t.SetDrill(int(round(drill * 1e6)))
    t.SetLayerPair(F, B)
    t.SetNet(net(netname))
    t.SetLocked(True)
    b.Add(t)


def no_pour(name, layers, x0, y0, x1, y1):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    for off in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
        off(False)
    ls = pcbnew.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(v(x, y))
    b.Add(z)


if any(z.GetZoneName() == "bt1-plus-pad" for z in b.Zones()):
    raise SystemExit("already applied (the rule area 'bt1-plus-pad' is there)")
if b.FindFootprintByReference("F2") is None or pad("BT1", "2")[1] != BTM:
    raise SystemExit("run pcb_import with the R-V3-42 schematic first")

# test points pcb_import brought back
tps = [f for f in b.GetFootprints() if f.GetReference().startswith("TP")]
for f in tps:
    b.Delete(f)
print("removed", len(tps), "TP footprints")

MINUS, PLUS = pad("BT1", "2")[0], pad("BT1", "1")[0]
assert near(MINUS, (102.735, 82.315), 0.01) and near(PLUS, (161.205, 82.325), 0.01), (MINUS, PLUS)
HALF = 1.375                                    # BT1's pads are 2.75 mm square
MARGIN = 0.6

# 1. the fuse: pad 1 north, 0.2 mm below BT1's pad
f2 = b.FindFootprintByReference("F2")
f2.SetPosition(v(MINUS[0], MINUS[1] + HALF + 0.2 + 0.595 + 1.45))      # F1206: pads 1.19 mm long, 1.45 mm from the centre
f2.SetOrientationDegrees(270)
F2_1, F2_2 = pad("F2", "1"), pad("F2", "2")
assert near(F2_1[0], (102.735, 84.485)) and F2_1[1] == BTM and near(F2_2[0], (102.735, 87.385)) and F2_2[1] == CELL, (F2_1, F2_2)
track(BTM, F, [MINUS, F2_1[0]], w=1.2)
for dx in (-0.4, 0.4):                          # two vias into the In2 zone, 0.27 mm below the pad
    at = (F2_2[0][0] + dx, 88.5)
    track(CELL, F, [F2_2[0], (at[0], F2_2[0][1] + 0.4), at], w=0.5)
    via(CELL, at)
# F2's outline on silk: the end that would lie on BT1's pad goes
bt_pad = b.FindFootprintByReference("BT1").FindPadByNumber("2").GetBoundingBox()
bt_pad.Inflate(int(0.1e6))
ends = [g for g in f2.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS and g.GetBoundingBox().Intersects(bt_pad)]
for g in ends:
    f2.Delete(g)
print("removed", len(ends), "silk items of F2 at BT1's pad")
ref = f2.Reference()
ref.SetVisible(True)
ref.SetLayer(pcbnew.F_SilkS)
ref.SetTextSize(v(0.5, 0.5))
ref.SetTextThickness(int(0.1e6))
ref.SetTextAngleDegrees(90)
ref.SetPosition(v(104.3, 85.9))

# the battery-return zone on In2 no longer reaches up to the pad
zone = [z for z in b.Zones() if z.GetZoneName() == "bat-return"]
if len(zone) != 1 or zone[0].GetNetname() != CELL:
    raise SystemExit("zone 'bat-return' on CELL- not found")
o = zone[0].Outline().Outline(0)
top = [i for i in range(o.PointCount()) if abs(o.CPoint(i).y / 1e6 - 80.6) < 0.01]
if len(top) != 2:
    raise SystemExit(f"'bat-return' has {len(top)} corners at y 80.6")
for i in top:
    o.SetPoint(i, v(o.CPoint(i).x / 1e6, MINUS[1] + HALF + MARGIN + 0.3))

# 2. rule areas
PLATE_Y = (79.8, 85.0)
for name, at, plate_x in (("plus", PLUS, (157.2, 159.7)), ("minus", MINUS, (104.2, 106.7))):
    no_pour(f"bt1-{name}-pad", COPPER, at[0] - HALF - MARGIN, at[1] - HALF - MARGIN, at[0] + HALF + MARGIN, at[1] + HALF + MARGIN)
    no_pour(f"bt1-{name}-clip", (F, B), plate_x[0] - MARGIN, PLATE_Y[0] - MARGIN, plate_x[1] + MARGIN, PLATE_Y[1] + MARGIN)

# 3. ground vias
for old, new in (((102.5116, 80.48), (102.36, 78.9)), ((103.2526, 80.508), (102.95, 79.4))):
    if any(t.GetClass() != "PCB_VIA" and t.GetNetname() == GND and (near(mm(t.GetStart()), old) or near(mm(t.GetEnd()), old))
           for t in b.GetTracks()):
        raise SystemExit(f"the via at {old} has a track")
    one_via(GND, old).SetPosition(v(*new))
NTC1_2 = pad("NTC1", "2")[0]
assert near(NTC1_2, (102.3116, 84.96))
for a, z in ((NTC1_2, (102.3116, 84.48)), ((102.3116, 84.48), (102.4516, 84.34))):
    b.Delete(one_track(GND, B, a, z))
b.Delete(one_via(GND, (102.4516, 84.34)))       # it would come up in F2's pad 1
NTC_V = (102.915, 85.45)                        # between the pads of NTC1 and NTC2 on B.Cu, between F2's pads on F.Cu
track(GND, B, [NTC1_2, (NTC_V[0] - 0.315, NTC1_2[1]), (NTC_V[0], NTC1_2[1] + 0.315), NTC_V], w=0.15)
via(GND, NTC_V, d=0.4, drill=0.2)
C82_V = (159.85, 84.62)
one_via(GND, C82_V).SetPosition(v(C82_V[0], 86.05))
lead = one_track(GND, F, pad("C82", "2")[0], C82_V)                 # C82 pad 2 to the via's old place: now it turns south
if near(mm(lead.GetStart()), C82_V):
    lead.SetStart(v(C82_V[0] + 0.25, C82_V[1]))
else:
    lead.SetEnd(v(C82_V[0] + 0.25, C82_V[1]))
track(GND, F, [(C82_V[0] + 0.25, C82_V[1]), (C82_V[0], C82_V[1] + 0.25), (C82_V[0], 86.05)], w=0.25)

# 4. the minus mark on F.Cu silk
mark = [f for f in b.GetFootprints() if f.GetReference() == "G***" and f.GetLayer() == F and near(mm(f.GetPosition()), (104.05, 88.21), 0.05)]
if len(mark) != 1:
    raise SystemExit(f"{len(mark)} marks at (104.05, 88.21) on F.Cu")
mark[0].SetPosition(v(mark[0].GetPosition().x / 1e6, 90.6))

b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
print("saved")

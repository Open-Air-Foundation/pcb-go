"""F2 comes 4.0 mm down, away from the battery's minus contact, and U17 0.2 mm down, clear of the holder peg's courtyard.

F2 stood with its top pad 0.67 mm inside the rule area 'bt1-minus-pad' and its east side in 'bt1-minus-clip'.
  - F2 (102.732, 85.94) -> (102.732, 89.94); Q6 (102.732, 90.20) -> (102.732, 94.20): the same 4.0 mm, so the /CELL-
    copper between them keeps its shape. /BT1- from BT1 pad 2 to F2 pad 1 is now 6.17 mm of 1.2 mm track (2.17 mm).
  - NT1 cannot go 4 mm down: U4's antenna keepout starts at y 96.23. It stands beside Q6 at (103.65, 93.80), turned
    180 degrees: pad 2 (GND) north, pad 1 (/BAT-) south beside Q6's /BAT- balls.
  - Ground vias of the net tie: 0.5/0.3 mm at (103.05, 92.69) and (103.70, 92.69), and 0.6/0.4 mm in NT1 pad 2
    (103.65, 93.30); the four old ones stood where Q6 is now. East of F2 no via fits between F2's pad (x 103.60)
    and the B.Cu +3.3V track at x 104.40. The via in the pad takes about half of the 2 A (it is the nearest), which
    is why it is the large one: with 0.5/0.3 mm it carried 1.02 A against the rule of 1 A.
  - /BAT- to the gauge: via in NT1 pad 1 (103.65, 94.30), In2 south and 45 degrees onto the run along y 95.62.
  - Q6's gate line: F.Cu between Q6's lower balls to a via at (102.732, 95.45), In2 45 degrees onto the run along
    y 95.88. Both In2 runs along the keepout's edge stay as drawn by hand on 2026-12-02; only their west ends change.
  - Zones 'cell-f2', 'bat-q6' and 'nt1-gnd' redrawn for the new places.
U17's courtyard corner (108.65, 95.34) lay 0.08 mm inside the 2.0 mm courtyard circle of BT1's peg at (108.47, 93.43).
  - U17 (110.825, 97.515) -> (110.825, 97.715). 0.2 mm is what fits without moving a via of another net: the /BAT-
    via at (110.40, 99.90) is then 0.11 mm from pad 10. Every pad keeps its track; three vias move with the part:
    /EN_SW in pad 9, the ground via under the centre pad, /EXP_RST beside pad 1.
usage: KPY relayout_2026-12-02d_fuse_expander.py BOARD   (written in place, project files beside it)"""
import math
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
mm = lambda v: v / 1e6
LAYER = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu}
KO = (85.96, 96.23, 106.77, 138.67)
same = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.002
xy = lambda v: (mm(v.x), mm(v.y))
GATE, BATM, CELL, BT1M = "Net-(Q6-G-PadB1)", "/BAT-", "/CELL-", "/BT1-"


ITEMS = list(b.GetTracks())
GONE = []      # removed items stay referenced to the end: when Python frees a removed via, BOARD.GetTracks() breaks (KiCad 10.0.1)


def tracks():
    return [t for t in ITEMS if t.Type() == pcbnew.PCB_TRACE_T]


def vias():
    return [v for v in ITEMS if v.Type() == pcbnew.PCB_VIA_T]


def drop(item):
    ITEMS[:] = [t for t in ITEMS if t is not item]
    b.Remove(item)
    GONE.append(item)


def rm(net, layer, a, c):
    hit = [t for t in tracks() if t.GetLayer() == LAYER[layer] and t.GetNetname() == net
           and ((same(xy(t.GetStart()), a) and same(xy(t.GetEnd()), c)) or (same(xy(t.GetStart()), c) and same(xy(t.GetEnd()), a)))]
    assert len(hit) == 1, ("track", net, layer, a, c, len(hit))
    drop(hit[0])


def add(net, layer, w, pts):
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(nm(p[0]), nm(p[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(q[0]), nm(q[1])))
        t.SetWidth(nm(w)); t.SetLayer(LAYER[layer]); t.SetNet(b.FindNet(net))
        b.Add(t)
        ITEMS.append(t)


def via_at(net, at):
    hit = [v for v in vias() if v.GetNetname() == net and same(xy(v.GetPosition()), at)]
    assert len(hit) == 1, ("via", net, at, len(hit))
    return hit[0]


def move_via(net, at, to):
    via_at(net, at).SetPosition(pcbnew.VECTOR2I(nm(to[0]), nm(to[1])))


def new_via(net, at, model):
    assert not any(same(xy(v.GetPosition()), at) for v in vias()), at
    v = pcbnew.Cast_to_PCB_VIA(model.Duplicate())
    v.SetPosition(pcbnew.VECTOR2I(nm(at[0]), nm(at[1]))); v.SetNet(b.FindNet(net))
    b.Add(v)
    ITEMS.append(v)


def place(ref, at, rot=None, ref_at=None):
    f = b.FindFootprintByReference(ref)
    f.SetPosition(pcbnew.VECTOR2I(nm(at[0]), nm(at[1])))
    if rot is not None:
        f.SetOrientationDegrees(rot)
    if ref_at is not None:
        f.Reference().SetPosition(pcbnew.VECTOR2I(nm(ref_at[0]), nm(ref_at[1])))
    return f


def zone(name, pts):
    z = [z for z in b.Zones() if z.GetZoneName() == name and not z.GetIsRuleArea()]
    assert len(z) == 1, (name, len(z))
    o = z[0].Outline(); o.RemoveAllContours(); o.NewOutline()      # the zone's own outline (SetOutline keeps a freed pointer)
    for x, y in pts:
        o.Append(nm(x), nm(y))


small = pcbnew.Cast_to_PCB_VIA(via_at("Net-(U5-TS)", (107.75, 97.09)).Duplicate())      # 0.3/0.15
big = pcbnew.Cast_to_PCB_VIA(via_at("GND", (103.90, 93.20)).Duplicate())                 # 0.5/0.3
large = pcbnew.Cast_to_PCB_VIA(next(v for v in vias() if (v.GetWidth(pcbnew.F_Cu), v.GetDrill()) == (nm(0.6), nm(0.4))).Duplicate())      # 0.6/0.4
assert (small.GetWidth(pcbnew.F_Cu), small.GetDrill(), big.GetWidth(pcbnew.F_Cu), big.GetDrill()) == (nm(0.3), nm(0.15), nm(0.5), nm(0.3))

# ---- the fuse block
for f, at in (("F2", (102.732, 85.94)), ("Q6", (102.732, 90.20)), ("NT1", (103.55, 92.00)), ("U17", (110.825, 97.515))):
    assert same(xy(b.FindFootprintByReference(f).GetPosition()), at), (f, "is not where this script expects it")
for at in ((103.90, 93.20), (103.22, 93.95), (103.90, 93.95), (103.22, 93.20)):
    drop(via_at("GND", at))
drop(via_at(BATM, (103.55, 91.50)))
drop(via_at(GATE, (102.732, 92.00)))
rm(BT1M, "F", (102.732, 82.32), (102.732, 84.49))
for a, c in (((102.412, 90.20), (102.732, 90.52)), ((103.052, 90.20), (102.732, 90.52)), ((102.732, 90.52), (102.732, 92.00))):
    rm(GATE, "F", a, c)
for a, c in (((103.55, 91.50), (103.55, 91.712)), ((102.702, 92.561), (103.55, 91.712)), ((102.702, 94.712), (102.702, 92.561)),
             ((103.609, 95.62), (102.702, 94.712)), ((107.719, 95.62), (103.609, 95.62))):
    rm(BATM, "2", a, c)
for a, c in (((102.282, 92.45), (102.732, 92.00)), ((102.282, 94.66), (102.282, 92.45)), ((103.502, 95.88), (102.282, 94.66)),
             ((107.612, 95.88), (103.502, 95.88))):
    rm(GATE, "2", a, c)

place("F2", (102.732, 89.94), ref_at=(104.30, 89.90))
place("Q6", (102.732, 94.20), ref_at=(104.95, 94.95))
place("NT1", (103.65, 93.80), rot=90, ref_at=(104.95, 92.90))
# the minus mark on F.Silkscreen (a graphic footprint, ring 101.75 to 104.95 x 95.00 to 98.20): Q6's outline now ends
# at y 95.34, so the mark goes 0.6 mm down
mark = [f for f in b.GetFootprints() if f.GetReference() == "G***" and not f.IsFlipped()
        and abs(mm(f.GetBoundingBox(False, False).GetTop()) - 95.00) < 0.05 and abs(mm(f.GetBoundingBox(False, False).GetLeft()) - 101.75) < 0.05]
assert len(mark) == 1, len(mark)
mark[0].SetPosition(pcbnew.VECTOR2I(mark[0].GetPosition().x, mark[0].GetPosition().y + nm(0.6)))
zone("cell-f2", [(101.70, 91.45), (103.30, 91.45), (103.30, 92.20), (102.60, 92.20), (102.60, 95.20), (101.70, 95.20)])
zone("nt1-gnd", [(102.72, 92.36), (103.98, 92.36), (103.98, 93.58), (103.36, 93.58), (103.36, 93.02), (102.72, 93.02)])
zone("bat-q6", [(102.90, 93.30), (103.28, 93.30), (103.28, 93.72), (103.98, 93.72), (103.98, 95.10), (102.90, 95.10)])

add(BT1M, "F", 1.2, [(102.732, 82.32), (102.732, 88.49)])
add(GATE, "F", 0.12, [(102.412, 94.20), (102.732, 94.52)])
add(GATE, "F", 0.12, [(103.052, 94.20), (102.732, 94.52)])
add(GATE, "F", 0.12, [(102.732, 94.52), (102.732, 95.45)])
add(GATE, "2", 0.12, [(102.732, 95.45), (103.162, 95.88), (107.612, 95.88)])
add(BATM, "2", 0.20, [(103.65, 94.30), (103.65, 95.10), (104.17, 95.62), (107.719, 95.62)])
for at in ((103.05, 92.69), (103.70, 92.69)):
    new_via("GND", at, big)
new_via("GND", (103.65, 93.30), large)
new_via(BATM, (103.65, 94.30), small)
new_via(GATE, (102.732, 95.45), small)

# ---- the expander, 0.2 mm down
D = 0.2
s = lambda p: (p[0], round(p[1] + D, 4))
place("U17", s((110.825, 97.515)))
# top row: the stubs from the north get longer
rm("/ePaper RES", "F", (110.075, 95.99), (110.075, 96.078)); add("/ePaper RES", "F", 0.2, [(110.075, 95.99), s((110.075, 96.078))])
rm("/EN_PM1", "F", (110.612, 95.59), (110.612, 96.04)); rm("/EN_PM1", "F", (110.612, 96.04), (110.575, 96.078))
add("/EN_PM1", "F", 0.2, [(110.612, 95.59), (110.612, 96.241), s((110.575, 96.078))])      # the step into the pad centre at exactly 45 degrees
for a, c in (((111.612, 95.59), (111.612, 96.04)), ((111.612, 96.04), (111.575, 96.078)), ((111.749, 96.078), (111.575, 96.078)),
             ((111.962, 96.29), (111.749, 96.078))):
    rm("/EXP_RST", "F", a, c)
add("/EXP_RST", "F", 0.2, [(111.612, 95.59), (111.612, 96.241), s((111.575, 96.078))])
add("/EXP_RST", "F", 0.2, [s((111.575, 96.078)), s((111.749, 96.078)), s((111.962, 96.29))])
move_via("/EXP_RST", (111.962, 96.29), s((111.962, 96.29)))
rm("/EXP_RST", "B", (111.962, 96.29), (113.112, 96.29)); rm("/EXP_RST", "B", (113.112, 96.29), (114.562, 97.74))
add("/EXP_RST", "B", 0.2, [s((111.962, 96.29)), (113.112 + D, 96.29 + D), (114.562, 97.74)])
# the ground inside the part: pads 6 and 16 to the centre pad, and the via under it
for a, c in (((112.263, 96.765), (111.513, 96.765)), ((111.513, 96.765), (110.825, 97.453)), ((110.825, 97.453), (110.825, 97.515)),
             ((109.388, 97.265), (110.575, 97.265)), ((110.575, 97.265), (110.825, 97.515))):
    rm("GND", "F", a, c)
add("GND", "F", 0.2, [s(p) for p in ((112.263, 96.765), (111.513, 96.765), (110.825, 97.453), (110.825, 97.515))])
add("GND", "F", 0.2, [s(p) for p in ((109.388, 97.265), (110.575, 97.265), (110.825, 97.515))])
move_via("GND", (111.263, 97.015), s((111.263, 97.015)))
# west column
rm("/CHG_INT", "F", (109.388, 96.765), (108.75, 96.765))      # the old run stays north of the /INT via: step up to it
add("/CHG_INT", "F", 0.15, [s((109.388, 96.765)), (109.15, 96.965), (108.95, 96.765), (108.75, 96.765)])
rm("/INT", "F", (108.60, 97.43), (108.935, 97.765)); rm("/INT", "F", (108.935, 97.765), (109.388, 97.765))
add("/INT", "F", 0.2, [(108.60, 97.43), (108.60, 97.63), s((108.935, 97.765)), s((109.388, 97.765))])
rm("/ACC_INT", "F", (108.762, 98.59), (109.087, 98.265)); rm("/ACC_INT", "F", (109.087, 98.265), (109.388, 98.265))
add("/ACC_INT", "F", 0.2, [(108.762, 98.59), (108.887, 98.465), s((109.388, 98.265))])
# bottom row: the stubs to the south get shorter; /EN_SW's via stands in pad 9 and moves with it
move_via("/EN_SW", (110.075, 98.953), s((110.075, 98.953)))
rm("/EN_SW", "B", (110.075, 98.953), (110.225, 98.953)); rm("/EN_SW", "B", (110.225, 98.953), (110.712, 99.44))
add("/EN_SW", "B", 0.2, [s((110.075, 98.953)), (110.225 + D, 98.953 + D), (110.712, 99.44)])
rm("/EN_SW", "3", (110.075, 98.953), (110.075, 99.027)); rm("/EN_SW", "3", (109.762, 99.34), (110.075, 99.027))
rm("/EN_SW", "3", (109.762, 101.74), (109.762, 99.34))
add("/EN_SW", "3", 0.2, [s((110.075, 98.953)), s((110.075, 99.027)), s((109.762, 99.34)), (109.762, 101.74)])
# pads 10 to 12 reach 0.2 mm further south, so the two jogs beside them start lower: /S12_EN between pad 11 and the
# /BAT- via (0.13 mm to each), /EXP_INT below pad 12
for a, c in (((110.575, 98.953), (110.575, 99.35)), ((110.575, 99.35), (110.79, 99.565)), ((110.79, 99.565), (110.79, 100.96))):
    rm("/S12_EN", "F", a, c)
add("/S12_EN", "F", 0.15, [s((110.575, 98.953)), (110.575, 99.50), (110.79, 99.715), (110.79, 100.96)])
for a, c in (((111.075, 98.953), (111.075, 99.40)), ((111.075, 99.40), (111.30, 99.625)), ((111.30, 99.625), (111.30, 100.50))):
    rm("/EXP_INT", "F", a, c)
add("/EXP_INT", "F", 0.2, [s((111.075, 98.953)), (111.075, 99.60), (111.30, 99.825), (111.30, 100.50)])
rm("/SCL", "F", (111.662, 99.04), (111.575, 98.953)); rm("/SCL", "F", (111.662, 99.44), (111.662, 99.04))
add("/SCL", "F", 0.2, [s((111.575, 98.953)), s((111.662, 99.04)), (111.662, 99.44)])
# east column
rm("/SDA", "F", (112.662, 98.665), (112.263, 98.265)); rm("/SDA", "F", (112.662, 99.94), (112.662, 98.665))
add("/SDA", "F", 0.2, [s((112.263, 98.265)), s((112.662, 98.665)), (112.662, 99.94)])
rm("VDD_EXP", "F", (112.263, 97.265), (112.263, 97.765)); add("VDD_EXP", "F", 0.2, [s((112.263, 97.265)), s((112.263, 97.765))])
rm("VDD_EXP", "F", (112.263, 97.765), (112.737, 97.765)); rm("VDD_EXP", "F", (112.737, 97.765), (113.162, 98.19))
add("VDD_EXP", "F", 0.3, [s((112.263, 97.765)), (112.737 + D, 97.765 + D), (113.162, 98.19)])
rm("VDD_EXP", "F", (112.987, 97.265), (112.263, 97.265)); rm("VDD_EXP", "F", (113.347, 96.905), (112.987, 97.265))
add("VDD_EXP", "F", 0.3, [(113.347, 96.905), (112.987 - D, 97.265 + D), s((112.263, 97.265))])

pcbnew.SaveBoard(path, b)
# fill on a board loaded afresh: filled in the same session, the zones do not see the pads of the moved footprints
b = pcbnew.LoadBoard(path)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)

left = []
for t in b.GetTracks():
    r = t.GetWidth(pcbnew.F_Cu) / 2e6 if t.Type() == pcbnew.PCB_VIA_T else t.GetWidth() / 2e6
    ends = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    for k in range(101):
        x = mm(ends[0].x) + (mm(ends[-1].x) - mm(ends[0].x)) * k / 100
        y = mm(ends[0].y) + (mm(ends[-1].y) - mm(ends[0].y)) * k / 100
        dx = max(KO[0] - x, 0, x - KO[2]); dy = max(KO[1] - y, 0, y - KO[3])
        if math.hypot(dx, dy) < r - 1e-6:
            left.append((t.GetNetname(), b.GetLayerName(t.GetLayer())))
            break
for f in b.GetFootprints():
    for p in f.Pads():
        if f.GetReference() != "U4" and p.GetNetname() and KO[0] < mm(p.GetPosition().x) < KO[2] and KO[1] < mm(p.GetPosition().y) < KO[3]:
            left.append((f.GetReference(), "pad " + p.GetNumber()))
print("copper of tracks, vias or pads of other parts inside U4's keepout:", sorted(set(left)) if left else "none")
for name in ("cell-f2", "bat-q6", "nt1-gnd"):
    z = next(z for z in b.Zones() if z.GetZoneName() == name)
    f = z.GetFilledPolysList(pcbnew.F_Cu)
    print("zone %-8s %.2f mm2 in %d piece(s)" % (name, f.Area() / 1e12, f.OutlineCount()))

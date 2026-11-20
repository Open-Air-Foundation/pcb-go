"""R-V3-36 and R-V3-37 on the board: the 32 kHz crystal next to U4 pads 16 and 17, and the three signals that
make room for it (schematic: eco/sch_eco_2026-11-18_xtal32k.py and blocks/rtc32k.json).
Runs under KiCad's Python after pcb_import, which adds Y1, C87 and C88 beside the board, gives U4 pads 16/17 to
XTAL_32K_P/N, pad 10 to EXP_INT, pad 26 to ePaper CS and pad 34 to ePaper D/C, and leaves the copper on its old nets.

The crystal stands east of pads 16 and 17, where R61 and R62 were, between U4 and the NAND footprints.
- Y1 upright at (124.5, 121.6): N pad north, P pad south, 3.3 mm (N) and 3.4 mm (P) of F.Cu from the pads, no via.
  C88 north of it and C87 south of it, each with a ground via of its own (G1, G2). C87's ground pad faces the
  BUZZ via and C88's faces the NAND SCLK via.
- R61 and R62 move south: R61 east of U17 on EXP_INT's way out of pin 11, R62 beside the NAND footprint on a new
  branch of CHG_INT. Each has its own via to the +3.3V plane. Both stand east of the silk line of the Memory box.
- CHG_INT's via moves 0.18 mm east, to (122.95, 121.7), so both crystal tracks pass it at 0.5 mm or more. Its
  B.Cu run from the east gets a branch south along x 125.95 to R62.
- BUZZ's via moves from (123.17, 122.85), which is where XTAL_32K_P now runs, to (123.17, 124.0): B.Cu goes
  1.1 mm further south under C87's ground pad before it comes up.
- EXP_INT: from U17 pin 11 as before up the column x 123.81, a via at (123.81, 125.4), B.Cu north-west under the
  pad row (it crosses CHG_INT, which is on In2 there, and BUZZ's F.Cu column), and up through the via that
  ePaper D/C had inside the pad ring, then F.Cu to pad 10, the last 2.4 mm where the old ePaper CS track ran.
- ePaper D/C: its via under the top pad row is 1 mm from pad 34. Everything south of that via goes.
- ePaper CS: from its via under the top pad row, 4.5 mm of In2 east to a new via beside pad 26 (F.Cu is walled
  by SCL and ePaper BUSY, B.Cu by SDA and the UART pair). Everything south of the old via goes. The via itself
  moves 0.1 mm along its B.Cu track: with the two tracks beside it gone, the ground pour would reach a patch
  between it and the SCL via through a 0.06 mm neck.
- Three ground vias that the new parts cover go; G1 and G2 take their place.
- Labels, 0.5 mm high with a 0.1 mm stroke like the rest of the board: Y1 between its pads, R61 and R62 west of
  the Memory line, U2's label 0.17 mm east to clear R61. C87 and C88 have no room and stay on the Fab layer.
- TP footprints that pcb_import re-adds are dropped, as in eco_2026-11-11.py.
"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
F, B, IN2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu
TOL = 0.02
DC, CS, INT, CHG, BUZZ = "/ePaper D{slash}C", "/ePaper CS", "/EXP_INT", "/CHG_INT", "/BUZZ"
XP, XN, GND, P33 = "/XTAL_32K_P", "/XTAL_32K_N", "GND", "+3.3V"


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


def polyline(netname, layer, pts):
    """The existing tracks that draw the polyline pts, one per leg."""
    out = []
    for a, z in zip(pts, pts[1:]):
        hit = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == netname and t.GetLayer() == layer
               and sorted(near(mm(e), q) for e in (t.GetStart(), t.GetEnd()) for q in (a, z)) == [0, 0, 1, 1]]
        if len(hit) != 1:
            raise SystemExit(f"{netname}: {len(hit)} tracks from {a} to {z}")
        out += hit
    return out


def vias_at(netname, at):
    return [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == netname and near(mm(t.GetPosition()), at)]


def one_via(netname, at):
    hit = vias_at(netname, at)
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


def place(ref, at, rot):
    f = b.FindFootprintByReference(ref)
    f.SetPosition(v(*at))
    f.SetOrientationDegrees(rot)


PAD10, PAD16, PAD17, PAD26, PAD34 = (116.22, 122.97), (121.52, 121.92), (121.52, 121.07), (121.52, 113.42), (117.92, 108.97)
Y1_AT = (124.5, 121.6)

if near(mm(b.FindFootprintByReference("Y1").GetPosition()), Y1_AT):
    raise SystemExit("already applied (Y1 stands beside U4 pads 16 and 17)")
for num, at, name in (("10", PAD10, INT), ("16", PAD16, XP), ("17", PAD17, XN), ("26", PAD26, CS), ("34", PAD34, DC)):
    got = pad("U4", num)
    if not near(got[0], at) or got[1] != name:
        raise SystemExit(f"U4.{num} is {got}: run pcb_import with the R-V3-36/37 schematic first")

# 1. test points pcb_import brought back
tps = [f for f in b.GetFootprints() if f.GetReference().startswith("TP")]
for f in tps:
    b.Delete(f)
print("removed", len(tps), "TP footprints")

# 2. copper that goes
R61_1, R62_1 = (123.3016, 121.07), (123.3016, 122.17)
COL = 123.8116                                              # EXP_INT's F.Cu column, kept south of its new via
EXP_CORNER = (COL, 127.6991)                                # where that column meets the run from U17 pin 11
E1, E2 = (COL, 125.4), (118.3673, 121.5)                    # EXP_INT: via south of C87, via inside the pad ring
CS_OLD, DC_VIA = (116.9704, 110.8306), (117.4314, 109.895)  # where CS and D/C come up under the top pad row
CS_VIA = (CS_OLD[0] + 0.0707, CS_OLD[1] + 0.0707)           # 0.1 mm further along the B.Cu track
BZ_OLD, BZ_NEW, BZ_SOUTH = (123.1725, 122.8549), (123.1725, 124.0), (123.1725, 127.6896)
CHG_OLD, CHG_NEW, CHG_TAP, CHG_EAST = (122.77, 121.7), (122.95, 121.7), (125.95, 121.7), (127.07, 121.7)
gone = []
gone += polyline(INT, F, [PAD17, R61_1, (COL, 121.58), EXP_CORNER])
gone += polyline(CHG, F, [CHG_OLD, (122.77, 121.87), (123.07, 122.17), R62_1])
gone += polyline(CHG, B, [CHG_OLD, CHG_EAST])
gone += polyline(P33, F, [(124.3216, 122.17), (124.3216, 121.07), (125.0216, 121.07)])
gone += polyline(BUZZ, F, [BZ_SOUTH, BZ_OLD])
gone += polyline(DC, F, [DC_VIA, (117.4314, 111.0085), (117.3694, 111.0705), (117.3694, 117.2759), (118.3673, 118.2738), E2])
gone += polyline(DC, B, [E2, (120.23, 121.5), (120.65, 121.92)])
gone += polyline(DC, F, [(120.65, 121.92), PAD16])
gone += polyline(CS, F, [CS_OLD, (116.9723, 118.3028), (116.22, 119.0551), PAD10])
gone += [one_via(P33, (125.0216, 121.07)), one_via(BUZZ, BZ_OLD), one_via(CHG, CHG_OLD),
         one_via(DC, E2), one_via(DC, (120.65, 121.92)), one_via(CS, CS_OLD)]
gone += [one_via(GND, at) for at in ((124.6816, 119.32), (124.9916, 124.2), (124.8916, 125.5))]   # under C88, C87, R62
for t in gone:
    b.Delete(t)
print("removed", len(gone), "tracks and vias")

# 3. parts
place("Y1", Y1_AT, -90)             # pad 1 (P) south, pad 2 (N) north
place("C88", (124.1, 119.03), 0)    # pad 1 (N) west of its ground pad: the ground pad faces the NAND SCLK via
place("C87", (124.3, 124.2), 180)   # pad 1 (P) east of its ground pad: the ground pad faces the BUZZ via
place("R61", (125.3, 128.6), -90)   # pad 1 (EXP_INT) north, pad 2 (+3.3V) south
place("R62", (125.1, 126.0), 90)    # pad 1 (CHG_INT) south, pad 2 (+3.3V) north
Y1_P, Y1_N = pad("Y1", "1")[0], pad("Y1", "2")[0]
C87_P, C87_G, C88_N, C88_G = pad("C87", "1")[0], pad("C87", "2")[0], pad("C88", "1")[0], pad("C88", "2")[0]
R61_1, R61_2, R62_1, R62_2 = pad("R61", "1")[0], pad("R61", "2")[0], pad("R62", "1")[0], pad("R62", "2")[0]
assert Y1_P[1] > Y1_N[1] and C87_P[0] > C87_G[0] and C88_N[0] < C88_G[0] and R62_1[1] > R62_2[1] and R61_1[1] < R61_2[1]

# 4. the crystal: F.Cu only, each line clear of the CHG_INT via by 0.5 mm
track(XN, F, [PAD17, (122.1, 121.07), (122.82, Y1_N[1]), Y1_N])
track(XN, F, [Y1_N, (C88_N[0], Y1_N[1] - (Y1_N[0] - C88_N[0])), C88_N])
track(XP, F, [PAD16, (121.95, 121.92), (122.88, Y1_P[1]), Y1_P])
track(XP, F, [Y1_P, (Y1_P[0], C87_P[1] - (C87_P[0] - Y1_P[0])), C87_P])
G1, G2 = (124.73, 118.25), (124.25, 124.95)
via(GND, G1)
track(GND, F, [C88_G, (G1[0], C88_G[1] - (G1[0] - C88_G[0])), G1])
via(GND, G2)
track(GND, F, [C87_G, (C87_G[0], G2[1] - (G2[0] - C87_G[0])), G2])

# 5. CHG_INT: via 0.18 mm east, branch to R62
via(CHG, CHG_NEW)
track(CHG, IN2, [CHG_NEW, CHG_OLD])
track(CHG, B, [CHG_NEW, CHG_TAP, CHG_EAST])
A2 = (CHG_TAP[0], R62_1[1])
track(CHG, B, [CHG_TAP, A2])
via(CHG, A2)
track(CHG, F, [A2, R62_1])
V33B = (125.45, 124.8)
via(P33, V33B)
track(P33, F, [R62_2, (V33B[0], R62_2[1] - (V33B[0] - R62_2[0])), V33B], w=0.25)

# 6. BUZZ: comes up 1.15 mm further south
track(BUZZ, B, [BZ_OLD, BZ_NEW])
via(BUZZ, BZ_NEW)
track(BUZZ, F, [BZ_NEW, BZ_SOUTH])

# 7. EXP_INT: R61 on the way, B.Cu under the pad row, pad 10 from inside the pad ring
track(INT, F, [EXP_CORNER, E1])
track(INT, F, [EXP_CORNER, (EXP_CORNER[0] + (R61_1[1] - EXP_CORNER[1]), R61_1[1]), R61_1])
V33A = (124.55, R61_2[1])
via(P33, V33A)
track(P33, F, [R61_2, V33A], w=0.25)
via(INT, E1)
track(INT, B, [E1, (E1[0] - (E1[1] - E2[1]), E2[1]), E2])
via(INT, E2)
track(INT, F, [E2, (E2[0], 120.9), (E2[0] - 0.6, 120.3), (116.52, 120.3), (PAD10[0], 120.6), PAD10])

# 8. ePaper D/C: 1 mm from its via to pad 34
track(DC, F, [DC_VIA, (PAD34[0], DC_VIA[1] - (PAD34[0] - DC_VIA[0])), PAD34])

# 9. ePaper CS: In2 from its via to a new via beside pad 26
C1 = (120.25, 112.7)
cs_b = polyline(CS, B, [(116.2223, 110.0825), CS_OLD])[0]
if near(mm(cs_b.GetStart()), CS_OLD):
    cs_b.SetStart(v(*CS_VIA))
else:
    cs_b.SetEnd(v(*CS_VIA))
via(CS, CS_VIA)
track(CS, IN2, [CS_VIA, (CS_VIA[0], 111.9), (CS_VIA[0] + 0.8, C1[1]), C1])
via(CS, C1)
track(CS, F, [C1, (C1[0] + (PAD26[1] - C1[1]), PAD26[1]), PAD26])

# 10. labels
def label(ref, at=None, angle=0):
    r = b.FindFootprintByReference(ref).Reference()
    r.SetVisible(at is not None)
    if at is None:
        return
    r.SetLayer(pcbnew.F_SilkS)
    r.SetTextSize(v(0.5, 0.5))
    r.SetTextThickness(int(0.1e6))
    r.SetTextAngleDegrees(angle)
    r.SetPosition(v(*at))


label("Y1", Y1_AT)
label("C87")
label("C88")
label("R61", (123.65, 128.7))
label("R62", (124.15, 126.3), 90)
label("U2", (126.2, 128.77))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
print("saved")

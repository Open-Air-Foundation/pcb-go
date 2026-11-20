"""R-V3-39, R-V3-40 and R-V3-41 on the board: the load switch U25, the eight rail jumpers, and two more copper layers
(schematic: eco/sch_eco_2026-11-18_load_switch.py and blocks/load_switch.json).
Runs under KiCad's Python after pcb_import, which adds U25, R76, R77, C89, C90 and JP1 to JP8 beside the board, gives the
27 supply pads their node nets and renames the copper that hangs on those pads alone. `--refresh U25` has reloaded U25's
footprint, which has a courtyard now (U7, the other SOT-23-6, keeps the copy it had: with a courtyard it would
overlap five neighbours).

Six layers (R-V3-41), JLCPCB stack-up JLC06081H-2116, 0.8 mm:
  F.Cu / In1 GND / In2 PWR as before / In3 "SW" / In4 "GND2" / B.Cu.
- In3 carries VDD_SW as a pour over the whole board. Cut into it: EN_SW, and a track to each part whose jumper could
  not stand beside it. In4 is a second ground plane, the reference of B.Cu, which had the split power layer before.
- The rule areas that keep copper away from the two antennas and from under L2 now cover In3 and In4 too.

Second layout of the same day. The first kept every old part and track where it was, put the jumpers (the Jumper
library part, courtyard 4.6 x 2.6 mm) in three groups up to 50 mm from their parts and joined them with 252 mm of In3
track. This one may move old copper, and uses the jumper of the project library with 0.6 x 1.0 mm pads (courtyard
2.7 x 1.3 mm, the same 0.3 mm gap). Where each jumper stands, and why:
- JP4 (S12): beside C50, 1.2 mm from the via in U16's pad. Its +3.3V pad lies in the F.Cu pour of the regulator's output,
  next to the six vias that fed the S12 before.
- JP6 (CN3): north of C40, where the first layout had U25. 3.9 mm of F.Cu to C40.
- U25: 1.55 mm east and 1 mm south of that place, below C37, turned so that the output pins face west. See the third
  layout below.
- JP1 (SGP41): on B.Cu, on the track that brought +3.3V to the sensor. The via at the east end of that track is the
  +3.3V pad's again; the node goes round R41 to R41 and C46. SDA moves 0.6 mm north and C46's ground via 0.35 mm to make room.
- JP8 (accelerometer): west of R59, 0.4 mm from its pad. Two plane vias of the node go; the ground via of C74 and
  SW2 moves 2 mm east, to C74.
- JP7 (expander) and JP2 (SHT4x): between the two buttons, the nearest free copper: 13 mm and 21 mm of In3 instead of
  36 mm and 50 mm. Beside U17 lie BUZZ, EXP_INT and SCL, 2 mm from the crystal; the SHT4x stands on a tab whose neck
  carries four tracks and no more, so that the board's heat stays out of the sensor.
- JP5 (GNSS): north-west of U18, 9 mm from pin 8 (25 mm before), 0.66 mm from the board edge. Round pin 8 itself lie the display's boost
  converter on F.Cu and three LED tracks on B.Cu.
- JP3 (SPL07): south-west of CN3, beside C12, 13 mm of In3. The one free spot beside U13 has USB CC1 and CC2 under it
  on B.Cu, so no via fits there.
A rail pad has its via in the pad where no via fits beside it (JP8, JP7, JP2, JP5, the VDD_SW pads of JP1 and JP3):
JLCPCB fills and caps the vias of a six-layer board.

Third layout (2026-11-19, Tanapat: nothing may stand east of CN3, where the plug of its cable goes). The second had
R77, C90 and JP3 there, and U25's output pins on the edge of it. Now the rule area 'cn3-plug' keeps footprints out
from CN3's mouth to the board edge, over the width of the header's body (7.3 mm, drawing HCZZ0032-5 rev A), and:
- U25 lies across (pins 1, 2, 3 west, 6, 5, 4 east) between JP6 and C25, its south side 1.3 mm north of the plug.
- R77 north of pin 1; the output bypass C90 west of pins 2 and 3; R76 and C89 in a column east of the gate pin, the
  gate track running down between U25's pads and theirs.
- ON/OFF and the output go to vias under U25's body, the output to a second via south of pin 3. VIN has two vias to
  the +3.3V plane below its pin: on F.Cu the gate track closes that pin in. C89's output pad has its via in the pad.
- JP3 stands upright beside C12, its +3.3V pad north. In2 is VBUS there, so that pad's via stands 1 mm north, under
  CN3's body, where In2 is +3.3V. The other two pads have their vias in the pad.

What changes at the parts:
- S12: the via in U16's pad joins C50 (F.Cu) and U16 pin 2 (B.Cu) as before and is now VDD_S12; the wide B.Cu copper
  from the six +3.3V vias west of the pad and the link to the via at C40 go. R44, the pull-up of EN on the far side
  of the sensor, gets its supply over 21 mm of B.Cu under the sensor and a via between U16's pads 6 and 7.
- GNSS: the +3.3V via east of U18 pin 8 stays with the LED driver; the copper from it to pin 8 and to C65 goes, and a
  via in both pads (C65 lies under pin 8 on B.Cu) takes the node to In3.
- SHT4x: the supply track down the tab began on the buzzer's pad. It now begins at a via just below that pad.
- EN_SW leaves U4 through a via in R33's pad: every way from the track to pad 35 crosses ePaper D/C.
- Six ground vias move by 0.5 to 3.7 mm (at U25, JP3, JP8 and JP7, two at JP5). None goes; SW2 gets one more.
  One of the three SYS vias north of JP6 moves 0.25 mm west, for the VDD_SW pour on In3 (step 5 says why).
- Silk: the box 'O-Ring' ends 1.1 mm higher, above JP4 and JP6. The box 'DC/DC' loses its bottom left corner, where
  U25 stands, and is open there. The box round the pressure sensor and the accelerometer is open on its west side, where
  JP8 stands, and SW2's outline loses its east side there; the box round the SGP41 on B.Cu ends east of JP1. U25's pin 1
  dot, which would lie on R77's pad, is smaller and stands west of pin 1. Labels: see the list in step 13.
- TP footprints that pcb_import re-adds are dropped, as in eco_2026-11-11.py.
The In3 tracks are listed near the end of this file; layout/tools/in3_route.py found them on a 0.1 mm lattice round the vias.
"""
import math
import re
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
F, B, IN1, IN2, IN3, IN4 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu
TOL = 0.02
GND, P33, SW, EN = "GND", "+3.3V", "VDD_SW", "/EN_SW"
GATE, R2 = "Net-(U25-R1{slash}C1)", "Net-(U25-R2)"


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


def polyline(netname, layer, pts):
    return [one_track(netname, layer, a, z) for a, z in zip(pts, pts[1:])]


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


def via(netname, at, d=0.5, drill=0.3, free=False):
    t = pcbnew.PCB_VIA(b)
    t.SetPosition(v(*at))
    t.SetViaType(pcbnew.VIATYPE_THROUGH)
    t.SetWidth(F, int(round(d * 1e6)))
    t.SetDrill(int(round(drill * 1e6)))
    t.SetLayerPair(F, B)
    t.SetNet(net(netname))
    t.SetIsFree(free)           # a via with no track on it takes the net of a zone it stands in, unless it is free
    t.SetLocked(True)
    b.Add(t)


def place(ref, at, rot):
    f = b.FindFootprintByReference(ref)
    f.SetPosition(v(*at))
    f.SetOrientationDegrees(rot)


if b.GetCopperLayerCount() == 6:
    raise SystemExit("already applied (the board has six copper layers)")
if b.FindFootprintByReference("U25") is None or pad("U16", "2")[1] != "VDD_S12":
    raise SystemExit("run pcb_import with the R-V3-39/40 schematic first")

# 1. test points pcb_import brought back
tps = [f for f in b.GetFootprints() if f.GetReference().startswith("TP")]
for f in tps:
    b.Delete(f)
print("removed", len(tps), "TP footprints")

# 2. six copper layers
b.SetCopperLayerCount(6)
for mask, setter in ((b.GetEnabledLayers(), b.SetEnabledLayers), (b.GetVisibleLayers(), b.SetVisibleLayers)):
    mask.AddLayer(IN3)
    mask.AddLayer(IN4)
    setter(mask)
for layer, name in ((IN3, "SW"), (IN4, "GND2")):
    b.SetLayerName(layer, name)
    b.SetLayerType(layer, pcbnew.LT_POWER)

# 3. the antenna and L2 rule areas reach through the new layers; a ground plane on In4, the VDD_SW pour on In3
areas = [z for z in b.Zones() if z.GetZoneName() in ("gnss-antenna", "l2-noplane")] + list(b.FindFootprintByReference("U4").Zones())
if len(areas) != 3:
    raise SystemExit(f"{len(areas)} rule areas found, 3 expected")
for z in areas:
    ls = z.GetLayerSet()
    if not (ls.Contains(IN1) and ls.Contains(IN2)):
        raise SystemExit(f"rule area '{z.GetZoneName()}' is not on the inner layers")
    ls.AddLayer(IN3)
    ls.AddLayer(IN4)
    z.SetLayerSet(ls)
planes = {z.GetZoneName(): z for z in b.Zones() if z.GetZoneName() in ("GND-GND", "3.3V")}
for src, layer, netname, name in (("GND-GND", IN4, GND, "GND-GND2"), ("3.3V", IN3, SW, "VDD_SW")):
    z = pcbnew.Cast_to_ZONE(planes[src].Duplicate())
    z.SetLayer(layer)
    z.SetNet(net(netname))
    z.SetZoneName(name)
    b.Add(z)

# 5. copper that goes, and copper that changes net
S12_VIA = (147.3716, 114.37)                    # in U16's pad: joins C50 on F.Cu and U16 pin 2 on B.Cu
gone = []
gone += polyline("VDD_S12", B, [S12_VIA, (145.3416, 114.37), (145.1916, 114.52)])       # to the six +3.3V vias west of U16
gone += polyline("VDD_S12", B, [(147.8716, 114.37), (148.3516, 114.85), (149.3616, 114.85), (150.1816, 115.67), (150.4216, 115.67)])
gone += [one_via(P33, (150.4216, 115.67))]      # touched C40's pad, which is VDD_CN3 now
GPS_VIA = (143.7939, 68.39)                     # stays: +3.3V of the LED driver U20
gone += polyline(P33, F, [GPS_VIA, (143.7939, 68.49), (143.2814, 69.0025), (141.502, 69.002)])
gone += polyline(P33, B, [(142.525, 68.75), (142.885, 68.39), (143.794, 68.39)])
gone += [one_track(P33, F, (108.3016, 134.55), (108.6216, 134.87))]                     # inside U6's pad
# accelerometer: the plane via at R59 and the one at C56 (the F.Cu tracks that met there stay joined)
gone += [one_track("VDD_ACC", F, (137.3116, 134.26), (136.7316, 134.84)), one_via("VDD_ACC", (136.7316, 134.84)),
         one_via("VDD_ACC", (139.7416, 134.585))]
# SGP41: the B.Cu track from the plane via to U10 pin 5 (pin 5 keeps its track from C46), SDA's bend, C46's ground via
SGP_VIA = (158.3316, 133.35)
gone += polyline("VDD_SGP", B, [(158.3278, 133.3463), (155.7111, 133.3463), (155.2555, 133.3463), (154.9333, 133.6685),
                                (154.7716, 133.8302), (154.7716, 134.5103), (154.6566, 134.6253), (154.6566, 134.835),
                                (154.4316, 135.06)])
gone += polyline("/SDA", B, [(156.624, 132.227), (155.824, 133.027), (154.824, 133.027)])
gone += polyline(GND, B, [(155.1666, 134.91), (155.1666, 134.213), (155.4833, 133.8963)]) + [one_via(GND, (155.4833, 133.8963))]
for t in gone:
    b.Delete(t)
print("removed", len(gone), "tracks and vias")
one_via(P33, S12_VIA).SetNet(net("VDD_S12"))
one_via("VDD_SGP", SGP_VIA).SetNet(net(P33))
SHT_VIA = (108.6216, 136.2)                     # 0.45 mm below U6's pad, 0.15 mm from SDA on B.Cu
tab = one_track(P33, F, (108.6216, 134.87), (108.6216, 137.225))
if near(mm(tab.GetStart()), (108.6216, 134.87)):
    tab.SetStart(v(*SHT_VIA))
else:
    tab.SetEnd(v(*SHT_VIA))
TAB = [(108.6216, 137.225), (108.7016, 137.305), (108.7016, 142.99), (109.3016, 143.59), (109.3016, 144.25)]
TAB2 = [(109.3016, 144.25), (109.7016, 144.26), (109.8966, 144.455), (109.8966, 145.865), (109.6416, 146.12), (109.2391, 146.12)]
for t in [tab] + polyline(P33, F, TAB) + polyline(P33, F, TAB2):
    t.SetNet(net("VDD_SHT"))


def move_via(netname, at, to):
    """A stitching via with no track on it goes to another place."""
    if any(t.GetClass() != "PCB_VIA" and t.GetNetname() == netname and (near(mm(t.GetStart()), at) or near(mm(t.GetEnd()), at))
           for t in b.GetTracks()):
        raise SystemExit(f"the via at {at} has a track")
    one_via(netname, at).SetPosition(v(*to))


move_via(GND, (156.3116, 114.59), (155.6, 113.3))       # lies under U25 pin 5; now under the north edge of the body
move_via(GND, (151.3116, 124.59), (150.8, 124.7))       # lay 0.09 mm from JP3's +3.3V pad
# One of the three SYS vias north of JP6 goes 0.25 mm west. On In3 the clearances of it and of its neighbour left
# 0.23 mm of VDD_SW pour between them, just under the pour's least width (0.25 mm): the fill cut that to a 0.05 mm neck
# (DRC, connection width) once EN_SW's track ended east of it. Now the two clearances are one.
move_via("SYS", (152.7216, 111.26), (152.47, 111.26))
move_via(GND, (135.8, 134.85), (137.5, 135.83))         # lay under JP8. It grounded C74 and SW2 through the pour:
track(GND, F, [(137.5, 135.83), pad("C74", "1")[0]])           # C74 gets a track to it,
via(GND, (135.05, 131.25), free=True)                   # and SW2 pad 2 a via of its own north of the pad
move_via(GND, (128.93, 132.49), (130.2, 131.9))         # lay under JP7
move_via(GND, (137.9116, 60.39), (140.6, 59.5))         # both lay under JP5
move_via(GND, (137.8416, 59.44), (141.5, 59.5))

# 6. parts. On F.Cu a jumper at 0 degrees has pad 1 west and pad 3 east; at 90, pad 3 north; at 180, pad 1 east.
#    JP1 to JP6: pad 1 VDD_SW, pad 3 +3.3V. JP7 and JP8: pad 1 +3.3V, pad 3 VDD_SW.
JUMPERS = {"JP4": ((146.2, 114.37), 90, "VDD_S12"),     # +3.3V pad north, in the pour; pad 2 level with the via in U16's pad
           "JP6": ((151.7, 113.5), 0, "VDD_CN3"),       # +3.3V pad east, in the pour
           "JP3": ((152.0, 125.45), 90, "VDD_SPL"),     # +3.3V pad north; where C12's label stood
           "JP8": ((136.15, 133.9), 90, "VDD_ACC"),     # VDD_SW pad north; 0.15 mm from SW2's pad and from R59's courtyard
           "JP7": ((128.1, 132.45), 0, "VDD_EXP"),      # +3.3V pad west; below the silk line under 'Memory'
           "JP2": ((128.75, 135.5), 0, "VDD_SHT"),      # VDD_SW pad west
           "JP5": ((138.85, 59.9), 180, "VDD_GPS")}     # +3.3V pad west; clear of U18's courtyard and of the labels of C45 and L3
for ref, (at, rot, node) in JUMPERS.items():
    place(ref, at, rot)
jp1 = b.FindFootprintByReference("JP1")                 # on B.Cu: +3.3V pad east, at the old plane via
jp1.SetPosition(v(156.9, 133.35))
jp1.Flip(jp1.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
jp1.SetOrientationDegrees(0)
JUMPERS["JP1"] = ((156.9, 133.35), 0, "VDD_SGP")
for ref, (at, rot, node) in JUMPERS.items():
    if not near(pad(ref, "2")[0], at) or pad(ref, "2")[1] != node:
        raise SystemExit(f"{ref}.2 is {pad(ref, '2')}")
JP = {ref: {n: pad(ref, n)[0] for n in "123"} for ref in JUMPERS}
assert near(JP["JP4"]["3"], (146.2, 113.47)) and near(JP["JP6"]["3"], (152.6, 113.5)) and near(JP["JP8"]["3"], (136.15, 133.0))
assert near(JP["JP7"]["1"], (127.2, 132.45)) and near(JP["JP2"]["1"], (127.85, 135.5)) and near(JP["JP5"]["3"], (137.95, 59.9))
assert near(JP["JP1"]["3"], (157.8, 133.35)) and jp1.GetLayer() == B, JP["JP1"]
assert near(JP["JP3"]["3"], (152.0, 124.55)), JP["JP3"]
place("U25", (155.4, 114.65), 180)              # pins 1, 2, 3 west (R2, VOUT, VOUT); 6, 5, 4 east (gate, ON/OFF, VIN)
place("R76", (158.2, 114.21), 270)              # pad 1 (gate) north, level with pin 6; pad 2 in the +3.3V pour
place("C89", (158.2, 116.15), 270)              # pad 1 (gate) north, below R76
place("R77", (154.38, 112.5), 0)                # pad 1 (R2) west, above pin 1; 0.14 mm east of the silk line of 'DC/DC'
place("C90", (152.64, 115.2), 270)              # pad 1 (VOUT) north, 0.55 mm west of pin 2; below JP6's courtyard
PIN = {n: pad("U25", n)[0] for n in "123456"}
assert near(PIN["1"], (154.05, 113.7)) and near(PIN["3"], (154.05, 115.6)) and near(PIN["4"], (156.75, 115.6)) and near(PIN["6"], (156.75, 113.7))
R76_1, R76_2, C89_1, C89_2, R77_1, R77_2, C90_1, C90_2 = (pad(r, n)[0] for r in ("R76", "C89", "R77", "C90") for n in "12")
assert near(R76_1, (158.2, 113.7)) and near(C89_2, (158.2, 116.63)) and near(R77_1, (153.87, 112.5)) and near(C90_1, (152.64, 114.72))

# where the plug of CN3's cable goes: no footprint from the header's mouth (x 155.3) to the board edge. The opening is
# 5.65 mm wide (y 117.53 to 123.19); the area is as Tanapat drew it, 0.3 mm more to the north and 0.9 mm to the south.
plug = pcbnew.ZONE(b)
plug.SetIsRuleArea(True)
plug.SetDoNotAllowFootprints(True)
for off in (plug.SetDoNotAllowTracks, plug.SetDoNotAllowVias, plug.SetDoNotAllowPads, plug.SetDoNotAllowZoneFills):
    off(False)
plug.SetLayer(F)
plug.SetZoneName("cn3-plug")
plug.Outline().NewOutline()
for x, y in ((155.4, 117.2), (163.5, 117.2), (163.5, 124.05), (155.4, 124.05)):
    plug.Outline().Append(v(x, y))
b.Add(plug)


def dogleg(a, z):
    """a, a 45-degree piece, then straight into z along the longer axis."""
    dx, dy = z[0] - a[0], z[1] - a[1]
    d = min(abs(dx), abs(dy))
    m = (a[0] + math.copysign(d, dx), a[1] + math.copysign(d, dy))
    return [a, z] if d < 1e-6 or near(m, z, 1e-6) else [a, m, z]


# 7. the rail pads: a via beside the pad where one fits, in the pad where none does
SIDE = {("JP4", "1"): (145.3, 115.27), ("JP6", "1"): (150.0, 113.5),
        ("JP3", "3"): (152.0, 123.52)}          # under CN3's body, north of the VBUS zone on In2 (its edge is at y 124.15)
IN_PAD = [("JP8", "1"), ("JP8", "3"), ("JP7", "1"), ("JP7", "3"), ("JP2", "1"), ("JP2", "3"), ("JP5", "1"), ("JP5", "3"), ("JP1", "1"),
          ("JP3", "1")]
for (ref, num), at in SIDE.items():
    track(pad(ref, num)[1], F, [JP[ref][num], at], w=0.25)
    via(pad(ref, num)[1], at)
for ref, num in IN_PAD:
    via(pad(ref, num)[1], JP[ref][num])
track(P33, B, [SGP_VIA, JP["JP1"]["3"]], w=0.25)       # JP1: the old plane via, 0.5 mm east
# JP4 pad 3 and JP6 pad 3 stand in the +3.3V pour of the regulator's output and need no track.

# 8. the node of each jumper
track("VDD_S12", F, [JP["JP4"]["2"], S12_VIA], w=0.4)
C40_2 = pad("C40", "2")[0]
J6 = JP["JP6"]["2"]
track("VDD_CN3", F, [J6, (J6[0] + 0.2, J6[1] + 0.2), (J6[0] + 0.2, 115.05), (J6[0], 115.25), (C40_2[0] + 0.32, 115.25),
                     (C40_2[0], 115.57), C40_2], w=0.25)          # east of the ground via at (151.31, 114.59), then west above C40
R59_2 = pad("R59", "2")[0]
J8 = JP["JP8"]["2"]
track("VDD_ACC", F, [J8, (R59_2[0] - (R59_2[1] - J8[1]), J8[1]), R59_2], w=0.2)
R41_2 = pad("R41", "2")[0]
J1 = JP["JP1"]["2"]
track("VDD_SGP", B, [J1, (J1[0], 133.85), (156.65, 134.1), (156.65, R41_2[1] - 0.3), (156.35, R41_2[1]), R41_2], w=0.2)      # between R41 and USB1's shell pad
track("/SDA", B, [(156.624, 132.227), (156.4, 132.451), (155.75, 132.451), (155.174, 133.027), (154.824, 133.027)])    # north of JP1
track(GND, B, [(155.1666, 134.91), (155.1666, 133.75)], w=0.25)
via(GND, (155.1666, 133.75))
NODE_VIA = {"JP5": (138.85, 60.95)}             # beside pad 2; JP7, JP2 and JP3 have it in the pad
for ref, at in NODE_VIA.items():
    track(pad(ref, "2")[1], F, [JP[ref]["2"], at], w=0.25)
    via(pad(ref, "2")[1], at)
for ref in ("JP7", "JP2", "JP3"):
    via(pad(ref, "2")[1], JP[ref]["2"])

# 9. U25. Every junction outside a pad is a perpendicular T whose three tracks end on it.
LANE = PIN["6"][0] + 0.85                       # the gate track down to C89: 0.2 mm from U25's pads, 0.18 mm from R76's
track(GATE, F, [PIN["6"], (LANE, PIN["6"][1]), R76_1])
track(GATE, F, [(LANE, PIN["6"][1]), (LANE, C89_1[1] - 0.3), (LANE + 0.3, C89_1[1]), C89_1])
EN_U25 = (PIN["5"][0] - 0.95, PIN["5"][1])      # under the body, on the 0.1 mm lattice of the In3 track
track(EN, F, [PIN["5"], EN_U25])
via(EN, EN_U25)
track(R2, F, [R77_1, (R77_1[0], PIN["1"][1] - (PIN["1"][0] - R77_1[0])), PIN["1"]])
VO1, VO2 = (PIN["2"][0] + 1.0, (PIN["2"][1] + PIN["3"][1]) / 2), (PIN["3"][0], PIN["3"][1] + 0.7)
track(SW, F, [PIN["2"], (PIN["2"][0], VO1[1]), PIN["3"], VO2], w=0.4)
track(SW, F, [(PIN["2"][0], VO1[1]), VO1], w=0.4)       # under the body, between the two output pins
track(SW, F, dogleg(PIN["2"], C90_1), w=0.4)
via(SW, VO1)
via(SW, VO2)                                    # 0.21 mm above CN3's ground pad
via(SW, C89_2)                                  # in the pad: 0.9 mm south of it VDD_S12 runs on B.Cu
VIN_Y = (PIN["4"][0], PIN["4"][1] + 0.65)
track(P33, F, [PIN["4"], VIN_Y], w=0.3)
for dx in (-0.35, 0.35):                        # two vias to the +3.3V plane, clear of the silk bar of U25
    track(P33, F, [VIN_Y, (VIN_Y[0] + dx, VIN_Y[1] + 0.35)], w=0.3)
    via(P33, (VIN_Y[0] + dx, VIN_Y[1] + 0.35))
C90_V = (153.1, 116.3)                          # 0.18 mm from PRTRG on B.Cu
track(GND, F, dogleg(C90_2, C90_V), w=0.25)
via(GND, C90_V)
R77_V = mm(one_via(GND, (155.0616, 111.66)).GetPosition())      # a ground stitching via north of R77: R77 lies inside
track(GND, F, dogleg(R77_2, R77_V))                              # the outline of the +3.3V pour, where the ground pour is not

# 10. S12: R44, the pull-up of EN, stands east of the sensor. Its supply runs under the sensor on B.Cu, south of PRTRG's
#     via, and comes up between U16's pads 6 and 7, 0.2 mm from each.
R44_2 = pad("R44", "2")[0]
R44_V = (161.6, 113.1)
track("VDD_S12", F, [R44_2, (R44_2[0], R44_V[1] - (R44_V[0] - R44_2[0])), R44_V])
via("VDD_S12", R44_V, d=0.4, drill=0.2)
track("VDD_S12", B, [S12_VIA, (S12_VIA[0] + 0.91, 115.28), (150.0, 115.28), (150.3, 115.58), (150.3, 117.3), (150.6, 117.6),
                     (160.15, 117.6), (160.45, 117.3), (160.45, 113.4), (160.75, 113.1), R44_V])

# 11. GNSS: one via in U18 pad 8 and in C65 pad 2 beneath it. SHT4x: a via at the head of the track down the tab.
via("VDD_GPS", (142.2, 68.9), d=0.4, drill=0.2)
via("VDD_SHT", SHT_VIA, d=0.4, drill=0.2)

# 12. EN_SW at U4: a via in R33's pad 1
via(EN, pad("R33", "1")[0], d=0.4, drill=0.2)

# 13. silk
def silk(pts, w=0.15):
    for a, z in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(v(*a))
        s.SetEnd(v(*z))
        s.SetWidth(int(round(w * 1e6)))
        s.SetLayer(pcbnew.F_SilkS)
        b.Add(s)


def one_shape(a, z, layer=pcbnew.F_SilkS):
    hit = [d for d in b.GetDrawings() if d.GetClass() == "PCB_SHAPE" and d.GetLayer() == layer
           and sorted(near(mm(e), q) for e in (d.GetStart(), d.GetEnd()) for q in (a, z)) == [0, 0, 1, 1]]
    if len(hit) != 1:
        raise SystemExit(f"{len(hit)} silk shapes from {a} to {z}")
    return hit[0]


def set_end(shape, old, new):
    if near(mm(shape.GetStart()), old):
        shape.SetStart(v(*new))
    else:
        shape.SetEnd(v(*new))


ORING_Y = 112.82                                # between C67 and the jumpers JP4 and JP6
set_end(one_shape((145.0, 104.95), (153.39, 113.93)), (153.39, 113.93), (153.39, ORING_Y))     # the rectangle 'O-Ring'
set_end(one_shape((153.39, 102.91), (153.39, 116.2)), (153.39, 116.2), (153.39, ORING_Y))      # left edge of 'DC/DC'
for a, z in (((153.39, 116.2), (158.49, 116.2)), ((158.49, 116.2), (158.49, 118.34))):         # its bottom ran through U25
    b.Delete(one_shape(a, z))
set_end(one_shape((158.49, 118.34), (163.13, 118.34)), (158.49, 118.34), (159.9, 118.34))
b.Delete(one_shape((136.021559, 132.42), (148.251559, 136.89)))        # the rectangle round the two sensors: its west
silk([(136.021559, 132.42), (148.251559, 132.42), (148.251559, 136.89), (136.021559, 136.89)])    # side ran through JP8
set_end(one_shape((148.051559, 130.58), (158.121559, 136.78), pcbnew.B_SilkS), (158.121559, 136.78), (158.3, 136.78))  # east of JP1


def label(ref, at=None, angle=0):
    f = b.FindFootprintByReference(ref)
    r = f.Reference()
    r.SetVisible(at is not None)
    if at is None:
        return
    r.SetTextSize(v(0.5, 0.5))
    r.SetTextThickness(int(0.1e6))
    r.SetTextAngleDegrees(angle)
    r.SetPosition(v(*at))


# SW2's outline: its east side lay on JP8's pads. The lower 0.48 mm of that side stays.
sw2 = b.FindFootprintByReference("SW2")
east = [g for g in sw2.GraphicalItems() if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS
        and {mm(g.GetStart()), mm(g.GetEnd())} <= {(135.74, 132.98), (135.79, 132.98), (135.79, 135.78)}]
if len(east) != 2:
    raise SystemExit(f"{len(east)} silk lines on the east side of SW2")
for g in east:
    if near(mm(g.GetEnd()), (135.79, 135.78)) or near(mm(g.GetStart()), (135.79, 135.78)):
        set_end(g, (135.79, 132.98), (135.79, 135.3))
    else:
        sw2.Delete(g)

# U25's pin 1 dot (0.51 mm across) would lie on R77's pad: 0.3 mm across, between JP6 and pin 1
dot = [g for g in b.FindFootprintByReference("U25").GraphicalItems()
       if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS and g.GetShape() == pcbnew.SHAPE_T_CIRCLE]
if len(dot) != 1:
    raise SystemExit(f"{len(dot)} silk circles in U25")
dot[0].SetStart(v(153.2, 113.15))
dot[0].SetEnd(v(153.275, 113.15))
dot[0].SetWidth(int(0.15e6))

# 0.5 mm high, 0.1 mm stroke. JP4 and JP2 keep the place the footprint gives them. No room on silk: R76, C89, R77, C90
# (round U25) and R41 on B.Cu, whose label lay where JP1 stands; they stay on the Fab layer.
for ref in ("R76", "C89", "R77", "C90", "R41"):
    label(ref)
for ref, at in {"U25": (155.4, 114.65), "JP6": (151.0, 114.55),
                "JP5": (141.15, 59.75), "JP7": (130.2, 132.45), "JP1": (157.45, 134.22)}.items():
    label(ref, at)
label("JP8", (135.05, 134.55), 90)
label("JP3", (150.9, 125.8), 90)
for ref, at, angle in (("R29", (154.45, 111.25), 0),            # stood upright where R77 is
                       ("C37", (159.6, 111.72), 180),           # lay on U25's gate pin: now east of C37, as C36's is
                       ("C12", (153.3, 125.45), 90)):           # lay where JP3 is: now upright between JP3 and C12
    r = b.FindFootprintByReference(ref).Reference()
    r.SetPosition(v(*at))
    r.SetTextAngleDegrees(angle)
b.FindFootprintByReference("SW1").Reference().SetPosition(v(127.41, 133.72))    # 0.47 mm down, off JP7
b.FindFootprintByReference("R59").Reference().SetPosition(v(137.36, 134.95))    # 0.32 mm east, off JP8

# 14. In3: net, width, points. Found by layout/tools/in3_route.py on the board as it stands here, in this order.
LINKS = [
    ("VDD_CN3", 0.25, [(149.5316, 117.04), (149.5316, 117.84), (149.1316, 118.24), (149.0916, 118.23)]),   # 1.4 mm
    ("VDD_SPL", 0.25, [(152.0, 125.45), (150.5, 125.45), (146.9, 129.05), (146.9, 131.75), (145.2, 133.45), (145.2216, 133.47)]),   # 11.7 mm
    ("VDD_EXP", 0.25, [(128.1, 132.45), (128.1, 132.05), (126.3, 130.25), (123.1, 130.25), (120.6, 127.75), (120.6, 126.75), (120.6116, 126.7)]),   # 10.7 mm
    ("VDD_EXP", 0.25, [(120.6116, 126.7), (118.3116, 126.7), (118.3216, 126.6718)]),   # 2.3 mm
    ("VDD_SHT", 0.25, [(128.75, 135.5), (128.75, 135.4), (127.75, 134.4), (110.95, 134.4), (109.15, 136.2), (108.65, 136.2), (108.6216, 136.2)]),   # 21.4 mm
    ("VDD_GPS", 0.3, [(138.85, 60.95), (142.15, 64.25), (142.15, 68.95), (142.2, 68.9)]),   # 9.4 mm
    ("/EN_SW", 0.2, [(155.8, 114.65), (153.7, 112.55), (150.0, 112.55)]),   # 6.7 mm
    ("/EN_SW", 0.2, [(150.0, 112.55), (149.4, 111.95), (135.1, 111.95), (134.0, 110.85), (123.8, 110.85), (121.8, 108.85), (113.5, 108.85), (112.2, 107.55), (112.2216, 107.5)]),   # 39.9 mm
]
for netname, w, pts in LINKS:
    track(netname, IN3, pts, w)
print("In3:", len(LINKS), "tracks,", round(sum(math.hypot(z[0] - a[0], z[1] - a[1]) for _, _, pts in LINKS for a, z in zip(pts, pts[1:]))), "mm")

b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])

# 15. the stack-up: JLCPCB JLC06081H-2116, as its order form shows it on 2026-11-18. KiCad's Python has no access to it.
CU = '\t\t\t(layer "{0}"\n\t\t\t\t(type "copper")\n\t\t\t\t(thickness {1})\n\t\t\t)\n'
DI = ('\t\t\t(layer "dielectric {0}"\n\t\t\t\t(type "{1}")\n\t\t\t\t(thickness {2})\n\t\t\t\t(material "{3}")\n'
      '\t\t\t\t(epsilon_r {4})\n\t\t\t\t(loss_tangent 0.02)\n\t\t\t)\n')
STACK = (CU.format("F.Cu", 0.035) + DI.format(1, "prepreg", 0.1164, "2116", 4.16) + CU.format("In1.Cu", 0.0152)
         + DI.format(2, "core", 0.13, "FR4", 4.6) + CU.format("In2.Cu", 0.0152) + DI.format(3, "prepreg", 0.2104, "7628", 4.4)
         + CU.format("In3.Cu", 0.0152) + DI.format(4, "core", 0.13, "FR4", 4.6) + CU.format("In4.Cu", 0.0152)
         + DI.format(5, "prepreg", 0.1164, "2116", 4.16) + CU.format("B.Cu", 0.035))
text = open(sys.argv[1]).read()
m = re.search(r'\t\t\t\(layer "F\.Cu"\n.*?\t\t\t\(layer "B\.Cu"\n\t\t\t\t\(type "copper"\)\n\t\t\t\t\(thickness [\d.]+\)\n\t\t\t\)\n', text, re.S)
if not m or text.count('(layer "dielectric') != 3:
    raise SystemExit("stack-up block not found")
open(sys.argv[1], "w").write(text[:m.start()] + STACK + text[m.end():])
print("saved")

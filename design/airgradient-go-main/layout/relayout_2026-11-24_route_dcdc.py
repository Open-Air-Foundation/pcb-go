"""Re-layout C, routing step 4 (step 13 of the earlier board, unchanged but SYS at U19): the power copper of the ORing (U19 LM66200) and the DC/DC (U8 TPS63802), group 'dcdc-power'.
usage: <KiCad python> dcdc_power.py ROUTED.kicad_pcb BOARD.kicad_pcb (BOARD edited in place)

The block moved rigidly on 2026-11-23 (step 2: a quarter turn and a shift), so its copper on the routed board (ccd19ab5)
moves the same way: tracks, vias and zones of the block's nets, and the GND / +3.3V vias at its pads. Copper that went
to R35, R46 or C25 (unfitted, each placed on its own afterwards) is left behind and drawn new.
"""
import math
import sys

import pcbnew

old, path = pcbnew.LoadBoard(sys.argv[1]), sys.argv[2]
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
LAYER = {"F": pcbnew.F_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu, "B": pcbnew.B_Cu}

BLOCK = ["U8", "L2", "C38", "C36", "C37", "R22", "R24", "R29", "U19", "R32", "C66", "C28", "C67"]
UNFITTED = ["R35", "R46", "C25"]
INTERNAL = {"Net-(C28-Pad2)", "Net-(U19-ST)", "Net-(U19-VIN1)", "Net-(U8-EN)", "Net-(U8-FB)", "Net-(U8-L1)", "Net-(U8-L2)", "Net-(U8-PG)"}


def pad_xy(board, ref, num):
    return next(P(p.GetPosition()) for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber() == num)


o6, o1 = pad_xy(old, "U19", "6"), pad_xy(old, "U19", "1")
n6, n1 = pad_xy(b, "U19", "6"), pad_xy(b, "U19", "1")
ang = math.atan2(n1[1] - n6[1], n1[0] - n6[0]) - math.atan2(o1[1] - o6[1], o1[0] - o6[0])
ca, sa = round(math.cos(ang)), round(math.sin(ang))
mv = lambda p: (n6[0] + ca * (p[0] - o6[0]) - sa * (p[1] - o6[1]), n6[1] + sa * (p[0] - o6[0]) + ca * (p[1] - o6[1]))
for r in BLOCK:                                   # the move must hold for every pad of the block
    for p in old.FindFootprintByReference(r).Pads():
        assert math.dist(mv(P(p.GetPosition())), pad_xy(b, r, p.GetNumber())) < 0.002, (r, p.GetNumber())

old_pads = [(p, r) for r in BLOCK for p in old.FindFootprintByReference(r).Pads()]
gone_pads = [p for r in UNFITTED for p in old.FindFootprintByReference(r).Pads()]
xs = [mm(p.GetPosition().x) for p, _ in old_pads]
ys = [mm(p.GetPosition().y) for p, _ in old_pads]
HULL = (min(xs) - 1.5, min(ys) - 1.5, max(xs) + 1.5, max(ys) + 1.5)
inhull = lambda q: HULL[0] <= q[0] <= HULL[2] and HULL[1] <= q[1] <= HULL[3]
on_gone = lambda q: any(p.HitTest(V(*q)) for p in gone_pads)


def near_block_pad(q, net, reach=1.6):
    return any(p.GetNetname() == net and math.dist(q, P(p.GetPosition())) < reach for p, _ in old_pads)


def take(t) -> bool:
    g = t.GetParentGroup()
    if not g or g.GetName() != "carry:v3-reroute":
        return False
    net = t.GetNetname()
    pts = [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())]
    if not all(inhull(q) for q in pts) or any(on_gone(q) for q in pts):
        return False
    if net in INTERNAL:
        return True
    if net in ("GND", "+3.3V"):
        return any(near_block_pad(q, net) for q in pts)
    return False


grp = pcbnew.PCB_GROUP(b)
grp.SetName("dcdc-power")
b.Add(grp)
n = {"track": 0, "via": 0, "zone": 0}


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


for t in old.GetTracks():
    if not take(t):
        continue
    if t.GetClass() == "PCB_VIA":
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(V(*mv(P(t.GetPosition())))); v.SetWidth(t.GetWidth(pcbnew.F_Cu)); v.SetDrill(t.GetDrill())
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(t.GetIsFree()); item = v; n["via"] += 1
    else:
        item = pcbnew.PCB_TRACK(b)
        item.SetStart(V(*mv(P(t.GetStart())))); item.SetEnd(V(*mv(P(t.GetEnd())))); item.SetWidth(t.GetWidth())
        item.SetLayer(t.GetLayer()); n["track"] += 1
    item.SetNet(b.FindNet(t.GetNetname()))
    add(item)

for z in old.Zones():
    if z.GetIsRuleArea() or z.GetLayer() != pcbnew.F_Cu:
        continue
    src = z.Outline().Outline(0)
    pts = [P(src.CPoint(i)) for i in range(src.PointCount())]
    if not (z.GetNetname() in INTERNAL or z.GetNetname() == "+3.3V") or not all(inhull(q) for q in pts):
        continue
    nz = pcbnew.ZONE(b)
    nz.SetLayer(pcbnew.F_Cu); nz.SetNet(b.FindNet(z.GetNetname())); nz.SetZoneName(z.GetZoneName())
    nz.SetAssignedPriority(z.GetAssignedPriority()); nz.SetLocalClearance(z.GetLocalClearance()); nz.SetMinThickness(z.GetMinThickness())
    nz.SetPadConnection(z.GetPadConnection()); nz.SetIslandRemovalMode(z.GetIslandRemovalMode())
    o = nz.Outline()
    o.NewOutline()
    for q in pts:
        o.Append(*map(nm, mv(q)))
    add(nz)
    n["zone"] += 1

print("turn", round(math.degrees(ang)), "hull", [round(v, 2) for v in HULL], "moved:", n)

# --- what the move cannot give ---------------------------------------------------------------------------------------
same = lambda a, c: abs(a[0] - c[0]) < 0.01 and abs(a[1] - c[1]) < 0.01


def remove(item):
    g = item.GetParentGroup()
    if g:
        g.RemoveItem(item)
    b.Remove(item)


def drop_track(net, a, c):
    s = lambda t: (P(t.GetStart()), P(t.GetEnd()))
    remove(next(t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net
                and ((same(s(t)[0], a) and same(s(t)[1], c)) or (same(s(t)[0], c) and same(s(t)[1], a)))))


def drop_via(net, q):
    remove(next(v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and same(P(v.GetPosition()), q)))


def via(x, y, net, free=True):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(0.5)); v.SetDrill(nm(0.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(free)
    add(v)


def track(pts, w, layer, net):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(LAYER[layer]); t.SetNet(b.FindNet(net))
        add(t)


def zone(net, layer, prio, pts, name, clearance=0.0, minw=0.25):
    z = pcbnew.ZONE(b)
    z.SetLayer(LAYER[layer]); z.SetNet(b.FindNet(net)); z.SetZoneName(name); z.SetAssignedPriority(prio)
    z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(minw)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for q in pts:
        o.Append(nm(q[0]), nm(q[1]))
    add(z)


def outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for q in pts:
        o.Append(nm(q[0]), nm(q[1]))


# U19: the GND link across the top of the north row walls VIN1 (pin 3) in; GND by its own ways instead
for a, c in (((128.931, 110.798), (128.931, 111.228)), ((129.066, 110.663), (128.931, 110.798)), ((130.179, 110.663), (129.066, 110.663)),
             ((130.274, 110.758), (130.179, 110.663)), ((130.431, 110.917), (130.274, 110.759)), ((130.431, 111.228), (130.431, 110.917)),
             ((127.504, 111.018), (127.504, 111.928))):
    drop_track("GND", a, c)
for q in ((127.504, 111.928), (127.914, 112.638)):
    drop_via("GND", q)
drop_track("Net-(U19-ST)", (133.898, 109.673), (134.374, 109.198))          # went to R46's place on the routed board
for a, c in (((127.234, 116.726), (127.405, 116.898)), ((127.405, 116.898), (128.074, 116.898))):   # the GND zone below joins these
    drop_track("GND", a, c)
track([(128.932, 111.228), (128.932, 112.508)], 0.25, "F", "GND")              # pins 4 and 5
track([(128.932, 111.868), (128.15, 111.868)], 0.25, "F", "GND")
via(128.15, 111.868, "GND", free=False)
track([(129.831, 110.148), (130.85, 110.148)], 0.25, "F", "GND")              # C67.1 to its via
track([(130.432, 111.228), (130.432, 110.148)], 0.25, "F", "GND")             # pin 1, a T into it
via(130.85, 110.148, "GND", free=False)
# VIN1: C67.2, R35.2 (unfitted) and pin 3
track([(129.831, 109.188), (128.244, 109.188)], 0.25, "F", "Net-(U19-VIN1)")
track([(129.15, 109.188), (129.15, 110.6), (129.432, 110.882), (129.432, 111.228)], 0.25, "F", "Net-(U19-VIN1)")
# ST: pin 8's via to R46.2 (unfitted) under U19 on In3
track([(130.994, 112.448), (128.0, 112.448), (127.6, 112.848), (127.6, 113.6)], 0.2, "3", "Net-(U19-ST)")
via(127.6, 113.6, "Net-(U19-ST)", free=False)
track([(127.6, 113.6), (128.332, 113.598)], 0.2, "F", "Net-(U19-ST)")
# SYS at U19: pin 6 and C66.2 in an F.Cu zone with two vias into the In2 SYS band from the charger (step 3); the second via
# stands in C66.2, clear of the ORing's output track (the shape step 13 gave it on the earlier board)
zone("SYS", "F", 16, [(129.2, 112.75), (129.65, 112.75), (129.65, 113.8), (129.95, 113.8), (129.95, 114.85), (129.2, 114.85)], "SYS", 0.15)
via(129.45, 113.5, "SYS")
via(129.592, 114.478, "SYS")
# +3.3V: the output caps' zone (the routed board's, moved, kept 0.8 mm off Y1) and on In2 a zone that joins R22.2's via
# (FB divider top) to the output vias until the +3.3V plane is drawn
zone("+3.3V", "F", 7, [(126.5, 119.21), (132.04, 119.21), (132.04, 123.51), (126.5, 123.51)], "3.3V-out")
zone("+3.3V", "2", 2, [(126.5, 115.6), (131.4, 115.6), (131.4, 121.3), (126.5, 121.3)], "3.3V-out")
# local F.Cu GND: C37.1/C36.1 with their vias, C38.1, U8 pins 2, 3, 8 between the rows, C28.1 and R24.2
zone("GND", "F", 2, [(126.3, 116.65), (130.45, 116.65), (130.45, 118.75), (126.3, 118.75)], "dcdc-pgnd", 0.0, 0.15)
zone("GND", "F", 2, [(136.55, 117.5), (138.0, 117.5), (138.0, 120.65), (136.55, 120.65)], "dcdc-pgnd", 0.0, 0.15)
zone("GND", "F", 2, [(131.6, 118.3), (134.15, 118.3), (134.15, 119.2), (131.6, 119.2)], "dcdc-pgnd", 0.0, 0.15)
zone("GND", "F", 2, [(131.95, 114.05), (133.5, 114.05), (133.5, 115.75), (132.0, 115.75), (131.75, 116.1), (131.0, 116.1), (131.0, 114.95),
                     (131.95, 114.95)], "dcdc-pgnd", 0.0, 0.15)

pcbnew.SaveBoard(path, b)
print("done")

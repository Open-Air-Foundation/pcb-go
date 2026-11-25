"""Re-layout C, routing step 3: the charger's power copper, group 'charger-power'.
usage: <KiCad python> s3_charger.py OLD.kicad_pcb BOARD.kicad_pcb MOVES.json   (OLD: the board before re-layout C, cc50d8ae)

The charger block (U5 and 21 parts) moved rigidly in re-layout C (a quarter turn clockwise), so its own copper on OLD
moves the same way: the switch node (U5 pin 16, the In2 island, L1, BTST), REGN, PMID at U5 and Q1 with its In2 strip and
B.Cu leg, VBUS and SYS at U5 with their vias, Pack+ at U5 pin 8 / C22, the capacitors' GND vias and the local F.Cu GND
zones. Every pad of the block is checked against the move. New, because the block's neighbours changed:
  - VBUS on In2 from F1's vias (kept, F1 did not move) to U5's, east of the PMID copper;
  - Pack+ on In2 from the BMS's vias at Q3 (kept in step 2) to the charger's three vias at C22;
  - SYS on In2 from the charger's three vias west and north round the DC/DC's '3.3V-out' to U19 (its end is step 4's);
  - +5V on F.Cu from Q1 to C20 and up the free column x ~140.9 between the DC/DC and the charger to CN1 pin 1 and C47.
"""
import json
import math
import sys

import pcbnew

old, path, moves = pcbnew.LoadBoard(sys.argv[1]), sys.argv[2], json.load(open(sys.argv[3]))
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
LAYER = {"F": pcbnew.F_Cu, "2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}

m = next(x for x in moves if x["name"] == "charger")
C0, Q, TO = m["centre"], m["q"], m["to"]


def mv(p):
    x, y = p[0] - C0[0], p[1] - C0[1]
    for _ in range(Q % 4):
        x, y = -y, x
    return (TO[0] + x, TO[1] + y)


for r in m["refs"]:
    for p in old.FindFootprintByReference(r).Pads():
        assert min(math.dist(mv(P(p.GetPosition())), P(q.GetPosition()))
                   for q in b.FindFootprintByReference(r).Pads() if q.GetNumber() == p.GetNumber()) < 0.002, (r, p.GetNumber())

HULL = (116.0, 92.0, 134.0, 108.0)
inhull = lambda q: HULL[0] <= q[0] <= HULL[2] and HULL[1] <= q[1] <= HULL[3]
U5_END = (119.0, 92.0, 123.0, 98.0)
inbox = lambda q, bx: bx[0] <= q[0] <= bx[2] and bx[1] <= q[1] <= bx[3]


def pts_of(t):
    return [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())]


def take(t) -> bool:
    g = t.GetParentGroup()
    g = g.GetName() if g else ""
    net, pts = t.GetNetname(), pts_of(t)
    if not all(inhull(q) for q in pts):
        return False
    if g == "charger-power":
        if net in ("/SW", "/BTST", "PMID", "GND"):
            return True
        if net == "VBUS":
            return all(inbox(q, U5_END) for q in pts)
        if net == "SYS":
            return all(q[1] < 104.0 for q in pts)                  # at U5, not the vias by U19
    if g == "bms-power" and net == "Pack+":                      # U5 pin 8 to C22 only: its vias and strap went north-west
        return t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.F_Cu and all(mv(q)[1] >= 117.0 for q in pts)
    return False


F1_END = (153.0, 123.0, 160.0, 130.0)
def keep_as_is(t) -> bool:                                         # VBUS at F1: F1 did not move
    g = t.GetParentGroup()
    return bool(g) and g.GetName() == "charger-power" and t.GetNetname() == "VBUS" and all(inbox(q, F1_END) for q in pts_of(t))


grp = pcbnew.PCB_GROUP(b)
grp.SetName("charger-power")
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

for t in old.GetTracks():
    if not keep_as_is(t):
        continue
    if t.GetClass() == "PCB_VIA":
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(t.GetPosition()); v.SetWidth(t.GetWidth(pcbnew.F_Cu)); v.SetDrill(t.GetDrill())
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); item = v; n["via"] += 1
    else:
        item = pcbnew.PCB_TRACK(b)
        item.SetStart(t.GetStart()); item.SetEnd(t.GetEnd()); item.SetWidth(t.GetWidth()); item.SetLayer(t.GetLayer()); n["track"] += 1
    item.SetNet(b.FindNet("VBUS"))
    add(item)

for z in old.Zones():
    if z.GetIsRuleArea():
        continue
    src = z.Outline().Outline(0)
    pts = [P(src.CPoint(i)) for i in range(src.PointCount())]
    net, lay = z.GetNetname(), z.GetLayer()
    if net == "VBUS" and lay == pcbnew.F_Cu and all(inbox(q, F1_END) for q in pts):
        nz = pcbnew.ZONE(b)
        nz.SetLayer(lay); nz.SetNet(b.FindNet(net)); nz.SetZoneName(z.GetZoneName()); nz.SetAssignedPriority(z.GetAssignedPriority())
        nz.SetLocalClearance(z.GetLocalClearance()); nz.SetMinThickness(z.GetMinThickness()); nz.SetPadConnection(z.GetPadConnection())
        nz.SetIslandRemovalMode(z.GetIslandRemovalMode())
        o = nz.Outline(); o.NewOutline()
        for q in pts:
            o.Append(nm(q[0]), nm(q[1]))
        add(nz); n["zone"] += 1
        continue
    if not all(inhull(q) for q in pts):
        continue
    if net == "VBUS" and lay != pcbnew.F_Cu:
        continue
    if net == "SYS" and (lay != pcbnew.F_Cu or max(q[1] for q in pts) > 104.0):
        continue
    if net not in ("/SW", "PMID", "VBUS", "SYS", "GND", "Pack+"):
        continue
    nz = pcbnew.ZONE(b)
    nz.SetLayer(lay); nz.SetNet(b.FindNet(net)); nz.SetZoneName(z.GetZoneName())
    nz.SetAssignedPriority(z.GetAssignedPriority()); nz.SetLocalClearance(z.GetLocalClearance()); nz.SetMinThickness(z.GetMinThickness())
    nz.SetPadConnection(z.GetPadConnection()); nz.SetIslandRemovalMode(z.GetIslandRemovalMode())
    o = nz.Outline()
    o.NewOutline()
    for q in pts:
        o.Append(*map(nm, mv(q)))
    add(nz)
    n["zone"] += 1
print("moved with the block:", n)


def via(x, y, net, size=0.5, drill=0.3, free=True):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(free)
    add(v)


def track(pts, w, layer, net):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(LAYER[layer]); t.SetNet(b.FindNet(net))
        add(t)


def zone(net, layer, prio, pts, name="", clearance=0.0, minw=0.25):
    z = pcbnew.ZONE(b)
    z.SetLayer(LAYER[layer]); z.SetNet(b.FindNet(net)); z.SetZoneName(name); z.SetAssignedPriority(prio)
    z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(minw)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for q in pts:
        o.Append(nm(q[0]), nm(q[1]))
    add(z)


vb = [P(t.GetPosition()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "VBUS" and t.GetParentGroup()
      and t.GetParentGroup().GetName() == "charger-power"]
print("U5's VBUS vias:", [(round(x, 2), round(y, 2)) for x, y in vb])
x0 = min(x for x, _ in vb) - 0.5
# VBUS: In2 from F1's vias north, then west into U5's vias, above the PMID piece at y 117.08 (x 152.46 to 155.34)
zone("VBUS", "2", 4, [(x0, 115.0), (158.7, 115.0), (158.7, 128.88), (155.95, 128.88), (155.6, 128.5), (155.6, 116.95),
                      (x0, 116.95)], "VBUS")
def zone_of(net, layer):
    return next(z for z in b.Zones() if z.GetNetname() == net and z.GetLayer() == layer and z.GetParentGroup()
                and z.GetParentGroup().GetName() == "charger-power")


def outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for q in pts:
        o.Append(nm(q[0]), nm(q[1]))


# PMID: the In2 strip north of U5 narrowed to 0.7 mm (80 mA), so Pack+ can pass south of it; its B.Cu leg's top via
# moves up into it. U16 (S12) has its pads on the bottom at x 146.6 to 149.1, so nothing of these goes there.
outline(zone_of("PMID", pcbnew.In2_Cu), [(155.34, 118.76), (155.34, 117.08), (153.96, 117.08), (153.96, 114.26), (144.07, 114.26),
                                          (144.07, 114.96), (152.46, 114.96), (152.47, 118.76)])
for t in b.GetTracks():
    if t.GetNetname() != "PMID" or not t.GetParentGroup() or t.GetParentGroup().GetName() != "charger-power":
        continue
    if t.GetClass() == "PCB_VIA" and math.dist(P(t.GetPosition()), (144.63, 115.47)) < 0.02:
        t.SetPosition(V(144.63, 114.6))
    elif t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.B_Cu:
        t.SetStart(V(144.63, 114.6))
# Pack+: U5 pin 8 / C22.2 in an F.Cu zone with three vias in the one column clear of U5's pins and of U16's pad 1
# x 149.48: hole 0.2 mm and copper 0.1 mm from U5's west pins (x >= 149.845) and from U16's pad 1 on the bottom (x <= 149.12)
outline(zone_of("Pack+", pcbnew.F_Cu), [(148.0, 115.95), (149.8, 115.95), (149.8, 117.765), (150.5, 117.765), (150.5, 118.155),
                                         (147.69, 118.155), (147.69, 117.1), (148.0, 117.1)])   # a tongue onto pin 8, 0.1 mm off pins 7 and 9
for x, y in ((149.48, 116.35), (149.48, 116.95), (149.48, 117.55)):
    via(x, y, "Pack+", 0.4, 0.2)
# ... and on In2 from the BMS's vias at Q3: south-west, west north of the PMID strip, down past its west end, east to the vias
zone("Pack+", "2", 8, [(154.4, 103.35), (162.25, 103.35), (162.25, 105.0), (158.0, 105.0), (151.6, 111.4), (151.6, 113.95),
                       (143.8, 113.95), (143.8, 115.2), (150.0, 115.2), (150.0, 117.95), (141.3, 117.95), (141.3, 111.45),
                       (148.0, 111.45), (154.4, 105.05)], "Pack+")
# REGN: out of U5 pin 2 straight north between pins 1 and 3, to C8.2 round R77's pad 1, and to R10 across the bottom
# between U16's pads 1 and 2 (0.3 mm each side)
track([(151.785, 116.385), (151.785, 115.45), (152.6, 115.45), (152.6, 114.8), (152.9, 114.5), (153.285, 114.495)], 0.2, "F", "/REGN")
via(151.785, 115.45, "/REGN", 0.4, 0.2)
track([(151.785, 115.45), (151.59, 115.645), (145.9, 115.645)], 0.2, "B", "/REGN")
via(145.9, 115.645, "/REGN", 0.4, 0.2)
track([(145.9, 115.645), (145.19, 115.645), (144.66, 116.17)], 0.2, "F", "/REGN")
# USB input: USB1 A4B9 east along y 129.4 to F1.1 (its old way crossed what is now the charger); B4A9 as before
track([(150.66, 130.69), (150.66, 129.95), (151.21, 129.4), (153.25, 129.4), (154.14, 128.51), (154.14, 127.59)], 0.6, "F", "Net-(F1-Pad1)")
track([(155.46, 130.69), (155.46, 128.64), (154.41, 127.59), (154.14, 127.59)], 0.5, "F", "Net-(F1-Pad1)")
# SYS: In2 from the charger's vias west, north up the free column, west to U19's vias (step 4)
zone("SYS", "2", 3, [(149.75, 121.2), (149.75, 123.0), (138.9, 123.0), (138.9, 114.85), (129.2, 114.85), (129.2, 112.75),
                     (141.0, 112.75), (141.0, 121.2)], "SYS")
# +5V: Q1 to C20, and Q1 west then up the column to CN1 pin 1 and C47
track([(145.56, 124.78), (145.56, 125.6), (145.12, 126.04), (145.12, 126.57)], 0.5, "F", "+5V")
track([(143.56, 124.78), (141.0, 124.78), (140.69, 124.47), (140.69, 112.65)], 0.5, "F", "+5V")
track([(140.69, 113.06), (142.52, 113.06)], 0.5, "F", "+5V")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

"""Re-layout C, routing step 2: the battery and BMS power copper, group 'bms-power'.
usage: <KiCad python> s2_bms.py OLD.kicad_pcb BOARD.kicad_pcb   (OLD: the board before re-layout C, cc50d8ae)

Kept from OLD where the parts did not move: BAT+ (contact -> R8, C75, the via block and its zones), BT1- (contact ->
F2), BAT+_RS round R8 and Q3 with its zones, Pack+ at Q3 (its B.Cu strap went to the charger's old place: the link to
the charger comes in step 3), CELL- at F2, the gauge's BAT- copper at U3 with its In1 island and its B.Cu run east of x 132.8.
New, because Q6, NT1 and R68 moved:
  - R68 under Q6 (gate ball B1 straight down to its pad 1), so CELL- leaves balls A1 and C1 west and east;
  - CELL- on In2 from F2 down the left column, east along the north edge of U4's antenna keep-out (x < 106.77, y > 96.23,
    every layer) and down to Q6: five vias at Q6 (2 A, PWR-52 1 A a via), F.Cu zones at A1 and C1;
  - BAT- from balls A2/C2 to NT1 pad 1 in an F.Cu zone; NT1 pad 2 into the GND planes by three vias (2 A, the star point);
  - the gauge's BAT- reference from a via in that zone on B.Cu to the kept run at (132.85, 97.8) (In3 is left whole);
  - BAT+_RS to R68 pad 2 (Q6's gate pull-up, no current) on B.Cu from the via at (155.0, 102.43).
"""
import sys

import pcbnew

old, path = pcbnew.LoadBoard(sys.argv[1]), sys.argv[2]
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
LAYER = {"F": pcbnew.F_Cu, "2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}

grp = pcbnew.PCB_GROUP(b)
grp.SetName("bms-power")
b.Add(grp)
n = {"track": 0, "via": 0, "zone": 0}


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def pts_of(t):
    return [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())]


def take(t) -> bool:
    net, pts = t.GetNetname(), pts_of(t)
    if net in ("/BAT+", "/BT1-", "/BAT+_RS"):
        return True
    if net == "Pack+":
        return t.GetLayer() != pcbnew.B_Cu and all(x >= 154.5 for x, _ in pts)
    if net == "/CELL-":
        return all(x < 106.0 for x, _ in pts)
    if net == "/BAT-":
        g = t.GetParentGroup()
        return bool(g) and g.GetName() == "gauge-bat-ref" and t.GetLayer() != pcbnew.In3_Cu \
            and all(x >= 132.8 for x, _ in pts) and not (t.GetClass() == "PCB_VIA" and abs(pts[0][0] - 132.85) < 0.01)
    return False


for t in old.GetTracks():
    if not take(t):
        continue
    if t.GetClass() == "PCB_VIA":
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(t.GetPosition()); v.SetWidth(t.GetWidth(pcbnew.F_Cu)); v.SetDrill(t.GetDrill())
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); item = v; n["via"] += 1
    else:
        item = pcbnew.PCB_TRACK(b)
        item.SetStart(t.GetStart()); item.SetEnd(t.GetEnd()); item.SetWidth(t.GetWidth()); item.SetLayer(t.GetLayer()); n["track"] += 1
    item.SetNet(b.FindNet(t.GetNetname()))
    add(item)

for z in old.Zones():
    if z.GetIsRuleArea() or z.GetNetname() not in ("/BAT+", "/BAT+_RS", "/BAT-"):
        continue
    if z.GetNetname() == "/BAT-" and z.GetZoneName() != "gauge-gnd":
        continue
    nz = pcbnew.ZONE(b)
    nz.SetLayerSet(z.GetLayerSet()); nz.SetNet(b.FindNet(z.GetNetname())); nz.SetZoneName(z.GetZoneName())
    nz.SetAssignedPriority(z.GetAssignedPriority()); nz.SetLocalClearance(z.GetLocalClearance()); nz.SetMinThickness(z.GetMinThickness())
    nz.SetPadConnection(z.GetPadConnection()); nz.SetIslandRemovalMode(z.GetIslandRemovalMode())
    o, src = nz.Outline(), z.Outline().Outline(0)
    o.NewOutline()
    for i in range(src.PointCount()):
        o.Append(src.CPoint(i).x, src.CPoint(i).y)
    add(nz)
    n["zone"] += 1
print("kept from the board before re-layout C:", n)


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


def zone(net, layer, prio, pts, name="", clearance=0.0, minw=0.15):
    z = pcbnew.ZONE(b)
    z.SetLayer(LAYER[layer]); z.SetNet(b.FindNet(net)); z.SetZoneName(name); z.SetAssignedPriority(prio)
    z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(minw)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for q in pts:
        o.Append(nm(q[0]), nm(q[1]))
    add(z)


# R68 under Q6: pad 1 below gate ball B1
r68 = b.FindFootprintByReference("R68")
r68.SetOrientationDegrees(0)
r68.SetPosition(V(109.67, 102.4))
assert abs(P(next(p for p in r68.Pads() if p.GetNumber() == "1").GetPosition())[0] - 109.16) < 0.01

# CELL-: In2 from F2 to Q6, then F.Cu at balls A1 (west) and C1 (east)
zone("/CELL-", "2", 24, [(100.9, 84.595), (103.75, 84.595), (103.75, 91.0), (112.6, 91.0), (112.6, 102.6), (107.0, 102.6),
                          (107.0, 96.0), (100.9, 96.0)], "bat-return", 0.0, 0.25)
zone("/CELL-", "F", 30, [(107.45, 100.75), (108.75, 100.75), (108.75, 101.6), (108.55, 101.9), (108.55, 102.6), (107.45, 102.6)])
zone("/CELL-", "F", 30, [(109.65, 100.68), (112.35, 100.68), (112.35, 101.3), (109.65, 101.3)])
for x, y in ((107.75, 101.55), (107.75, 102.25), (110.6, 100.98), (111.3, 100.98), (112.0, 100.98)):
    via(x, y, "/CELL-")
# gate: ball B1 to B2 and down to R68 pad 1
track([(109.16, 100.33), (109.16, 100.97), (109.16, 102.4)], 0.15, "F", "Net-(Q6-G-PadB1)")
# BAT-: balls A2, C2 and NT1 pad 1; NT1 pad 2 into the planes
zone("/BAT-", "F", 30, [(108.15, 99.0), (110.7, 99.0), (110.7, 100.55), (108.15, 100.55)])
zone("GND", "F", 30, [(106.85, 97.65), (108.0, 97.65), (108.0, 99.65), (106.85, 99.65)], "nt1-gnd")
for x, y in ((107.1, 98.0), (107.1, 98.65), (107.75, 98.3)):
    via(x, y, "GND", free=False)
# the gauge's BAT- reference: a via in the BAT- zone, B.Cu east to the kept run at (132.85, 97.8)
via(110.4, 99.9, "/BAT-", 0.4, 0.2)
track([(110.4, 99.9), (130.75, 99.9), (132.85, 97.8)], 0.2, "B", "/BAT-")
# BAT+_RS to R68 pad 2 (no current): a via below the pad, B.Cu east to the BMS's via at (155.0, 102.43)
track([(110.18, 102.4), (110.18, 102.95)], 0.2, "F", "/BAT+_RS")
via(110.18, 102.95, "/BAT+_RS", 0.4, 0.2)
track([(110.18, 102.95), (154.48, 102.95), (155.0, 102.43)], 0.2, "B", "/BAT+_RS")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

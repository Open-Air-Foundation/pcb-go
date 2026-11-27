"""Charger signal pins (U5): the small parts next to the pins they serve, and room made where a pin had no way out
(Tanapat: "ทำ s12 กับ charger ให้เสร็จ", then "ย้าย R เล็กเข้าใกล้ขา"). Runs after copy_s12.py on the same copy.
1. R10 (PMID_GD pull-up to REGN) above U5 pins 2-3, (151.9, 115.43) rot 180: R10.2 over pin 3, R10.1 by pin 2.
   R18 (TS bias) in the strip above pins 4-5, (149.5, 115.48) rot 0: R18.2 (TS_BIAS) by pin 5, R18.1 (TS) where a via in
   its pad meets the B.Cu gap between U16's pads. R19 (TS to GND) in R10's old place, (144.2, 116.15) rot 0, on TS's
   way to the cell NTC. R19.1's old GND lead and via go; a GND via in R19.1's pad.
2. REGN's branch to R10's old place (B.Cu along y 115.65, two vias) and U5.2's lead go; the router lays REGN again.
3. The middle Pack+ via west of U5 (0.22 A) moves to (146.2, 116.6); a 0.3/0.15 via for U5.6 (TS) where it stood.
4. /QON: only U5.7's stub and via and SW1-Q7 stay; the router lays the rest again.
5. charger-pgnd zone A (F.Cu GND): bottom edge 120.32 -> 119.35 over x 153.07-154.3 (C3.1 stays in it): SCL and CE go east.
6. SYS pour (F.Cu): east edge 150.99 -> 150.35 over y 119.45-120.85, beside U5 pins 10-11: two 0.3/0.15 vias there for
   CHG_INT (U5.11) and SDA (U5.12), on In2 off the SW strip.
usage: KPY charger_place.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6
g = next(g for g in b.Groups() if g.GetName() == "chg-sig")
def via(net, x, y, d=0.3, h=0.15):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(N(x), N(y))); v.SetWidth(N(d)); v.SetDrill(N(h))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); v.SetNet(b.FindNet(net)); v.SetLocked(True); b.Add(v); g.AddItem(v)
def track(net, pts, w=0.2):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
        t.SetWidth(N(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
def near(t, box):
    pts = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
    return all(box[0] <= mm(q.x) <= box[2] and box[1] <= mm(q.y) <= box[3] for q in pts)
# 1. parts
for ref, x, y, r in (("R10", 151.9, 115.43, 180), ("R18", 149.5, 115.48, 0), ("R19", 144.2, 116.15, 0)):
    f = b.FindFootprintByReference(ref); f.SetPosition(pcbnew.VECTOR2I(N(x), N(y))); f.SetOrientationDegrees(r)
for t in list(b.GetTracks()):                                   # R19.1's old GND lead and via
    if t.GetNetname() == "GND" and near(t, (151.5, 124.3, 152.2, 124.8)): b.Delete(t)
r19 = {p.GetNumber(): p for p in b.FindFootprintByReference("R19").Pads()}
via("GND", mm(r19["1"].GetPosition().x), mm(r19["1"].GetPosition().y))
# 2. REGN branch, U5.2's lead
for t in list(b.GetTracks()):
    if t.GetNetname() != "/REGN": continue
    if t.GetClass() == "PCB_VIA" or t.GetLayer() == pcbnew.B_Cu or near(t, (140, 110, 146.5, 120)) or near(t, (151.7, 115.4, 152.35, 116.4)): b.Delete(t)
# 3. Pack+ via, TS via
for v in b.GetTracks():
    if v.GetClass() == "PCB_VIA" and v.GetNetname() == "Pack+" and abs(v.GetPosition().x - N(149.48)) < 600 and abs(v.GetPosition().y - N(116.95)) < 600:
        v.SetPosition(pcbnew.VECTOR2I(N(146.2), N(116.6)))
via("Net-(U5-TS)", 149.5, 117.05); track("Net-(U5-TS)", [(150.245, 117.155), (149.605, 117.155), (149.5, 117.05)])
# 4. QON
for t in list(b.GetTracks()):
    if t.GetNetname() != "/QON": continue
    if near(t, (150.2, 117.5, 150.9, 117.6)) or near(t, (122.0, 132.8, 127.2, 135.7)): continue
    b.Delete(t)
# 5. charger-pgnd zone A, 6. SYS pour
def reshape(name, net, left, pts):
    z = next(z for z in b.Zones() if z.GetZoneName() == name and z.GetNetname() == net and z.IsOnLayer(pcbnew.F_Cu) and abs(mm(z.GetBoundingBox().GetLeft()) - left) < 0.05)
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(N(x), N(y))
reshape("charger-pgnd", "GND", 152.93, [(156.12, 118.42), (156.12, 120.32), (154.3, 120.32), (154.3, 119.35), (153.07, 119.35), (153.07, 118.62), (152.93, 118.5), (152.93, 118.18), (153.28, 118.18), (153.28, 118.42)])
reshape("SYS", "SYS", 147.72, [(147.72, 118.25), (150.99, 118.25), (150.99, 119.45), (150.35, 119.45), (150.35, 120.85), (150.99, 120.85), (150.99, 123.07), (147.72, 123.07)])
via("/CHG_INT", 150.65, 119.95); track("/CHG_INT", [(150.985, 119.185), (150.985, 119.8), (150.835, 119.95), (150.65, 119.95)])
via("/SDA", 150.65, 120.45); track("/SDA", [(151.385, 119.185), (151.385, 120.2), (151.135, 120.45), (150.65, 120.45)])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print("charger parts placed, room made")

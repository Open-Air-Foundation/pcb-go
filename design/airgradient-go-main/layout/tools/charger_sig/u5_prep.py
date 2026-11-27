"""Make room round U5 (charger) for its signal pins, the least that frees each one:
1. The middle Pack+ via of the column west of U5, (149.48, 116.95), 0.22 A of 2 A, moves into the west part of the Pack+
   pour at (146.2, 116.6), beside the two 0.5/0.3 vias there.
2. U5.6 (TS): a 0.3/0.15 via at (149.5, 117.05) where that via stood, stub from the pad centre, a 45-degree step in.
3. /QON: of last step's route only U5.7's stub and via (150.85, 117.53) and SW1-Q7 stay; the rest is routed again.
4. charger-pgnd zone A (F.Cu GND): its bottom edge up from y 120.32 to 119.35 over x 153.07-154.3 only (C3.1 stays in it;
   C6.1 and the via at 120.16 untouched): lanes east of U5's south pins.
usage: KPY u5_prep.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
def via_at(net, x, y):
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and abs(v.GetPosition().x - N(x)) < 600 and abs(v.GetPosition().y - N(y)) < 600: return v
    raise SystemExit("via not found %s %s %s" % (net, x, y))
v = via_at("Pack+", 149.48, 116.95); v.SetPosition(pcbnew.VECTOR2I(N(146.2), N(116.6)))
g = next(g for g in b.Groups() if g.GetName() == "chg-sig")
def track(net, a, c, w=0.2, L=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(w)); t.SetLayer(L); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
tv = pcbnew.PCB_VIA(b); tv.SetPosition(pcbnew.VECTOR2I(N(149.5), N(117.05))); tv.SetWidth(N(0.3)); tv.SetDrill(N(0.15))
tv.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); tv.SetIsFree(True); tv.SetNet(b.FindNet("Net-(U5-TS)")); tv.SetLocked(True); b.Add(tv); g.AddItem(tv)
track("Net-(U5-TS)", (150.245, 117.155), (149.605, 117.155)); track("Net-(U5-TS)", (149.605, 117.155), (149.5, 117.05))
# QON: drop the router copper between U5.7's via and Q7.3
keep = set()
for t in b.GetTracks():
    if t.GetNetname() != "/QON": continue
    if t.GetClass() == "PCB_VIA":
        if abs(t.GetPosition().x - N(150.85)) < 600 and abs(t.GetPosition().y - N(117.53)) < 600: keep.add(t.m_Uuid.AsString())
    else:
        pts = [(t.GetStart().x / 1e6, t.GetStart().y / 1e6), (t.GetEnd().x / 1e6, t.GetEnd().y / 1e6)]
        if all(150.2 <= x <= 150.9 and 117.5 <= y <= 117.6 for x, y in pts): keep.add(t.m_Uuid.AsString())      # U5.7 stub
        if all(122.0 <= x <= 127.2 and 132.8 <= y <= 135.7 for x, y in pts): keep.add(t.m_Uuid.AsString())      # SW1 - Q7.3
rm = [t for t in b.GetTracks() if t.GetNetname() == "/QON" and t.m_Uuid.AsString() not in keep]
for t in rm: b.Delete(t)
z = next(z for z in b.Zones() if z.GetZoneName() == "charger-pgnd" and abs(z.GetBoundingBox().GetLeft() - N(152.93)) < 20000)
o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
for x, y in ((156.12, 118.42), (156.12, 120.32), (154.3, 120.32), (154.3, 119.35), (153.07, 119.35), (153.07, 118.62), (152.93, 118.5), (152.93, 118.18), (153.28, 118.18), (153.28, 118.42)):
    o.Append(N(x), N(y))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b)
print("prepared: QON pieces dropped %d, kept %d" % (len(rm), len(keep)))

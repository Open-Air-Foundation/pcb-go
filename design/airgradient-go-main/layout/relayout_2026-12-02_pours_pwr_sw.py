"""The power pours of In2 (PWR) that carry 2 A or more get copper on In3 (SW) in parallel, through the nets' own vias.

1. VBUS, /SW and Pack+: the In2 zone gets In3 as a second layer (same outline, same settings).
2. /BAT+_RS: its own zone on In3, 'bat-rs-sw'. A copy of the In2 outline would close the VDD_SW plane's way north to
   the GNSS beside R8 (DRC: unconnected), so this outline starts 0.45 mm further east at R8 and follows /SDA's track.
3. /SDA on In3, from the fuel gauge's via (156.26, 100.77) to its via at (153.58, 104.32), no longer goes down through
   the via field of Q3: it runs west below the /BAT- via, then beside /SCL (0.34 mm pitch), then down x 153.58.
   That leaves /BAT+_RS on In3 in one piece with all four vias of its Q3 end.
4. Rule areas on In3: 'sw-node-in3' goes (the /SW pour stands there now); new 'charger-pocket-in3' keeps the VDD_SW
   plane out of the pocket between Pack+, /SW and VBUS north of U5 (3.8 mm2, no via, on a 0.02 mm neck);
   'usb1-leg-sliver' (In1, In2) gets In3 too (the 0.037 mm sliver at USB1's leg comes back with the new fill).
No via is added or moved.
Board before: the one of commit 884c7a0 (sha1 25e1d57f). The board in the repository is the file this script wrote in
a scratch copy of the project (sha1 9ae77e5d): DRC 112 -> 112, item for item; unconnected 0; parity 0.
Measured on KiCad's fills, In2 alone -> In2 and In3: VBUS 5.39 -> 2.70 mOhm, /SW 1.52 -> 0.76, Pack+ 9.95 -> 4.98,
/BAT+_RS 4.01 -> 2.28. The VDD_SW plane from U25's vias to the In3 track that feeds the GNSS: 22.7 -> 37.2 mOhm; its
narrowest place is now 0.35 mm at (158.3, 93.6), between the ePaper track's corner and the /MCU_TX via.
usage: KPY relayout_2026-12-02_pours_pwr_sw.py BOARD   (written in place, project files beside it)"""
import math
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
PWR, SW = b.GetLayerID("PWR"), b.GetLayerID("SW")
assert (PWR, SW) == (pcbnew.In2_Cu, pcbnew.In3_Cu), (PWR, SW)
nm = lambda v: int(round(v * 1e6))
mm = lambda v: v / 1e6

TWO_LAYERS = ["VBUS", "/SW", "Pack+"]
# clear of the three outlines: Pack+ ends at x 150.0, /SW starts at y 116.92, VBUS at x 153.88 from y 115.0 down
POCKET = [(150.15, 114.70), (154.05, 114.70), (154.05, 114.95), (153.70, 114.95), (153.70, 116.45), (150.15, 116.45)]
# /BAT+_RS on In3: head at R8 from x 159.45 (the In2 outline starts at 159.0), then 0.3 mm beside /SDA's centre line
BAT_RS_SW = [(159.45, 92.45), (162.35, 92.45), (162.35, 94.45), (160.60, 94.45), (160.60, 102.85), (154.60, 102.85),
             (154.60, 101.65), (155.804, 101.65), (158.60, 98.854), (158.60, 95.20), (159.45, 95.20)]
G_VIA, B_VIA = (156.2596, 100.7704), (153.5791, 104.3208)
SDA_OLD = [((156.2596, 100.7704), (156.2296, 100.7704)), ((155.85, 101.15), (156.2296, 100.7704)), ((155.85, 102.25), (155.85, 101.15)),
           ((155.55, 102.55), (155.85, 102.25)), ((155.55, 102.55), (154.86, 103.24)), ((154.86, 103.24), (154.562, 103.24)),
           ((154.562, 103.24), (153.5791, 104.2229)), ((153.5791, 104.3208), (153.5791, 104.2229))]
y_run = 101.35                                     # 0.15 mm clear of the /BAT- via at (155.48, 100.90)
p1 = (G_VIA[0] - (y_run - G_VIA[1]), y_run)        # 45 degrees down-left from the gauge's via
p2 = (154.65, y_run)                               # here the track is 0.34 mm from /SCL and 0.44 mm from the U3-BAT via
p3 = (B_VIA[0], y_run + (p2[0] - B_VIA[0]))        # 45 degrees down-left to x of the end via
SDA_NEW = [(G_VIA, p1), (p1, p2), (p2, p3), (p3, B_VIA)]


def rule_area(name, pts):
    assert not any(z.GetZoneName() == name for z in b.Zones()), name + " is there already"
    r = pcbnew.ZONE(b)
    r.SetIsRuleArea(True); r.SetLayer(SW); r.SetZoneName(name)
    o = r.Outline(); o.NewOutline()                # points go into the zone's own outline (SetOutline keeps a freed pointer)
    for x, y in pts:
        o.Append(nm(x), nm(y))
    r.SetDoNotAllowZoneFills(True); r.SetDoNotAllowTracks(False); r.SetDoNotAllowVias(False)
    r.SetDoNotAllowPads(False); r.SetDoNotAllowFootprints(False); r.SetLocked(True)
    b.Add(r)


def power_zone(net):
    zs = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(PWR)]
    assert len(zs) == 1, (net, len(zs))
    return zs[0]


# 1. second layer
for net in TWO_LAYERS:
    z = power_zone(net)
    assert not z.IsOnLayer(SW), net + " is on In3 already"
    ls = z.GetLayerSet(); ls.AddLayer(SW); z.SetLayerSet(ls)

# 3. /SDA on In3 (before the zone, so the fill sees the new track)
same = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.002
old = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == SW and t.GetNetname() == "/SDA":
        a, c = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if any((same(a, p) and same(c, q)) or (same(a, q) and same(c, p)) for p, q in SDA_OLD):
            old.append(t)
assert len(old) == len(SDA_OLD), (len(old), len(SDA_OLD))
sda = old[0].GetNet()
width = old[0].GetWidth()
for t in old:
    b.Remove(t)
for p, q in SDA_NEW:
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(nm(p[0]), nm(p[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(q[0]), nm(q[1])))
    t.SetWidth(width); t.SetLayer(SW); t.SetNet(sda)
    b.Add(t)

# 2. /BAT+_RS on In3
src = power_zone("/BAT+_RS")
assert not any(z.GetZoneName() == "bat-rs-sw" for z in b.Zones())
z = pcbnew.ZONE(b)
z.SetLayer(SW); z.SetNet(src.GetNet()); z.SetZoneName("bat-rs-sw")
o = z.Outline(); o.NewOutline()
for x, y in BAT_RS_SW:
    o.Append(nm(x), nm(y))
z.SetAssignedPriority(src.GetAssignedPriority()); z.SetLocalClearance(src.GetLocalClearance())
z.SetMinThickness(src.GetMinThickness()); z.SetPadConnection(src.GetPadConnection())
z.SetThermalReliefGap(src.GetThermalReliefGap()); z.SetThermalReliefSpokeWidth(src.GetThermalReliefSpokeWidth())
z.SetIslandRemovalMode(src.GetIslandRemovalMode()); z.SetMinIslandArea(src.GetMinIslandArea())
b.Add(z)

# 4. rule areas
old_rule = [r for r in b.Zones() if r.GetIsRuleArea() and r.GetZoneName() == "sw-node-in3"]
assert len(old_rule) == 1, len(old_rule)
b.Remove(old_rule[0])
rule_area("charger-pocket-in3", POCKET)
leg = [r for r in b.Zones() if r.GetIsRuleArea() and r.GetZoneName() == "usb1-leg-sliver"]
assert len(leg) == 1 and not leg[0].IsOnLayer(SW), len(leg)
ls = leg[0].GetLayerSet(); ls.AddLayer(SW); leg[0].SetLayerSet(ls)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("/SDA on In3: %d segments out (%.2f mm), %d in (%.2f mm)" % (len(SDA_OLD), sum(math.dist(p, q) for p, q in SDA_OLD), len(SDA_NEW), sum(math.dist(p, q) for p, q in SDA_NEW)))
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() not in TWO_LAYERS + ["/BAT+_RS", "VDD_SW"]:
        continue
    for L in (PWR, SW):
        if z.IsOnLayer(L):
            f = z.GetFilledPolysList(L)
            print("%-9s %-3s priority %2d: %7.1f mm2 in %d piece(s)" % (z.GetNetname(), b.GetLayerName(L), z.GetAssignedPriority(), f.Area() / 1e12, f.OutlineCount()))

"""The two rail planes of R-V3-41, as the routed board had them: +3.3V over all of In2 (under the other power pours,
priority 2) and VDD_SW over all of In3 (priority 2); 0.25 mm clearance, 0.25 mm minimum width, solid pad connection.
Plus a rule area on In3 that keeps VDD_SW's pour from under In2's switch node (as the router kept signals off it).
usage: KPY add_planes.py OLD BOARD   (BOARD written in place)"""
import sys
import pcbnew

OLD, path = sys.argv[1], sys.argv[2]
o = pcbnew.LoadBoard(OLD); b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))


def set_outline(z, sps):
    """Copy the points into the zone's own outline: ZONE.SetOutline() keeps the pointer it gets, and Python frees the
    temporary SHAPE_POLY_SET, which left a zone with no polygon."""
    out = z.Outline(); out.RemoveAllContours()
    for i in range(sps.OutlineCount()):
        c = sps.Outline(i); out.NewOutline()
        for k in range(c.PointCount()):
            out.Append(c.CPoint(k).x, c.CPoint(k).y)


for name, lname in (("3.3V", "PWR"), ("VDD_SW", "SW")):
    src = next(z for z in o.Zones() if z.GetZoneName() == name and not z.GetIsRuleArea())
    assert not any(z.GetZoneName() == name and z.GetLayer() == b.GetLayerID(lname) for z in b.Zones()), "already there"
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(lname)); z.SetNet(b.FindNet(src.GetNetname())); z.SetZoneName(name)
    set_outline(z, src.Outline())
    # In2: priority 1, under the DC/DC step's own '3.3V-out' zone (priority 2, same net) and every other power pour
    z.SetAssignedPriority(1 if lname == "PWR" else src.GetAssignedPriority()); z.SetLocalClearance(src.GetLocalClearance())
    z.SetMinThickness(src.GetMinThickness()); z.SetPadConnection(src.GetPadConnection())
    z.SetThermalReliefGap(src.GetThermalReliefGap()); z.SetThermalReliefSpokeWidth(src.GetThermalReliefSpokeWidth())
    z.SetIslandRemovalMode(src.GetIslandRemovalMode()); z.SetMinIslandArea(src.GetMinIslandArea())
    z.SetLocked(True)
    b.Add(z)
sw = next(z for z in b.Zones() if z.GetNetname() == "/SW" and z.GetLayer() == pcbnew.In2_Cu)
s = pcbnew.SHAPE_POLY_SET(sw.Outline()); s.Inflate(nm(0.3), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, nm(0.005))
r = pcbnew.ZONE(b); r.SetIsRuleArea(True); r.SetLayer(pcbnew.In3_Cu); r.SetZoneName("sw-node-in3")
set_outline(r, s); r.SetDoNotAllowZoneFills(True); r.SetDoNotAllowTracks(False); r.SetDoNotAllowVias(False)
r.SetDoNotAllowPads(False); r.SetDoNotAllowFootprints(False); r.SetLocked(True)
b.Add(r)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
for z in b.Zones():
    if z.GetZoneName() in ("3.3V", "VDD_SW", "sw-node-in3"):
        z.CalculateFilledArea()
        print(z.GetZoneName(), "outline pts %d, filled %.0f mm2" % (z.Outline().FullPointCount(), z.GetFilledArea() / 1e12))

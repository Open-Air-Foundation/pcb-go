"""Two additions after relayout_2026-12-02_pours_pwr_sw.py.

1. A VDD_SW track on In3 (SW), 0.5 mm wide, through the plane's neck beside R8, between /ePaper MOSI's corner and the
   /MCU_TX via. The GNSS's supply reached it through 0.35 mm of zone fill there, 0.10 mm above the zone's minimum
   width; the track is copper that a refill cannot drop.
2. Ground round the 32 kHz crystal on F.Cu: zone 'xtal-guard' (GND) round Y1, C87 and C88, 0.2 mm from the crystal
   nets, tied to the planes by the five ground vias already there and joined to C87, C88 and C25's ground pads and,
   by its track, U4 pad 63. Rule area 'xtal-body' keeps it from under Y1's body between the pads (FC-135R p4: no
   pattern in the shaded area). With 0.3 mm the fill cannot pass between the /NAND CS via and C88 and the north-west
   side stays open; with 0.2 mm it does (0.28 mm wide there). It stays open where the two lines enter from U4.
   Field solve of the crystal's stray (simulation/boot-clocks/xtal_cap_fd.py): P 1.318 -> 1.322 pF, N 1.311 -> 1.315 pF;
   the offset at 25 C moves by -0.05 ppm.
No via is added or moved. Board before: sha1 104d22a9; DRC 112 -> 112, item for item; unconnected 0; parity 0.
usage: KPY relayout_2026-12-02b_neck_xtal_guard.py BOARD [GAP_MM]   (written in place, project files beside it)"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
SW = b.GetLayerID("SW")
assert SW == pcbnew.In3_Cu

NECK = [(158.85, 92.30), (158.85, 93.00), (157.40, 94.45)]   # down beside the /BAT+_RS head, then 45 degrees through the neck
# east edge: 126.10 beside the DC/DC's own ground zone (from x 126.3, y up to 118.8), then 126.35 so the fill joins C25's
# ground pad and the ground via at (126.36, 123.84)
GUARD = [(122.10, 117.90), (126.10, 117.90), (126.10, 119.00), (126.35, 119.00), (126.35, 125.40), (122.10, 125.40)]
CLEAR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
BODY = [(123.50, 120.60), (125.50, 120.60), (125.50, 122.60), (123.50, 122.60)]   # between Y1's pads (pads y 119.85-120.85 and 122.35-123.35)

for name in ("xtal-guard", "xtal-body"):
    assert not any(z.GetZoneName() == name for z in b.Zones()), name + " is there already"
vdd = b.FindNet("VDD_SW")
for p, q in zip(NECK, NECK[1:]):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(nm(p[0]), nm(p[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(q[0]), nm(q[1])))
    t.SetWidth(nm(0.5)); t.SetLayer(SW); t.SetNet(vdd)
    b.Add(t)


def outline(z, pts):
    o = z.Outline(); o.NewOutline()            # points go into the zone's own outline (SetOutline keeps a freed pointer)
    for x, y in pts:
        o.Append(nm(x), nm(y))


r = pcbnew.ZONE(b)
r.SetIsRuleArea(True); r.SetLayer(pcbnew.F_Cu); r.SetZoneName("xtal-body"); outline(r, BODY)
r.SetDoNotAllowZoneFills(True); r.SetDoNotAllowTracks(False); r.SetDoNotAllowVias(False)
r.SetDoNotAllowPads(False); r.SetDoNotAllowFootprints(False); r.SetLocked(True)
b.Add(r)

z = pcbnew.ZONE(b)
z.SetLayer(pcbnew.F_Cu); z.SetNet(b.FindNet("GND")); z.SetZoneName("xtal-guard"); outline(z, GUARD)
z.SetAssignedPriority(2); z.SetLocalClearance(nm(CLEAR)); z.SetMinThickness(nm(0.2))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
b.Add(z)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
f = z.GetFilledPolysList(pcbnew.F_Cu)
print("xtal-guard on F.Cu: %.2f mm2 in %d piece(s)" % (f.Area() / 1e12, f.OutlineCount()))

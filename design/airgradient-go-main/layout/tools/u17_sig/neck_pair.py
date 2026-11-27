"""MCU_RX and MCU_TX through the neck north of BT1's screw, as the earlier board 7a187ca had them (git show
7a187ca:PCB/airgradient-go-main/airgradient-go-main.kicad_pcb): F.Cu, 0.195 mm wide, MCU_RX the inner lane at y 69.535,
MCU_TX the outer at y 69.830, between the GNSS feed's 1 mm (R-V3-31) and the screw hole's 0.2 mm. The router joins
their ends (153.70, 71.38) / (154.00, 71.50) on the west and (157.29, 72.02) / (157.00, 72.14) on the east.
Measured: 1.30 mm to the feed's way, 1.37 mm to C86.2, 2.21 mm to AE1.1, 0.41 mm to the hole. usage: KPY neck_pair.py BOARD [GROUP]"""
import sys

import pcbnew

PIECES = {
    "/MCU_RX": [(153.702, 71.380), (153.702, 70.420), (154.586, 69.535), (156.415, 69.535), (157.292, 70.411), (157.292, 72.020)],
    "/MCU_TX": [(153.996, 71.502), (153.996, 70.542), (154.708, 69.830), (156.293, 69.830), (156.997, 70.534), (156.997, 72.142)],
}
b = pcbnew.LoadBoard(sys.argv[1])
grp = None
if len(sys.argv) > 2:
    grp = next((g for g in b.Groups() if g.GetName() == sys.argv[2]), None)
    if grp is None:
        grp = pcbnew.PCB_GROUP(b); grp.SetName(sys.argv[2]); b.Add(grp)
mm = lambda x, y: pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))
n = 0
for net, pts in PIECES.items():
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(mm(*a)); t.SetEnd(mm(*c)); t.SetWidth(195000); t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet(net)); b.Add(t); n += 1
        if grp: grp.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("neck pair: %d pieces" % n)

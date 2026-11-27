"""SCL and SDA down the east strip on F.Cu as the board had them before this step (35fea22d): x 157.90 to SCL's via at
(157.90, 95.25) and x 158.16 to SDA's via at (158.30, 94.60), 0.15 mm wide, from y 73.30 down. The corner rip took them
out whole (their tops lay in the box); laying them back keeps the strip as it was, MCU_TX at x 158.56 beside them, and
leaves the router only the way from the neck to their tops. usage: KPY strip_lanes.py BOARD [GROUP]"""
import sys

import pcbnew

PIECES = {"/SCL": [(157.90, 73.30), (157.90, 95.25)],
          "/SDA": [(158.16, 73.30), (158.16, 94.30), (158.30, 94.44), (158.30, 94.60)]}
b = pcbnew.LoadBoard(sys.argv[1])
grp = None
if len(sys.argv) > 2:
    grp = next((g for g in b.Groups() if g.GetName() == sys.argv[2]), None)
    if grp is None:
        grp = pcbnew.PCB_GROUP(b); grp.SetName(sys.argv[2]); b.Add(grp)
mm = lambda x, y: pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))
for net, pts in PIECES.items():
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(mm(*a)); t.SetEnd(mm(*c)); t.SetWidth(150000); t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet(net)); b.Add(t)
        if grp: grp.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("strip lanes: SCL x 157.90, SDA x 158.16 from y 73.30")

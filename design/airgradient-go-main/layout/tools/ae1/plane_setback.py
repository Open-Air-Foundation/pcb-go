"""Keep the two power planes back from the antenna's clear area: a second rule area round gnss-antenna (2026-11-27;
Tanapat, to the proposal that came with the S11 measurement of a 3.0 board: "ที่ตามที่แนะนำ", read as "do as
recommended").
usage: KPY plane_setback.py BOARD [--w 1.0] [--points OUT.json]      (BOARD is written in place; project files beside it)

The rule area gnss-antenna keeps pours out on all six layers, so GND (In1), +3.3V (In2), VDD_SW (In3) and GND2 (In4)
all ended on the same line. This adds the rule area gnss-antenna-setback on In2 and In3 only: gnss-antenna's outline
grown by --w (square corners), pours not allowed, tracks and vias allowed. After the refill the two power planes end
--w further from the antenna than the two ground planes, and the band between holds ground on In1 and In4 only, which
is where layout/tools/planes/gnd_stitch.py --fence puts the vias that tie them.
--w 1.0 mm: room for a 0.4 mm via and the plane's 0.25 mm clearance on each side of it (0.9 mm). No vendor gives a
number for this; the usual figure of 20 times the plane spacing (0.13 mm core: 2.6 mm) does not fit beside the neck
between BT1's screw hole and AE1.
Run again, it replaces the area. --points also writes the outline's points.
"""
import json
import sys

import pcbnew
from shapely.geometry import Polygon

args = sys.argv[1:]
W = float(args[args.index("--w") + 1]) if "--w" in args else 1.0
SRC, NAME = "gnss-antenna", "gnss-antenna-setback"
b = pcbnew.LoadBoard(args[0])
src = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == SRC][0]
o = src.Outline().Outline(0)
grown = Polygon([(o.CPoint(i).x / 1e6, o.CPoint(i).y / 1e6) for i in range(o.PointCount())]).buffer(W, join_style=2, mitre_limit=3.0)
pts = [(round(x, 4), round(y, 4)) for x, y in list(grown.exterior.coords)[:-1]]
for z in [z for z in b.Zones() if z.GetZoneName() == NAME]:
    b.Delete(z)
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True)
z.SetZoneName(NAME)
layers = pcbnew.LSET()
layers.AddLayer(pcbnew.In2_Cu)
layers.AddLayer(pcbnew.In3_Cu)
z.SetLayerSet(layers)
z.SetDoNotAllowZoneFills(True)
for allow in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
    allow(False)
z.SetHatchStyle(src.GetHatchStyle())
z.Outline().NewOutline()                 # filled in place: SetOutline() takes the shape over and leaves an empty zone
for x, y in pts:
    z.Outline().Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(args[0], b)
if "--points" in args:
    json.dump(pts, open(args[args.index("--points") + 1], "w"))
print("%s: %s grown by %.2f mm, %d points, on %s: %s" % (NAME, SRC, W, len(pts), [b.GetLayerName(l) for l in z.GetLayerSet().Seq()], pts))

"""Add AE1's clear area to a router input: no track or via of any net within 2.0 mm of AE1's pads on any layer
(R-V3-31, CA-G01 manual 5.4.2-5.4.3). The board's rule area gnss-antenna keeps pours out only, so neither the router nor
DRC sees this rule. The pads are read from the board (3.0 x 1.2 mm, the part turned 91.5 degrees) and grown by 2.0 mm
plus the router's own margin. usage: python3 ae1_keepout.py o.json BOARD"""
import json
import subprocess
import sys

CLR = 2.0
KPY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
o, board = sys.argv[1], sys.argv[2]
d = json.load(open(o))
T, V = d["params"]["TRK"], d["params"]["VIAI"]
out = subprocess.run([KPY, "-c", """
import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1]); res = {}
for kind, g in (("trk", float(sys.argv[2])), ("via", float(sys.argv[3]))):
    res[kind] = []
    for p in b.FindFootprintByReference("AE1").Pads():
        s = p.GetEffectivePolygon(pcbnew.F_Cu).CloneDropTriangulation()
        s.Inflate(int(g * 1e6), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000)
        ol = s.Outline(0)
        res[kind].append([[ol.CPoint(i).x / 1e6, ol.CPoint(i).y / 1e6] for i in range(ol.PointCount())])
print(json.dumps(res))
""", board, str(CLR + T), str(CLR + V)], capture_output=True, text=True).stdout.strip().split("\n")[-1]
polys = json.loads(out)
for kind in ("trk", "via"):
    for L in d["obst"][kind]:
        d["obst"][kind][L].setdefault("_rule", []).extend(polys[kind])
json.dump(d, open(o, "w"))
print("AE1 clear area added (%.1f mm round its pads) on" % CLR, list(d["obst"]["trk"]), "and vias on", list(d["obst"]["via"]))

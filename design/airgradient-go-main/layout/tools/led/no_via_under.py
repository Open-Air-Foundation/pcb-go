"""No router via under a footprint's body box (2026-11-26): the router once put LED_3_G's via between U20's top pad row and
its thermal pad (U20 is a QFN on B.Cu). usage: python3 no_via_under.py o.json REF   (box from the board copy's footprint)"""
import json
import subprocess
import sys

KPY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
o, ref = sys.argv[1], sys.argv[2]
d = json.load(open(o))
BOXES = {"U20": [145.45, 62.9, 152.45, 68.75]}         # U20's pads and body, from the board (pads 145.51-152.37, 62.96-68.71)
x0, y0, x1, y1 = BOXES[ref]
for L in d["obst"]["via"]:
    d["obst"]["via"][L].setdefault("_rule", []).append([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
json.dump(d, open(o, "w"))
print("no via under %s" % ref)

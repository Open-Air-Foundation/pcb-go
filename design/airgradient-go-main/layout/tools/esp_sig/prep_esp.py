"""Router input for the ESP32 signals: islands of these nets only, every other net's obstacles in _base, In3 closed to
tracks (the VDD_SW pour), In2 kept out of the plane's two strips beside the battery cut-out, and the crystal kept clear: nothing within 0.5 mm of the XTAL_32K lines on F.Cu (RT-08) and no
track or via under Y1's courtyard on any layer (RF-22). usage: python3 prep_esp.py o.json BOARD NET,NET,..."""
import json
import math
import subprocess
import sys

d = json.load(open(sys.argv[1])); board = sys.argv[2]; keep = sys.argv[3].split(",")
for kind in d["obst"]:
    for L, byn in d["obst"][kind].items():
        for n in list(byn):
            if n not in keep and n not in ("_base", "_rule"):
                byn.setdefault("_base", []).extend(byn.pop(n))
d["islands"] = {n: v for n, v in d["islands"].items() if n in keep}
x0, y0, x1, y1 = d["box"]
import os
R = lambda a, b, c, e: [[a, b], [c, b], [c, e], [a, e]]
if not os.environ.get("OPEN_IN3"):
    d["obst"]["trk"].setdefault("3", {}).setdefault("_rule", []).append(R(x0 - 1, y0 - 1, x1 + 1, y1 + 1))
elif os.environ.get("IN3_BOX"):                               # In3 open only inside this box (U17 step: the east strip)
    a, b_, c, e = map(float, os.environ["IN3_BOX"].split(","))
    for r in (R(x0 - 1, y0 - 1, a, y1 + 1), R(c, y0 - 1, x1 + 1, y1 + 1), R(a, y0 - 1, c, b_), R(a, e, c, y1 + 1)):
        d["obst"]["trk"].setdefault("3", {}).setdefault("_rule", []).append(r)
T, V = d["params"]["TRK"], d["params"]["VIAI"]
KPY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
geo = json.loads(subprocess.run([KPY, "-c", """
import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1])
s = [[t.GetStart().x / 1e6, t.GetStart().y / 1e6, t.GetEnd().x / 1e6, t.GetEnd().y / 1e6, t.GetWidth() / 1e6] for t in b.GetTracks()
     if t.GetClass() == "PCB_TRACK" and t.GetNetname().startswith("/XTAL_32K") and t.GetLayer() == pcbnew.F_Cu]
bb = b.FindFootprintByReference("Y1").GetCourtyard(pcbnew.F_CrtYd).BBox()
print(json.dumps({"s": s, "y1": [bb.GetLeft() / 1e6, bb.GetTop() / 1e6, bb.GetRight() / 1e6, bb.GetBottom() / 1e6]}))
""", board], capture_output=True, text=True).stdout.strip().split("\n")[-1])


def capsule(ax, ay, bx, by, r):
    a = math.atan2(by - ay, bx - ax)
    pts = []
    for k in range(9):                                       # half circle round b, then round a
        t = a - math.pi / 2 + math.pi * k / 8
        pts.append([bx + r * math.cos(t), by + r * math.sin(t)])
    for k in range(9):
        t = a + math.pi / 2 + math.pi * k / 8
        pts.append([ax + r * math.cos(t), ay + r * math.sin(t)])
    return pts


GUARD = 0.5                                                   # RT-08
for ax, ay, bx, by, w in geo["s"]:
    d["obst"]["trk"].setdefault("F", {}).setdefault("_rule", []).append(capsule(ax, ay, bx, by, w / 2 + GUARD + T))
    for L in list(d["obst"]["via"]):
        d["obst"]["via"][L].setdefault("_rule", []).append(capsule(ax, ay, bx, by, w / 2 + GUARD + V))
cx0, cy0, cx1, cy1 = geo["y1"]
rect = lambda g: [[cx0 - g, cy0 - g], [cx1 + g, cy0 - g], [cx1 + g, cy1 + g], [cx0 - g, cy1 + g]]
for L in ("F", "2", "3", "B"):
    d["obst"]["trk"].setdefault(L, {}).setdefault("_rule", []).append(rect(T))
for L in list(d["obst"]["via"]):
    d["obst"]["via"][L].setdefault("_rule", []).append(rect(V))
# In2: the +3.3V plane joins its north and south halves only beside the battery cut-out; no In2 track in those strips
# (a first try split the plane at x 159.3, y 79-86)
for x0_, x1_ in ((100.0, 106.6), (157.3, 165.0)):           # cut-out x 106.47-157.47, y 70.94-97.35
    d["obst"]["trk"].setdefault("2", {}).setdefault("_rule", []).append([[x0_, 70.0], [x1_, 70.0], [x1_, 98.0], [x0_, 98.0]])
json.dump(d, open(sys.argv[1], "w"))
print("crystal pieces guarded:", len(geo["s"]), "| islands:", {n: [e["desc"] for e in v] for n, v in d["islands"].items()})

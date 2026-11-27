"""Keep a set of nets on In2 inside a corridor (2026-11-26, LED step): every In2 cell outside the corridor's rectangles,
and F.Cu/B.Cu outside the end boxes, become router obstacles for these nets. A router left free on In2 lays the LED lines
in loops that cut the +3.3V plane into pieces (a trial: 6 pieces, 4 +3.3V items unconnected); one corridor along the
notch's bottom edge keeps them in a bundle beside the plane.
usage: python3 corridor.py o.json CORRIDOR.json   (CORRIDOR.json: {"in2": [[x0,y0,x1,y1], ...], "fb": [[x0,y0,x1,y1], ...]})"""
import json
import sys

d = json.load(open(sys.argv[1])); c = json.load(open(sys.argv[2]))
X0, Y0, X1, Y1 = d["box"]; G = 0.1
inside = lambda x, y, rects: any(a <= x <= cx and b <= y <= cy for a, b, cx, cy in rects)


def block(rects):
    out = []
    ny = int((Y1 - Y0) / G) + 1; nx = int((X1 - X0) / G) + 1
    for j in range(ny):
        y = Y0 + j * G; run = None
        for i in range(nx + 1):
            x = X0 + i * G
            free = i < nx and inside(x, y, rects)
            if not free and i < nx:
                run = x if run is None else run
            elif run is not None:
                out.append([[run - G / 2, y - G / 2], [x - G / 2, y - G / 2], [x - G / 2, y + G / 2], [run - G / 2, y + G / 2]]); run = None
    return out


d["obst"]["trk"]["2"].setdefault("_rule", []).extend(block(c["in2"]))
fb = block(c["fb"])
for L in ("F", "B"):
    d["obst"]["trk"][L].setdefault("_rule", []).extend(fb)
for L in d["obst"]["via"]:                     # vias only where F/B or In2 is open
    d["obst"]["via"][L].setdefault("_rule", []).extend(block(c["in2"] + c["fb"]))
json.dump(d, open(sys.argv[1], "w"))
print("corridor: In2 kept to %d rectangles, F/B to %d" % (len(c["in2"]), len(c["fb"])))

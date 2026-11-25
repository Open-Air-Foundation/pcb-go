"""Scratch: single parts to the nearest free spot by a pin, top or bottom side. usage: python3 plan_small.py geom.json moves.json shapes.json

Free (per side): courtyard keeps GAP from that side's courtyards, from the other side's THT pads and that side's
no-footprint rule areas, EDGE from the board edge and cut-outs; on the top also off the holder's rim (y < 93.25 under
the cell). Cost: distance from the part's named pad to its target, plus a penalty for the bottom side when the
part prefers the top.
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
from scipy.signal import fftconvolve

H, GAP, EDGE = 0.05, 0.25, 0.30
X0, Y0, X1, Y1 = 99.0, 57.0, 165.0, 149.0
NX, NY = int((X1 - X0) / H), int((Y1 - Y0) / H)
g = json.load(open(sys.argv[1]))
fp = {f["ref"]: f for f in g["fps"] if f["ref"]}


def raster(polys, off=(X0, Y0), shape=(NY, NX)):
    img = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(img)
    for p in polys:
        if isinstance(p, dict):
            d.polygon([((x - off[0]) / H, (y - off[1]) / H) for x, y in p["hole"]], fill=0)
        elif len(p) >= 3:
            d.polygon([((x - off[0]) / H, (y - off[1]) / H) for x, y in p], fill=1)
    return np.asarray(img, dtype=bool)


def grow(mask, r):
    return distance_transform_edt(~mask) * H <= r + 1e-9


def _unused_rot(v, deg):                          # KiCad orientation: counter-clockwise on screen (y down)
    a = math.radians(deg)
    v = np.asarray(v, float)
    return np.stack([v[..., 0] * math.cos(a) + v[..., 1] * math.sin(a), -v[..., 0] * math.sin(a) + v[..., 1] * math.cos(a)], -1)


PARTS = [  # ref, pad that matters, target (ref, pad), sides allowed in order of preference, penalty for the second side
    ("NT1", "1", ("Q6", "A2"), "FB", 3.0),
    ("R68", "1", ("Q6", "B1"), "FB", 3.0),
    ("C71", "1", ("U26", "4"), "FB", 0.0),
    ("C42", "1", ("U26", "4"), "FB", 0.0),
    ("R3", "2", ("U26", "2"), "FB", 0.0),
    ("R54", "2", ("U26", "1"), "FB", 0.0),
    ("R58", "2", ("U26", "8"), "FB", 0.0),
]
MOVING = {p[0] for p in PARTS}
for f in g["fps"]:
    if not f["has_court"] and f["ref"] == "REF**" and f["side"] == "F":
        f["court"] = [[[x - 1.3, y - 1.3], [x + 1.3, y - 1.3], [x + 1.3, y + 1.3], [x - 1.3, y + 1.3]] for x, y in (q["at"] for q in f["pads"])]
base = grow(~raster(g["outline"]), EDGE)
obst = {}
for side, other in (("F", "B"), ("B", "F")):
    o = base.copy()
    if side == "F":
        o |= raster([[[106.5, 85.0], [157.5, 85.0], [157.5, 93.25], [106.5, 93.25]]])
    o |= grow(raster([p for f in g["fps"] if f["side"] == side and f["ref"] not in MOVING for p in f["court"]]), GAP)
    tht = []
    for f in g["fps"]:
        if f["side"] == other:
            for p in f["pads"]:
                if p["drill"] > 0:
                    x, y = p["at"]
                    r = p["drill"] / 2 + 0.3
                    tht.append([[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r]])
    o |= grow(raster(tht), GAP)
    for a in g["areas"]:
        if a["no_fp"] and f"{side}.Cu" in a["layers"]:
            o |= raster(a["poly"])
    obst[side] = o


SH = json.load(open(sys.argv[3]))


out = []
for ref, pn, (tr, tp), sides, pen in PARTS:
    target = next(np.array(p["at"]) for p in fp[tr]["pads"] if p["n"] == tp)
    best = None
    for k, side in enumerate(sides):
        for cfgd in (c for c in SH[ref] if c["side"] == side):
            deg = cfgd["rot"]
            cp = [np.array(c) for c in cfgd["court"]]
            allp = np.concatenate(cp)
            mn, mx = allp.min(axis=0), allp.max(axis=0)
            shape = (int(math.ceil((mx[1] - mn[1]) / H)) + 1, int(math.ceil((mx[0] - mn[0]) / H)) + 1)
            mask = raster([c.tolist() for c in cp], off=tuple(mn), shape=shape)
            free = fftconvolve(obst[side].astype(np.float32), mask[::-1, ::-1].astype(np.float32), mode="valid") < 0.5
            jj, ii = np.nonzero(free)
            if not len(jj):
                continue
            ox, oy = X0 + ii * H - mn[0], Y0 + jj * H - mn[1]
            pp = np.array(cfgd["pads"][pn])
            cost = np.hypot(ox + pp[0] - target[0], oy + pp[1] - target[1]) + k * pen
            i = int(np.argmin(cost))
            if best is None or cost[i] < best[0]:
                best = (float(cost[i]), side, deg, float(ox[i]), float(oy[i]), [c + [ox[i], oy[i]] for c in cp])
    if best is None:
        print(f"{ref}: no free place")
        continue
    c, side, deg, x, y, placed = best
    obst[side] |= grow(raster([p.tolist() for p in placed]), GAP)
    print(f"{ref}: {side} ({x:.2f}, {y:.2f}) rot {deg}, pad {pn} {c - (pen if side != sides[0] else 0):.2f} mm from {tr}.{tp}")
    out.append({"ref": ref, "side": side, "rot": deg, "at": [round(x, 3), round(y, 3)]})
json.dump(out, open(sys.argv[2], "w"), indent=1)

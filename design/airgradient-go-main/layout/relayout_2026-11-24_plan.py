"""Scratch floorplan for re-layout C, two arrangements of the freed area. usage: ALT=1|2 python3 plan_c2.py geom.json moves.json

Rigid blocks on a raster of the top side, placed one after another (plan_c.py's rules: GAP 0.25 between courtyards,
EDGE 0.3, bottom THT pads, no-footprint rule areas, the holder's rim at y < 93.25; copper ignored). A block that
should stay unless it must give way is placed with the cost "distance from where it stands".
  ALT 1: charger to USB1; U26 into the charger's old place, above U4's SPI pins; the expander group, Q6 and the
         display's series resistors R63, R65 give way if they must.
  ALT 2: charger to USB1; the DC/DC block into the charger's old place (L2 >= 20 mm from the antenna edge x 106,
         >= 5 mm from Y1); U26 into the DC/DC block's old place.
"""
import json
import math
import os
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
ALT = os.environ.get("ALT", "1")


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


def turn(v, q):
    v = np.asarray(v, float)
    x, y = v[..., 0], v[..., 1]
    for _ in range(q % 4):
        x, y = -y, x                                   # a quarter turn clockwise on screen (y down)
    return np.stack([x, y], axis=-1)


def pad(ref, net=None, n=None):
    return next(np.array(p["at"]) for p in fp[ref]["pads"] if (net is None or p["net"] == net) and (n is None or p["n"] == n))


d = lambda a, b: np.linalg.norm(np.asarray(a) - np.asarray(b), axis=-1)
centre = lambda refs: np.mean([fp[r]["at"] for r in refs], axis=0)

G = {
    "charger": ["U5", "L1", "C2", "C3", "C4", "C6", "C8", "C11", "C22", "C30", "R4", "R18", "R19", "R21", "R34", "R10", "R15",
                "R16", "Q1", "Q2", "C20", "C23"],
    "dcdc": ["U19", "R32", "C66", "C28", "U8", "L2", "C38", "C36", "C37", "R22", "R24", "R29", "C25", "C67", "R35", "R46"],
    "memory": ["U26"],
    "expander": ["U17", "C63", "C70", "R60", "JP7", "R61", "R62"],
    "Q6": ["Q6"], "R63": ["R63"], "R65": ["R65"], "R66": ["R66"], "R67": ["R67"], "R64": ["R64"],
}
SEQ = ["charger", "dcdc", "memory", "expander", "Q6", "R63", "R65", "R66", "R67", "R64"]
MOVING = {r for k in SEQ for r in G[k]} | {"R58"}

for f in g["fps"]:
    if not f["has_court"] and f["ref"] == "REF**" and f["side"] == "F":
        f["court"] = [[[x - 1.3, y - 1.3], [x + 1.3, y - 1.3], [x + 1.3, y + 1.3], [x - 1.3, y + 1.3]] for x, y in (q["at"] for q in f["pads"])]
obst = grow(~raster(g["outline"]), EDGE)
obst |= raster([[[106.5, 85.0], [157.5, 85.0], [157.5, 93.25], [106.5, 93.25]]])
obst |= grow(raster([p for f in g["fps"] if f["side"] == "F" and f["ref"] not in MOVING for p in f["court"]]), GAP)
tht = []
for f in g["fps"]:
    if f["side"] == "B":
        for p in f["pads"]:
            if p["drill"] > 0:
                x, y = p["at"]
                r = p["drill"] / 2 + 0.3
                tht.append([[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r]])
obst |= grow(raster(tht), GAP)
for a in g["areas"]:
    if a["no_fp"] and "F.Cu" in a["layers"]:
        obst |= raster(a["poly"])
placed_at = {}          # ref -> function mapping an old point of that ref's block to its new place


def place(name, refs, cost, qs=(0, 1, 2, 3), reserve=None):
    global obst
    polys = [p for r in refs for p in fp[r]["court"] if isinstance(p, list)]
    pts = np.concatenate([np.array(p) for p in polys])
    c = np.array([(pts[:, 0].min() + pts[:, 0].max()) / 2, (pts[:, 1].min() + pts[:, 1].max()) / 2])
    best = None
    ob = obst | reserve if reserve is not None else obst
    for q in qs:
        rp = [turn(np.array(p) - c, q) for p in polys]
        allp = np.concatenate(rp)
        mn, mx = allp.min(axis=0), allp.max(axis=0)
        shape = (int(math.ceil((mx[1] - mn[1]) / H)) + 1, int(math.ceil((mx[0] - mn[0]) / H)) + 1)
        mask = raster([p.tolist() for p in rp], off=(mn[0], mn[1]), shape=shape)
        free = fftconvolve(ob.astype(np.float32), mask[::-1, ::-1].astype(np.float32), mode="valid") < 0.5
        jj, ii = np.nonzero(free)
        if not len(jj):
            continue
        dx, dy = X0 + ii * H - mn[0], Y0 + jj * H - mn[1]
        T = lambda p: turn(np.asarray(p, float) - c, q) + np.stack([dx, dy], -1)
        k = cost(T)
        i = int(np.argmin(k))
        if np.isfinite(k[i]) and (best is None or k[i] < best[0]):
            best = (float(k[i]), q, float(dx[i]), float(dy[i]), [p + np.array([dx[i], dy[i]]) for p in rp])
    if best is None:
        print(f"{name}: no free place")
        return None
    k, q, dx, dy, placed = best
    obst |= grow(raster([p.tolist() for p in placed]), GAP)
    allp = np.concatenate(placed)
    moved = d(turn(np.asarray(fp[refs[0]]["at"]) - c, q) + [dx, dy], fp[refs[0]]["at"])
    print(f"{name:9s}: turn {q * 90:3d} cw, hull ({allp[:, 0].min():.1f}, {allp[:, 1].min():.1f})-({allp[:, 0].max():.1f}, "
          f"{allp[:, 1].max():.1f}), {refs[0]} moved {moved:.1f} mm")
    for r in refs:
        placed_at[r] = (lambda c=c, q=q, t=np.array([dx, dy]): lambda p: turn(np.asarray(p, float) - c, q) + t)()
    return {"name": name, "refs": refs, "q": q, "centre": c.tolist(), "to": [dx, dy]}


new = lambda ref, p: placed_at[ref](p) if ref in placed_at else np.asarray(p, float)
stay = lambda refs: (lambda T: d(T(centre(refs)), centre(refs)))
SPI = {"2": pad("U4", n="19"), "5": pad("R64", "/NAND SCLK"), "3": pad("R66", "/NAND MOSI"), "7": pad("R67", "/NAND MISO")}
U4P = {"/MOSI": pad("U4", "/MOSI"), "/MISO": pad("U4", "/MISO"), "/SCLK": pad("U4", "/SCLK")}
u5 = lambda net: pad("U5", net)
F1_VBUS, Q3_PACK, CN1_5V = pad("F1", "VBUS"), pad("Q3", "Pack+"), pad("CN1", "+5V")
U19_SYS, U8_OUT, U4_3V3, L2_C, Y1_C = pad("U19", "SYS"), pad("U8", n="6"), pad("U4", n="3"), np.array(fp["L2"]["at"]), np.array(fp["Y1"]["at"])


def report(tag):
    T5 = lambda p: new("U5", p)
    print(f"  [{tag}] VBUS {d(T5(u5('VBUS')), F1_VBUS):.1f}  Pack+ {d(T5(u5('Pack+')), Q3_PACK):.1f}  "
          f"SYS U5-U19 {d(T5(u5('SYS')), new('U19', U19_SYS)):.1f}  +5V {d(T5(pad('Q1', '+5V')), CN1_5V):.1f}  "
          f"3V3 U8-U4.3 {d(new('U8', U8_OUT), U4_3V3):.1f}  U5 GND-NT1 {d(T5(pad('U5', 'GND')), fp['NT1']['at']):.1f}  "
          f"SPI U26 {sum(d(new('U26', pad('U26', n=n)), new(r, t)) for (n, t), r in zip(SPI.items(), ('U4', 'R64', 'R66', 'R67'))):.1f}  "
          f"L2 to x106 {new('L2', L2_C)[0] - 106:.1f}, to Y1 {d(new('L2', L2_C), Y1_C):.1f} mm (straight lines)")


report("now")
OLD_CHG = (116.5, 92.0, 134.0, 109.0)
chg_cost = lambda T: (d(T(u5("VBUS")), F1_VBUS) + d(T(u5("Pack+")), Q3_PACK) + d(T(u5("SYS")), new("U19", U19_SYS))
                      + 0.3 * d(T(pad("Q1", "+5V")), CN1_5V))
S12 = [p for p in fp["U16"]["court"] if isinstance(p, list)]
def off_s12(cost):            # SEN-05: no part of the charger over the S12 (bottom side), 2 mm margin
    s12 = grow(raster(S12), 2.0)
    def c(T):
        k = cost(T)
        for r in G["charger"]:
            xy = T(fp[r]["at"])
            ii = np.clip(((xy[..., 0] - X0) / H).astype(int), 0, NX - 1); jj = np.clip(((xy[..., 1] - Y0) / H).astype(int), 0, NY - 1)
            k = np.where(s12[jj, ii], np.inf, k)
        return k
    return c
def dcdc_cost(T):
    l2 = T(L2_C)
    bad = (l2[..., 0] - 106 < 20) | (d(l2, Y1_C) < 5)
    return np.where(bad, np.inf, d(T(U8_OUT), U4_3V3) + d(T(U19_SYS), new("U5", u5("SYS"))))
if ALT == "1":
    moves = [place("charger", G["charger"], chg_cost)]
    moves.append(place("dcdc", G["dcdc"], stay(G["dcdc"]), qs=(0,)))
elif ALT == "2":
    moves = [place("charger", G["charger"], chg_cost)]
    moves.append(place("dcdc", G["dcdc"], dcdc_cost))
else:                         # ALT 3: the DC/DC south first, then the charger off the S12
    moves = [place("dcdc", G["dcdc"], lambda T: np.where((T(L2_C)[..., 0] - 106 < 20) | (d(T(L2_C), Y1_C) < 5), np.inf,
                                                          d(T(U8_OUT), U4_3V3) + 3 * np.abs(T(centre(G["dcdc"]))[..., 1] - 125)))]
    moves.append(place("charger", G["charger"], off_s12(chg_cost)))
moves.append(place("memory", G["memory"], lambda T: sum(d(T(pad("U26", n=n)), t) for n, t in SPI.items())))
moves.append(place("expander", G["expander"], stay(G["expander"])))
moves.append(place("Q6", G["Q6"], stay(G["Q6"])))
for r, net in (("R63", "/SCLK"), ("R65", "/MOSI")):
    moves.append(place(r, G[r], lambda T, r=r, net=net: d(T(pad(r, net)), U4P[net]) + d(T(centre([r])), centre([r]))))
u26 = lambda n: new("U26", pad("U26", n=n))
for r, net, nn, n in (("R66", "/MOSI", "/NAND MOSI", "3"), ("R67", "/MISO", "/NAND MISO", "7"), ("R64", "/SCLK", "/NAND SCLK", "5")):
    moves.append(place(r, G[r], lambda T, r=r, net=net, nn=nn, n=n: 2 * d(T(pad(r, net)), U4P[net]) + d(T(pad(r, nn)), u26(n))))
report("after")
json.dump([m for m in moves if m], open(sys.argv[2], "w"), indent=1)

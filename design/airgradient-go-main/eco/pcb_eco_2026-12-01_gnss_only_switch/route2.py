"""One-net grid router (0.05 mm, 8 directions, turns of 45 degrees only, through vias) for S12_EN.
usage: route1.py obst.json NET START(x,y,L) GOALS(x,y;x,y) LAYERS(F,B,3) out.json"""
import sys, json, math, heapq, time
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation
d = json.load(open(sys.argv[1])); NET = sys.argv[2]
sx, sy, sL = sys.argv[3].split(','); sx, sy = float(sx), float(sy)
goals_raw = [g.split(',') for g in sys.argv[4].split(';')]
goals = [(float(g[0]), float(g[1])) for g in goals_raw]
goal_lay = [g[2] if len(g) > 2 else None for g in goals_raw]
LAYS = sys.argv[5].split(','); out = sys.argv[6]
G = 0.05; W = 0.15; C = 0.1; M = float(__import__("os").environ.get("MARGIN", "0.012")); VR, VH = 0.15, 0.075; HCLR, HH, EDGE = 0.2, 0.2, 0.2
COST = {"F": 1.0, "B": 1.0, "3": float(__import__("os").environ.get("L3", "1.25"))}
VIA_COST = float(__import__("os").environ.get("VIA", "1.5")); TURN = 0.25
x0, y0, x1, y1 = d["box"]; NX, NY = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
def raster(polys, lines=()):
    im = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(im)
    for p in polys:
        if len(p) >= 3: dr.polygon([((x - x0) / G, (y - y0) / G) for x, y in p], fill=1)
    for l in lines: dr.line([((x - x0) / G, (y - y0) / G) for x, y in l], fill=1, width=1)
    return np.array(im, dtype=bool)
def disk(r):
    n = int(math.ceil(r / G)); yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    return (xx * xx + yy * yy) * G * G <= r * r + 1e-9
t0 = time.time()
ALL = ["F", "1", "2", "3", "4", "B"]
cop = {L: raster([p for it in d["items"] if it["L"] == L and it["net"] != NET for p in it["p"]]) for L in ALL}
own = {L: raster([p for it in d["items"] if it["L"] == L and it["net"] == NET for p in it["p"]]) for L in ALL}
holes = raster([[(h["at"][0] + h["r"] * math.cos(a * math.pi / 8), h["at"][1] + h["r"] * math.sin(a * math.pi / 8)) for a in range(16)] for h in d["holes"] if h["net"] != NET])
hole_r = max([h["r"] for h in d["holes"]] + [0.15])
edge = raster([], d["edge"])
rule_t = {L: raster([r["pts"] for r in d["rules"] if r["no_tracks"] and L in r["layers"]]) for L in ALL}
rule_v = raster([r["pts"] for r in d["rules"] if r["no_vias"]])
trk_block = {}
for L in LAYS:
    trk_block[L] = binary_dilation(cop[L], disk(C + W / 2 + M)) | binary_dilation(holes, disk(HCLR + W / 2 + M)) | \
        binary_dilation(edge, disk(EDGE + W / 2 + M)) | rule_t[L]
anycop = np.zeros_like(edge)
for L in ALL: anycop |= cop[L]
via_block = binary_dilation(anycop, disk(C + VR + M)) | binary_dilation(anycop, disk(HCLR + VH + M)) | \
    binary_dilation(holes, disk(HH + VH + M)) | binary_dilation(holes, disk(HCLR + VR + M)) | \
    binary_dilation(edge, disk(EDGE + VR + M)) | rule_v
# own vias need 0.6 mm between them (hole to hole) - handled loosely by via cost
print("rasters", round(time.time() - t0, 1), "s", NX, NY)

from skimage.graph import MCP_Geometric
import os
CORR = float(os.environ.get("CORR", "0.8"))
planes = []
for i, L in enumerate(LAYS):
    c = np.where(trk_block[L] & ~own[L], np.inf, COST[L]).astype(np.float64)
    planes.append(c)
    if i < len(LAYS) - 1:
        planes.append(np.where(via_block & ~np.any([own[LL] for LL in LAYS], axis=0), np.inf, VIA_COST / G).astype(np.float64))
cost3 = np.stack(planes)
offs = [(0, a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)] + [(1, 0, 0), (-1, 0, 0)]
mcp = MCP_Geometric(cost3, offsets=offs, fully_connected=False)
gi0 = lambda x, y: (int(round((y - y0) / G)), int(round((x - x0) / G)))
s_yx = gi0(sx, sy); sP = 2 * LAYS.index(sL)
ends = [(2 * i, *gi0(*goals[k])) for k in range(len(goals)) for i in range(len(LAYS)) if goal_lay[k] in (None, LAYS[i])]
cum, tb = mcp.find_costs([(sP, *s_yx)], ends, find_all_ends=False)
bestend = min(ends, key=lambda e: cum[e])
if not np.isfinite(cum[bestend]): print("stage 1: no path"); sys.exit(1)
p1 = mcp.traceback(bestend)
corr = np.zeros((NY, NX), dtype=bool)
for (pl, yy, xx) in p1: corr[yy, xx] = True
corr = binary_dilation(corr, disk(CORR))
json.dump([[int(a), int(b), int(c)] for a, b, c in p1], open("stage1.json", "w"))
print("stage 1 path cells", len(p1), "planes used", sorted(set(p[0] for p in p1)), round(time.time() - t0, 1), "s")
gi = lambda x, y: (int(round((x - x0) / G)), int(round((y - y0) / G)))
gx = [gi(*g) for g in goals]
LI = {L: i for i, L in enumerate(LAYS)}
DX = [1, 1, 0, -1, -1, -1, 0, 1]; DY = [0, 1, 1, 1, 0, -1, -1, -1]
STEPLEN = [1, math.sqrt(2)] * 4
NL = len(LAYS)
best = np.full((NL, NY, NX, 9), np.inf, dtype=np.float32)
par = {}
def h(x, y):
    return min(math.hypot(x - a, y - b) for a, b in gx) * G
start = gi(sx, sy) + (LI[sL], 8)
best[start[2], start[1], start[0], 8] = 0
pq = [(h(start[0], start[1]), 0.0, start)]
goalset = {(gx[i][0], gx[i][1], goal_lay[i]) for i in range(len(gx))}; found = None; n = 0
while pq:
    f, g, (x, y, l, dd) = heapq.heappop(pq)
    if g > best[l, y, x, dd] + 1e-4: continue
    n += 1
    if (x, y, None) in goalset or (x, y, LAYS[l]) in goalset: found = (x, y, l, dd); break
    L = LAYS[l]
    dirs = range(8) if dd == 8 else (dd, (dd + 1) % 8, (dd + 7) % 8)
    for nd in dirs:
        nx_, ny_ = x + DX[nd], y + DY[nd]
        if not (0 <= nx_ < NX and 0 <= ny_ < NY): continue
        if not corr[ny_, nx_]: continue
        if trk_block[L][ny_, nx_] and not own[L][ny_, nx_]: continue
        ng = g + STEPLEN[nd] * G * COST[L] + (TURN if (dd != 8 and nd != dd) else 0)
        if ng < best[l, ny_, nx_, nd] - 1e-4:
            best[l, ny_, nx_, nd] = ng; par[(nx_, ny_, l, nd)] = (x, y, l, dd)
            heapq.heappush(pq, (ng + h(nx_, ny_), ng, (nx_, ny_, l, nd)))
    if not via_block[y, x] or any(own[LL][y, x] for LL in LAYS):
        for nl in range(NL):
            if nl == l: continue
            if trk_block[LAYS[nl]][y, x] and not own[LAYS[nl]][y, x]: continue
            ng = g + VIA_COST
            if ng < best[nl, y, x, 8] - 1e-4:
                best[nl, y, x, 8] = ng; par[(x, y, nl, 8)] = (x, y, l, dd)
                heapq.heappush(pq, (ng + h(x, y), ng, (x, y, nl, 8)))
print("expanded", n, "found", found is not None, round(time.time() - t0, 1), "s")
if not found:
    bx = min(((x, y, l) for (x, y, l, dd) in par), key=lambda k: h(k[0], k[1]))
    print("closest reached", round(x0 + bx[0] * G, 3), round(y0 + bx[1] * G, 3), LAYS[bx[2]], "dist", round(h(bx[0], bx[1]), 2))
    sys.exit(1)
path = [found]
while path[-1] in par: path.append(par[path[-1]])
path.reverse()
pts = [(round(x0 + p[0] * G, 4), round(y0 + p[1] * G, 4), LAYS[p[2]]) for p in path]
# compress: keep points where layer or direction changes
keep = [pts[0]]
for i in range(1, len(pts) - 1):
    a, b, c = pts[i - 1], pts[i], pts[i + 1]
    if a[2] != b[2] or b[2] != c[2]: keep.append(b); continue
    if (round(b[0] - a[0], 4), round(b[1] - a[1], 4)) != (round(c[0] - b[0], 4), round(c[1] - b[1], 4)): keep.append(b)
keep.append(pts[-1])
json.dump({"pts": keep}, open(out, "w"))
L_by = {}
for a, b in zip(pts, pts[1:]):
    if a[2] == b[2]: L_by[a[2]] = L_by.get(a[2], 0) + math.hypot(b[0] - a[0], b[1] - a[1])
print("length", {k: round(v, 1) for k, v in L_by.items()}, "vias", sum(1 for a, b in zip(pts, pts[1:]) if a[2] != b[2]))
for p in keep: print(" ", p)

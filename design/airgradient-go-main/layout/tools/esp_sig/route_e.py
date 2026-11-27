"""Grid router with In2 (esp_sig copy of charger_sig/route_v.py: In2 at cost L2, via cost VIA_COST; copy of ../epaper_router/route.py without its skip of U5.12/U5.13; via size from the obst JSON).
usage: python3 route.py obst.json paths.json [NET ...]"""
import sys, json, math, heapq, time
import numpy as np
from PIL import Image, ImageDraw

d = json.load(open(sys.argv[1])); outp = sys.argv[2]
only = sys.argv[3:]
P = d["params"]; W, VIA = P["W"], P["VIA"]
G = 0.05
x0, y0, x1, y1 = d["box"]; x0 -= 0.5; y0 -= 0.5; x1 += 0.5; y1 += 0.5
NX, NY = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
LAY = ["F", "2", "3", "B"]
VIA_COST, TURN, L3 = float(__import__("os").environ.get("VIA_COST", "30")), 0.4, 1.05
L2 = float(__import__("os").environ.get("L2", "1.5"))       # In2 (the +3.3V plane) dearer: short hops only


def raster(polys):
    im = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(im)
    for p in polys:
        if len(p) >= 3:
            dr.polygon([((x - x0) / G, (y - y0) / G) for x, y in p], fill=1)
    return np.array(im, dtype=bool)


t0 = time.time()
NETS = list(d["islands"].keys())
trk = {L: raster(d["obst"]["trk"].get(L, {}).get("_base", []) + d["obst"]["trk"].get(L, {}).get("_rule", [])) for L in LAY}
for L in LAY:                              # other nets' own trk bucket names: any non-target net already in _base
    pass
viab = np.zeros((NY, NX), bool)
for L, byn in d["obst"]["via"].items():
    viab |= raster(byn.get("_base", []) + byn.get("_rule", []))
ntrk = {n: {L: raster(d["obst"]["trk"].get(L, {}).get(n, [])) for L in LAY} for n in NETS}
nvia = {}
for n in NETS:
    a = np.zeros((NY, NX), bool)
    for L, byn in d["obst"]["via"].items():
        a |= raster(byn.get(n, []))
    nvia[n] = a
allow_t = raster(d["allow"]["trk"]); allow_v = raster(d["allow"]["via"])
print("rasters %dx%d in %.1fs" % (NX, NY, time.time() - t0))

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def isl_cells(e):
    return {L: raster(e["layers"].get(L, [])) for L in LAY}


def stamp(mask, segs, vias, rt, rv):
    im = Image.fromarray(mask.astype(np.uint8) * 255).convert("L"); dr = ImageDraw.Draw(im)
    for (ax, ay), (bx, by) in segs:
        A = ((ax - x0) / G, (ay - y0) / G); B = ((bx - x0) / G, (by - y0) / G)
        r = rt / G + 0.5
        L_ = math.hypot(B[0] - A[0], B[1] - A[1])
        if L_ > 1e-9:
            nx_, ny_ = -(B[1] - A[1]) / L_ * r, (B[0] - A[0]) / L_ * r
            dr.polygon([(A[0] + nx_, A[1] + ny_), (B[0] + nx_, B[1] + ny_), (B[0] - nx_, B[1] - ny_), (A[0] - nx_, A[1] - ny_)], fill=255)
        for X, Y in (A, B):
            dr.ellipse([X - r, Y - r, X + r, Y + r], fill=255)
    for (vx, vy) in vias:
        X, Y = (vx - x0) / G, (vy - y0) / G; r = rv / G + 0.5
        dr.ellipse([X - r, Y - r, X + r, Y + r], fill=255)
    return np.array(im) > 0


def route(net, A, B, margin=6.0):
    """A, B: island cell masks per layer. Returns (points, layers) or None."""
    ys, xs = [], []
    for M in list(A.values()) + list(B.values()):
        yy, xx = np.nonzero(M); ys += [yy.min(), yy.max()] if len(yy) else []; xs += [xx.min(), xx.max()] if len(xx) else []
    m = int(margin / G)
    wx0, wx1 = max(0, min(xs) - m), min(NX - 1, max(xs) + m); wy0, wy1 = max(0, min(ys) - m), min(NY - 1, max(ys) + m)
    sl = (slice(wy0, wy1 + 1), slice(wx0, wx1 + 1))
    blk = {}
    other_v = viab.copy()
    for L in LAY:
        b_ = trk[L].copy()
        for n in NETS:
            if n != net:
                b_ |= ntrk[n][L]
        blk[L] = (b_ | ~allow_t)[sl]
    for n in NETS:
        if n != net:
            other_v |= nvia[n]
    vblk = (other_v | ~allow_v)[sl]
    h, w = wy1 - wy0 + 1, wx1 - wx0 + 1
    src = {L: A[L][sl] for L in LAY}; dst = {L: B[L][sl] for L in LAY}
    for L in LAY:                            # own copper is never an obstacle
        blk[L] = blk[L] & ~(src[L] | dst[L])
    ty, tx = [], []
    for L in LAY:
        yy, xx = np.nonzero(dst[L]); ty += list(yy); tx += list(xx)
    if not ty:
        return None
    tminx, tmaxx, tminy, tmaxy = min(tx), max(tx), min(ty), max(ty)

    def hcost(y, x):
        dx = max(tminx - x, 0, x - tmaxx); dy = max(tminy - y, 0, y - tmaxy)
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)
    g = {}; prev = {}; pq = []
    for li, L in enumerate(LAY):
        yy, xx = np.nonzero(src[L] & ~blk[L])
        for y, x in zip(yy, xx):
            s = (li, y, x, 8); g[s] = 0.0; heapq.heappush(pq, (hcost(y, x), 0.0, s))
    goal = None; n_exp = 0
    while pq:
        f, gc, s = heapq.heappop(pq)
        if gc > g.get(s, 1e18) + 1e-9:
            continue
        li, y, x, dr = s
        if dst[LAY[li]][y, x] and gc > 0:
            goal = s; break
        n_exp += 1
        if n_exp > 25_000_000:
            break
        mult = L3 if LAY[li] == "3" else (L2 if LAY[li] == "2" else 1.0)
        for nd in (range(8) if dr == 8 else (dr, (dr + 1) % 8, (dr - 1) % 8)):
            dx, dy = DIRS[nd]; nx, ny = x + dx, y + dy
            if not (0 <= nx < w and 0 <= ny < h) or blk[LAY[li]][ny, nx]:
                continue
            if dx and dy and (blk[LAY[li]][y, nx] and blk[LAY[li]][ny, x]):
                continue
            c = gc + (1.4142 if dx and dy else 1.0) * mult + (TURN if dr != 8 and nd != dr else 0.0)
            t = (li, ny, nx, nd)
            if c < g.get(t, 1e18) - 1e-9:
                g[t] = c; prev[t] = s; heapq.heappush(pq, (c + hcost(ny, nx), c, t))
        if dr != 8 or gc == 0:
            if not vblk[y, x]:
                for lj in range(len(LAY)):
                    if lj == li or blk[LAY[lj]][y, x]:
                        continue
                    t = (lj, y, x, 8); c = gc + VIA_COST
                    if c < g.get(t, 1e18) - 1e-9:
                        g[t] = c; prev[t] = s; heapq.heappush(pq, (c + hcost(y, x), c, t))
    if goal is None:
        return None
    path = []; s = goal
    while s in prev:
        path.append(s); s = prev[s]
    path.append(s); path.reverse()
    pts = [(LAY[li], x0 + (x + wx0) * G, y0 + (y + wy0) * G) for li, y, x, _ in path]
    return pts, n_exp


def to_items(pts):
    segs, vias = [], []
    cur = [pts[0]]
    for p in pts[1:]:
        if p[0] != cur[-1][0]:
            vias.append((round(p[1], 3), round(p[2], 3)))
            if len(cur) > 1: segs.append(cur)
            cur = [p]
        else:
            cur.append(p)
    if len(cur) > 1: segs.append(cur)
    out = []
    for run in segs:                        # merge collinear steps
        L = run[0][0]; pl = [run[0]]
        for i in range(1, len(run) - 1):
            a, b_, c = pl[-1], run[i], run[i + 1]
            d1 = (round((b_[1] - a[1]) / G), round((b_[2] - a[2]) / G)); d2 = (round((c[1] - b_[1]) / G), round((c[2] - b_[2]) / G))
            n1 = (np.sign(d1[0]), np.sign(d1[1])); n2 = (np.sign(d2[0]), np.sign(d2[1]))
            if n1 != n2:
                pl.append(b_)
        pl.append(run[-1])
        for a, b_ in zip(pl, pl[1:]):
            out.append({"layer": L, "a": [round(a[1], 3), round(a[2], 3)], "b": [round(b_[1], 3), round(b_[2], 3)]})
    return out, vias


def isl_dist(e1, e2):
    p1 = [p for ps in e1["layers"].values() for poly in ps for p in poly]
    p2 = [p for ps in e2["layers"].values() for poly in ps for p in poly]
    a = np.array(p1); b_ = np.array(p2)
    if len(a) > 400: a = a[:: len(a) // 400 + 1]
    if len(b_) > 400: b_ = b_[:: len(b_) // 400 + 1]
    return float(np.min(np.hypot(a[:, None, 0] - b_[None, :, 0], a[:, None, 1] - b_[None, :, 1])))


# gaps: per net a minimum spanning tree over its islands
gaps = []
for net in NETS:
    if only and net not in only: continue
    isl = d["islands"][net]
    if len(isl) < 2: continue
    inT = {0}; rest = set(range(1, len(isl)))
    D = {(i, k): isl_dist(isl[i], isl[k]) for i in range(len(isl)) for k in range(len(isl)) if i < k}
    dd = lambda i, k: D[(min(i, k), max(i, k))]
    while rest:
        i, k = min(((i, k) for i in inT for k in rest), key=lambda ik: dd(*ik))
        gaps.append((dd(i, k), net, i, k)); inT.add(k); rest.discard(k)
gaps.sort()
if only: gaps.sort(key=lambda g: (only.index(g[1]), g[0]))
res = []
merged = {}                                 # (net, island) -> union-find root, so later gaps of a net can use earlier paths
cells = {(net, i): isl_cells(d["islands"][net][i]) for _, net, i, k in gaps for i in (i, k)}
for dist, net, i, k in gaps:
    t1 = time.time()
    A, B = cells[(net, i)], cells[(net, k)]
    r = route(net, A, B, margin=float(__import__("os").environ.get("MARGIN", max(4.0, min(20.0, dist / 2 + 6)))))
    if r is None:
        print("FAIL %-18s %s -> %s (%.1f mm)" % (net, d["islands"][net][i]["desc"][:3], d["islands"][net][k]["desc"][:3], dist)); continue
    pts, ne = r
    segs, vias = to_items(pts)
    L_mm = sum(math.dist(s["a"], s["b"]) for s in segs)
    print("ok   %-18s %5.1f mm gap -> %5.1f mm, %d vias, %d expansions, %.1fs" % (net, dist, L_mm, len(vias), ne, time.time() - t1))
    res.append({"net": net, "segs": segs, "vias": vias})
    # the new copper: obstacle for the other nets, and part of both islands for this net
    for L in LAY:
        ls = [((s["a"][0], s["a"][1]), (s["b"][0], s["b"][1])) for s in segs if s["layer"] == L]
        ntrk[net][L] = stamp(ntrk[net][L], ls, vias, P["TRK"] + W / 2, P["TRK"] + VIA / 2)
        own = stamp(np.zeros((NY, NX), bool), ls, vias, W / 2, VIA / 2)
        u = A[L] | B[L] | own
        A[L] = u; B[L] = u
    nvia[net] = stamp(nvia[net], [((s["a"][0], s["a"][1]), (s["b"][0], s["b"][1])) for s in segs], vias, P["VIAI"] + W / 2, P["VIAI"] + VIA / 2)
    for key, c in cells.items():             # islands of this net now joined share one mask
        if key[0] == net and (c is cells[(net, i)] or c is cells[(net, k)]):
            pass
    cells[(net, k)] = A; cells[(net, i)] = A
    for key in list(cells):
        if key[0] == net and key not in ((net, i), (net, k)):
            c = cells[key]
            if any((c[L] & A[L]).any() for L in LAY):
                for L in LAY: A[L] |= c[L]
                cells[key] = A
json.dump(res, open(outp, "w"), indent=0)
print("done: %d of %d gaps" % (len(res), len(gaps)))

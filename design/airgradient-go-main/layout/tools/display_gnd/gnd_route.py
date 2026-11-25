"""Grid router for the power rails (after tools/spi_i2c_router/route.py): F.Cu, In3, B.Cu, 45-degree turns, through vias.
- +3.3V and VDD_SW: every island not on the main piece of its plane routes to the nearest place where it joins it:
  a via landing in the main piece's fill (In2 for +3.3V, In3 for VDD_SW), or copper already joined to it.
- the jumper nodes (VDD_*): islands joined by a minimum spanning tree, as route.py does.
usage: python3 rails_route.py obst.json paths.json [NET ...]"""
import sys, json, math, heapq, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

d = json.load(open(sys.argv[1])); outp = sys.argv[2]
only = sys.argv[3:]
P = d["params"]; W, VIA = P["W"], P["VIA"]
import os
G = float(os.environ.get("G", 0.05))
x0, y0, x1, y1 = d["box"]; x0 -= 0.5; y0 -= 0.5; x1 += 0.5; y1 += 0.5
NX, NY = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
LAY = ["F", "3", "B"]
VIA_COST, TURN, L3 = 30.0, 0.4, 1.05
PLANE_NETS = ("+3.3V", "VDD_SW", "GND")


def raster(polys):
    im = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(im)
    for p in polys:
        if len(p) >= 3:
            dr.polygon([((x - x0) / G, (y - y0) / G) for x, y in p], fill=1)
    return np.array(im, dtype=bool)


t0 = time.time()
NETS = list(d["islands"].keys())
trk = {L: raster(d["obst"]["trk"].get(L, {}).get("_base", []) + d["obst"]["trk"].get(L, {}).get("_rule", [])) for L in LAY}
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
padm = {n: raster(d["pads"].get(n, {}).get("F", []) + d["pads"].get(n, {}).get("B", [])) for n in NETS}
print("rasters %dx%d in %.1fs" % (NX, NY, time.time() - t0))
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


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


def window(masks, margin):
    ys, xs = [], []
    for M in masks:
        yy, xx = np.nonzero(M)
        if len(yy):
            ys += [yy.min(), yy.max()]; xs += [xx.min(), xx.max()]
    m = int(margin / G)
    return max(0, min(xs) - m), min(NX - 1, max(xs) + m), max(0, min(ys) - m), min(NY - 1, max(ys) + m)


def search(net, src, dst_l, dst_v, win):
    """A* from src (per-layer masks) to dst_l (per-layer masks: reached on that layer) or dst_v (a via there joins).
    Returns (points, end_via) or None."""
    wx0, wx1, wy0, wy1 = win
    sl = (slice(wy0, wy1 + 1), slice(wx0, wx1 + 1))
    blk = {}; other_v = viab.copy()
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
    S = {L: src[L][sl] for L in LAY}; DL = {L: dst_l[L][sl] & ~S[L] for L in LAY}
    # no via in or touching any pad of this net (no via-in-pad on passives): keep the via's whole ring off them
    k = int(VIA / 2 / G) * 2 + 3
    near = np.array(Image.fromarray((padm[net][sl].astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(k))) > 0
    vblk = vblk | near
    DV = dst_v[sl] & ~vblk
    for L in LAY:
        blk[L] = blk[L] & ~(S[L] | DL[L])
    ty, tx = [], []
    for M in list(DL.values()) + [DV]:
        yy, xx = np.nonzero(M); ty += list(yy); tx += list(xx)
    if not ty:
        return None
    tminx, tmaxx, tminy, tmaxy = min(tx), max(tx), min(ty), max(ty)

    def hcost(y, x):
        dx = max(tminx - x, 0, x - tmaxx); dy = max(tminy - y, 0, y - tmaxy)
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)
    g = {}; prev = {}; pq = []
    for li, L in enumerate(LAY):
        yy, xx = np.nonzero(S[L] & ~blk[L])
        for y, x in zip(yy, xx):
            s = (li, y, x, 8); g[s] = 0.0; heapq.heappush(pq, (hcost(y, x), 0.0, s))
    goal = None; end_via = False; n_exp = 0
    while pq:
        f, gc, s = heapq.heappop(pq)
        if gc > g.get(s, 1e18) + 1e-9:
            continue
        li, y, x, dr = s
        if DL[LAY[li]][y, x] and gc > 0:
            goal = s; break
        if DV[y, x] and (dr == 8 or True):
            goal = s; end_via = True; break
        n_exp += 1
        if n_exp > 15_000_000:
            break
        mult = L3 if LAY[li] == "3" else 1.0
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
        if not vblk[y, x]:
            for lj in range(3):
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
    return [(LAY[li], x0 + (x + wx0) * G, y0 + (y + wy0) * G) for li, y, x, _ in path], end_via


def to_items(pts, end_via):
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
    if end_via:
        vias.append((round(pts[-1][1], 3), round(pts[-1][2], 3)))
    out = []
    for run in segs:
        L = run[0][0]; pl = [run[0]]
        for i in range(1, len(run) - 1):
            a, b_, c = pl[-1], run[i], run[i + 1]
            d1 = (round((b_[1] - a[1]) / G), round((b_[2] - a[2]) / G)); d2 = (round((c[1] - b_[1]) / G), round((c[2] - b_[2]) / G))
            if (np.sign(d1[0]), np.sign(d1[1])) != (np.sign(d2[0]), np.sign(d2[1])):
                pl.append(b_)
        pl.append(run[-1])
        for a, b_ in zip(pl, pl[1:]):
            out.append({"layer": L, "a": [round(a[1], 3), round(a[2], 3)], "b": [round(b_[1], 3), round(b_[2], 3)]})
    return out, vias


def cells(e):
    return {L: raster(e["layers"].get(L, [])) for L in LAY}


def commit(net, segs, vias, joined):
    """New copper: an obstacle for the other nets, and part of 'joined' (per-layer masks) for this net."""
    for L in LAY:
        ls = [((s["a"][0], s["a"][1]), (s["b"][0], s["b"][1])) for s in segs if s["layer"] == L]
        ntrk[net][L] = stamp(ntrk[net][L], ls, vias, P["TRK"] + W / 2, P["TRK"] + VIA / 2)
        joined[L] |= stamp(np.zeros((NY, NX), bool), ls, vias, W / 2, VIA / 2)
    allsegs = [((s["a"][0], s["a"][1]), (s["b"][0], s["b"][1])) for s in segs]
    nvia[net] = stamp(nvia[net], allsegs, vias, P["VIAI"] + W / 2, P["VIAI"] + VIA / 2)


res = []
def run(net, src_e, src, dst_l, dst_v, label, joined):
    t1 = time.time()
    for margin in (3.0, 6.0, 12.0, 25.0):
        win = window(list(src.values()) + [np.zeros((1, 1), bool)] if False else list(src.values()), margin)
        r = search(net, src, dst_l, dst_v, win)
        if r:
            break
    if not r:
        print("FAIL %-8s %s" % (net, label)); return False
    pts, ev = r
    segs, vias = to_items(pts, ev)
    L_mm = sum(math.dist(s["a"], s["b"]) for s in segs)
    print("ok   %-8s %-34s %5.1f mm, %d vias%s, %.1fs" % (net, label[:34], L_mm, len(vias), " (ends in a plane via)" if ev else "", time.time() - t1))
    res.append({"net": net, "segs": segs, "vias": vias, "end_via": ev})
    commit(net, segs, vias, joined)
    for L in LAY:
        joined[L] |= src[L]
    return True


order = [n for n in NETS if n not in PLANE_NETS] + list(PLANE_NETS)
if only:
    order = [n for n in order if n in only]
for net in order:
    isl = d["islands"][net]
    if net in PLANE_NETS:
        planes = [e for e in isl if e["plane"]]
        main = max(planes, key=lambda e: e["area"])
        joined = cells(main)                               # copper joined to the main piece, per routing layer
        dst_v = raster(main["fill_via"])
        rest = [e for e in isl if e is not main]
        # nearest first: each one joined becomes a target for the next
        cen = lambda e: np.mean([p for ps in e["layers"].values() for poly in ps for p in poly] or [[0, 0]], axis=0)
        rest.sort(key=lambda e: 0 if not e["plane"] else 1)
        for e in rest:
            src = cells(e)
            if not any(m.any() for m in src.values()):
                print("skip %-8s island with no routing-layer copper %s" % (net, e["desc"][:3])); continue
            run(net, e, src, joined, dst_v, ",".join(e["desc"][:3]) or "plane piece %.0f mm2" % e["area"], joined)
    else:
        if len(isl) < 2:
            continue
        cs = [cells(e) for e in isl]
        joined = cs[0]
        left = list(range(1, len(isl)))
        while left:
            # next: the island nearest to the joined copper (by bounding boxes)
            def gap(i):
                a = np.argwhere(np.any([joined[L] for L in LAY], axis=0)); b_ = np.argwhere(np.any([cs[i][L] for L in LAY], axis=0))
                if len(a) > 300: a = a[:: len(a) // 300 + 1]
                if len(b_) > 300: b_ = b_[:: len(b_) // 300 + 1]
                return float(np.min(np.hypot(a[:, None, 0] - b_[None, :, 0], a[:, None, 1] - b_[None, :, 1])))
            i = min(left, key=gap); left.remove(i)
            run(net, isl[i], cs[i], joined, np.zeros((NY, NX), bool), ",".join(isl[i]["desc"][:3]), joined)
json.dump(res, open(outp, "w"), indent=0)
print("done: %d paths" % len(res))

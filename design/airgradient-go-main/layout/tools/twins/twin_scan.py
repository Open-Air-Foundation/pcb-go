"""Same-net copper close in space but far along the copper: two tracks of one net on one layer whose edges come within
GAP mm while the copper path between those two points is > K x straight + ADD mm. That is one net routed twice side by
side (a fork whose branches run together, as SDA at U4.6 was). Zones and planes count as copper: a via, pad or track end
inside a same-net zone fill joins it. usage: KPY twin_scan.py BOARD [GAP] [K] [ADD]"""
import sys, math, heapq
import pcbnew
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1])
GAP = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
K = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
ADD = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
mm = lambda v: v / 1e6
tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
vias = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
pads = list(b.GetPads())
zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()]
bynet = defaultdict(lambda: {"t": [], "v": [], "p": [], "z": []})
for t in tracks: bynet[t.GetNetname()]["t"].append(t)
for v in vias: bynet[v.GetNetname()]["v"].append(v)
for p in pads: bynet[p.GetNetname()]["p"].append(p)
for z in zones: bynet[z.GetNetname()]["z"].append(z)

def segdist(p1, p2, q1, q2):
    def pt_seg(p, a, c):
        dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
        u = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        x, y = a[0] + u * dx, a[1] + u * dy
        return math.hypot(p[0] - x, p[1] - y), (x, y), u
    best = None
    # sample both segments finely (robust, short segments)
    n1 = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 0.05) + 1)
    for i in range(n1 + 1):
        s = i / n1; p = (p1[0] + s * (p2[0] - p1[0]), p1[1] + s * (p2[1] - p1[1]))
        d, q, u = pt_seg(p, q1, q2)
        if best is None or d < best[0]: best = (d, s, u)
    return best

findings = []
for net, D in bynet.items():
    if net == "" or len(D["t"]) < 2: continue
    # nodes: ("e", track idx, 0/1) track ends; vias; pads; zone-layer
    adj = defaultdict(list)
    def link(a, c, w):
        adj[a].append((c, w)); adj[c].append((a, w))
    T = D["t"]
    E = {}
    for i, t in enumerate(T):
        for k, e in enumerate((t.GetStart(), t.GetEnd())):
            E[(i, k)] = e
        link(("e", i, 0), ("e", i, 1), mm(t.GetLength()))
    zl = []
    for z in D["z"]:
        for L in z.GetLayerSet().Seq():
            if z.HasFilledPolysForLayer(L):
                zl.append((z, L, z.GetFilledPolysList(L)))
    for (i, k), e in E.items():
        t = T[i]; L = t.GetLayer(); me = ("e", i, k)
        for v in D["v"]:
            if v.HitTest(e): link(me, ("v", v.m_Uuid.AsString()), 0)
        for p in D["p"]:
            if p.IsOnLayer(L) and p.HitTest(e): link(me, ("p", p.m_Uuid.AsString()), 0)
        for j, r in enumerate(T):
            if j == i or r.GetLayer() != L: continue
            for kk in (0, 1):
                if (E[(j, kk)] - e).EuclideanNorm() < 2000: link(me, ("e", j, kk), 0)
            # T junction on r's body
            if r.HitTest(e, 1000) and (E[(j, 0)] - e).EuclideanNorm() >= 2000 and (E[(j, 1)] - e).EuclideanNorm() >= 2000:
                link(me, ("e", j, 0), mm((E[(j, 0)] - e).EuclideanNorm())); link(me, ("e", j, 1), mm((E[(j, 1)] - e).EuclideanNorm()))
        for zi, (z, ZL, poly) in enumerate(zl):
            if ZL == L and poly.Contains(e): link(me, ("z", zi), 0)
    for v in D["v"]:
        for zi, (z, ZL, poly) in enumerate(zl):
            if poly.Contains(v.GetPosition()): link(("v", v.m_Uuid.AsString()), ("z", zi), 0)
    for p in D["p"]:
        for zi, (z, ZL, poly) in enumerate(zl):
            if p.IsOnLayer(ZL) and poly.Contains(p.GetPosition()): link(("p", p.m_Uuid.AsString()), ("z", zi), 0)
    def dij(src):
        dist = {src: 0}; h = [(0, src)]
        while h:
            d, u = heapq.heappop(h)
            if d > dist.get(u, 1e18): continue
            if d > 60: break
            for w, c in adj[u]:
                nd = d + c
                if nd < dist.get(w, 1e18): dist[w] = nd; heapq.heappush(h, (nd, w))
        return dist
    cache = {}
    def cd(a, c):
        if a not in cache: cache[a] = dij(a)
        return cache[a].get(c, 1e9)
    for i in range(len(T)):
        t = T[i]; p1 = (mm(t.GetStart().x), mm(t.GetStart().y)); p2 = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        bb1 = (min(p1[0], p2[0]), max(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[1], p2[1]))
        for j in range(i + 1, len(T)):
            r = T[j]
            if r.GetLayer() != t.GetLayer(): continue
            q1 = (mm(r.GetStart().x), mm(r.GetStart().y)); q2 = (mm(r.GetEnd().x), mm(r.GetEnd().y))
            hw = (mm(t.GetWidth()) + mm(r.GetWidth())) / 2
            if min(q1[0], q2[0]) > bb1[1] + GAP + hw or max(q1[0], q2[0]) < bb1[0] - GAP - hw: continue
            if min(q1[1], q2[1]) > bb1[3] + GAP + hw or max(q1[1], q2[1]) < bb1[2] - GAP - hw: continue
            d, s, u = segdist(p1, p2, q1, q2)
            gap = d - hw
            if gap > GAP or d < 0.01: continue
            lt, lr = mm(t.GetLength()), mm(r.GetLength())
            best = 1e9
            for k, dk in ((0, s * lt), (1, (1 - s) * lt)):
                for kk, dkk in ((0, u * lr), (1, (1 - u) * lr)):
                    best = min(best, dk + cd(("e", i, k), ("e", j, kk)) + dkk)
            if best > K * d + ADD:
                x = p1[0] + s * (p2[0] - p1[0]); y = p1[1] + s * (p2[1] - p1[1])
                findings.append((net, b.GetLayerName(t.GetLayer()), round(x, 2), round(y, 2), round(gap, 3), round(best, 2), t, r))
def st(t):
    g = t.GetParentGroup().GetName() if t.GetParentGroup() else "-"
    return "(%.3f,%.3f)-(%.3f,%.3f) w%.2f [%s]" % (mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()), g)
print("TWINS: %d pairs (edge gap <= %.2f mm, copper path > %.1f x straight + %.1f mm)" % (len(findings), GAP, K, ADD))
for f in sorted(findings, key=lambda f: (f[0], f[1], f[2], f[3])):
    print("  %-16s %-5s at (%.2f,%.2f) gap %.3f copper %.2f mm\n      %s\n      %s" % (f[0], f[1], f[2], f[3], f[4], f[5], st(f[6]), st(f[7])))

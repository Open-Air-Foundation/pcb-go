"""Clearance of chosen items to every other-net item: copper gap per copper layer, hole to copper, hole to hole.
Items: vias at the given places and the tracks of NET inside the box. usage: KPY local_clear.py BOARD NET x0,y0,x1,y1 VX,VY [VX,VY..]"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); NET = sys.argv[2]; x0, y0, x1, y1 = map(float, sys.argv[3].split(","))
mm = lambda v: v / 1e6
cu = list(b.GetEnabledLayers().CuStack())
def segseg(a, c, p, q):
    def ps(P, A, C):
        dx, dy = C[0] - A[0], C[1] - A[1]; L2 = dx * dx + dy * dy
        u = 0 if L2 == 0 else max(0, min(1, ((P[0] - A[0]) * dx + (P[1] - A[1]) * dy) / L2))
        return math.hypot(P[0] - A[0] - u * dx, P[1] - A[1] - u * dy)
    return min(ps(a, p, q), ps(c, p, q), ps(p, a, c), ps(q, a, c))
def geo(t):
    if t.GetClass() == "PCB_VIA":
        p = (mm(t.GetPosition().x), mm(t.GetPosition().y)); return ("v", p, p, mm(t.GetWidth(pcbnew.F_Cu)) / 2, mm(t.GetDrillValue()) / 2)
    return ("t", (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth()) / 2, 0)
mine = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        for s in sys.argv[4:]:
            vx, vy = map(float, s.split(","))
            if abs(mm(t.GetPosition().x) - vx) < 0.002 and abs(mm(t.GetPosition().y) - vy) < 0.002: mine.append(t)
    elif t.GetClass() == "PCB_TRACK" and t.GetNetname() == NET:
        a, c = t.GetStart(), t.GetEnd()
        if x0 <= mm(a.x) <= x1 and y0 <= mm(a.y) <= y1 and x0 <= mm(c.x) <= x1 and y0 <= mm(c.y) <= y1: mine.append(t)
others = [t for t in b.GetTracks() if t.GetClass() in ("PCB_VIA", "PCB_TRACK")]
pads = list(b.GetPads())
for m in mine:
    k, A, C, r, h = geo(m); n = m.GetNetname()
    best = {}
    def note(kind, gap, what):
        if kind not in best or gap < best[kind][0]: best[kind] = (gap, what)
    for o in others:
        if o is m or o.GetNetname() == n: continue
        ko, P, Q, ro, ho = geo(o)
        d = segseg(A, C, P, Q)
        if d > 2: continue
        layers_m = cu if k == "v" else [m.GetLayer()]
        layers_o = cu if ko == "v" else [o.GetLayer()]
        if set(layers_m) & set(layers_o): note("copper", d - r - ro, "%s %s (%.3f,%.3f)" % ("via" if ko == "v" else "track " + b.GetLayerName(o.GetLayer()), o.GetNetname(), P[0], P[1]))
        if h: note("hole-copper", d - h - ro, "%s %s" % ("via" if ko == "v" else "track", o.GetNetname()))
        if ho: note("hole-copper", d - r - ho if k == "t" else d - ho - r, "hole of via %s" % o.GetNetname())
        if h and ho: note("hole-hole", d - h - ho, "via %s" % o.GetNetname())
    for p in pads:
        if p.GetNetname() == n: continue
        if abs(mm(p.GetPosition().x) - A[0]) > 3 or abs(mm(p.GetPosition().y) - A[1]) > 3: continue
        for L in (cu if k == "v" else [m.GetLayer()]):
            if not p.IsOnLayer(L): continue
            poly = p.GetEffectivePolygon(L)
            d = min(mm(math.sqrt(poly.SquaredDistance(pcbnew.VECTOR2I(int((A[0] + (C[0] - A[0]) * s / 20) * 1e6), int((A[1] + (C[1] - A[1]) * s / 20) * 1e6))))) for s in range(21))
            note("copper", d - r, "pad %s.%s %s" % (p.GetParentFootprint().GetReference(), p.GetNumber(), p.GetNetname()))
            if h: note("hole-copper", d - h, "pad %s.%s" % (p.GetParentFootprint().GetReference(), p.GetNumber()))
    print("%s %-14s (%.3f,%.3f)-(%.3f,%.3f):" % ("via  " if k == "v" else "track", n, A[0], A[1], C[0], C[1]),
          "  ".join("%s %.3f [%s]" % (kk, v[0], v[1]) for kk, v in sorted(best.items())))

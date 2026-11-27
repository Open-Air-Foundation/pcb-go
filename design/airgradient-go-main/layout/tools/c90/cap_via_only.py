"""Bypass caps that reach the IC pin they serve only through vias (a plane or another layer): for every capacitor pad on
a net other than GND, the nearest pad of the same net on an IC (U*) within MAXD mm is its pin; flag the pair when no copper
on the pads' own layer joins them (tracks and pads only, no vias, no zones of other layers; an outer zone of the net counts).
usage: KPY cap_via_only.py BOARD [MAXD]"""
import sys, math, pcbnew
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1]); MAXD = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0; mm = lambda v: v / 1e6
pads = [p for p in b.GetPads() if p.GetNetname()]
T = [t for t in b.GetTracks() if t.GetClass() in ("PCB_TRACK", "PCB_ARC")]
V = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
par = {}
def f(x):
    par.setdefault(x, x)
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
def u(x, y): par[f(x)] = f(y)
byNL = defaultdict(list)
for t in T: byNL[(t.GetNetname(), t.GetLayer())].append(t)
for (n, L), ts in byNL.items():
    for i, t in enumerate(ts):
        for j in range(i + 1, len(ts)):
            o = ts[j]
            if any((p - q).EuclideanNorm() < 2000 for p in (t.GetStart(), t.GetEnd()) for q in (o.GetStart(), o.GetEnd())) or o.HitTest(t.GetStart(), 1000) or o.HitTest(t.GetEnd(), 1000) or t.HitTest(o.GetStart(), 1000) or t.HitTest(o.GetEnd(), 1000):
                u(("t", t.m_Uuid.AsString()), ("t", o.m_Uuid.AsString()))
for p in pads:
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not p.IsOnLayer(L): continue
        for t in byNL[(p.GetNetname(), L)]:
            if p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()): u(("p", p.m_Uuid.AsString()), ("t", t.m_Uuid.AsString()))
# outer-layer zones of the net join what lies in them
for z in b.Zones():
    if z.GetIsRuleArea() or not z.GetNetname(): continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(L) or not z.HasFilledPolysForLayer(L): continue
        fp = z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            node = ("z", z.m_Uuid.AsString(), L, i)
            for p in pads:
                if p.GetNetname() == z.GetNetname() and p.IsOnLayer(L) and fp.Contains(p.GetPosition()): u(("p", p.m_Uuid.AsString()), node)
            for t in byNL[(z.GetNetname(), L)]:
                if fp.Contains(t.GetStart()) or fp.Contains(t.GetEnd()): u(("t", t.m_Uuid.AsString()), node)
def vias_of(p):
    """vias reached from the pad on its own layer copper"""
    out = []
    root = f(("p", p.m_Uuid.AsString()))
    for v in V:
        if v.GetNetname() != p.GetNetname(): continue
        if p.HitTest(v.GetPosition(), v.GetWidth(pcbnew.F_Cu) // 2): out.append(v); continue
        for t in byNL[(p.GetNetname(), p.GetParentFootprint().GetLayer())]:
            if f(("t", t.m_Uuid.AsString())) == root and ((t.GetStart() - v.GetPosition()).EuclideanNorm() < v.GetWidth(pcbnew.F_Cu) // 2 or (t.GetEnd() - v.GetPosition()).EuclideanNorm() < v.GetWidth(pcbnew.F_Cu) // 2):
                out.append(v); break
    return out
rows = []
for c in b.GetFootprints():
    if not c.GetReference().startswith("C"): continue
    for cp in c.Pads():
        n = cp.GetNetname()
        if not n or n == "GND" or n.startswith("unconnected"): continue
        best = None
        for p in pads:
            r = p.GetParentFootprint().GetReference()
            if p.GetNetname() != n or not r.startswith("U") or p.GetParentFootprint().GetLayer() != c.GetLayer(): continue
            d = mm((p.GetPosition() - cp.GetPosition()).EuclideanNorm())
            if d <= MAXD and (best is None or d < best[0]): best = (d, p)
        if best is None: continue
        d, ip = best
        same = f(("p", cp.m_Uuid.AsString())) == f(("p", ip.m_Uuid.AsString()))
        if not same:
            vc = vias_of(cp); vi = vias_of(ip)
            dv = min((mm((x.GetPosition() - y.GetPosition()).EuclideanNorm()) for x in vc for y in vi), default=None)
            rows.append((n, c.GetReference() + "." + cp.GetNumber(), c.GetValue(), ip.GetParentFootprint().GetReference() + "." + ip.GetNumber(), d, len(vc), len(vi), dv, b.GetLayerName(c.GetLayer())))
print("caps that reach their IC pin only through vias: %d" % len(rows))
for r in sorted(rows, key=lambda r: (r[0], r[1])):
    print("  %-16s %-7s %-12s -> %-7s %.2f mm apart | cap vias %d, pin vias %d%s | %s" % (r[0], r[1], r[2][:12], r[3], r[4], r[5], r[6], (", vias %.2f mm apart" % r[7]) if r[7] is not None else "", r[8]))

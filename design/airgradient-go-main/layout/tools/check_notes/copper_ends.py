"""Whole board: track ends that touch nothing (spurs), vias that join fewer than two things, vias in or within 0.05 mm of a
pad. A thing = a track end or body of the net on a layer the via has, a pad, or a zone fill of the net.
usage: KPY copper_ends.py BOARD"""
import sys, pcbnew
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1]); mm = lambda v: v / 1e6
g = lambda t: t.GetParentGroup().GetName() if t.GetParentGroup() else "-"
T = [t for t in b.GetTracks() if t.GetClass() in ("PCB_TRACK", "PCB_ARC")]
V = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
P = list(b.GetPads())
Z = defaultdict(list)
for z in b.Zones():
    if z.GetIsRuleArea() or not z.GetNetname(): continue
    for L in z.GetLayerSet().Seq():
        if z.HasFilledPolysForLayer(L): Z[(z.GetNetname(), L)].append(z.GetFilledPolysList(L))
byn = defaultdict(lambda: {"t": [], "v": [], "p": []})
for t in T: byn[t.GetNetname()]["t"].append(t)
for v in V: byn[v.GetNetname()]["v"].append(v)
for p in P: byn[p.GetNetname()]["p"].append(p)
spurs = []
for t in T:
    n, L = t.GetNetname(), t.GetLayer()
    for e in (t.GetStart(), t.GetEnd()):
        hit = any(v.HitTest(e) for v in byn[n]["v"]) or any(p.IsOnLayer(L) and p.HitTest(e) for p in byn[n]["p"])
        hit = hit or any(o is not t and o.GetLayer() == L and ((o.GetStart() - e).EuclideanNorm() < 2000 or (o.GetEnd() - e).EuclideanNorm() < 2000 or o.HitTest(e, 1000)) for o in byn[n]["t"])
        hit = hit or any(f.Contains(e) for f in Z[(n, L)])
        if not hit: spurs.append((n, b.GetLayerName(L), mm(e.x), mm(e.y), mm(t.GetLength()), g(t)))
print("free track ends: %d" % len(spurs))
for s in spurs: print("   %-16s %-5s (%.3f,%.3f) track %.3f mm [%s]" % s)
weak = []
cu = list(b.GetEnabledLayers().CuStack())
for v in V:
    n = v.GetNetname(); c = 0; what = []
    for L in cu:
        if any(f.Contains(v.GetPosition()) for f in Z[(n, L)]): c += 1; what.append("zone " + b.GetLayerName(L))
    for t in byn[n]["t"]:
        if (t.GetStart() - v.GetPosition()).EuclideanNorm() <= v.GetWidth(pcbnew.F_Cu) // 2 or (t.GetEnd() - v.GetPosition()).EuclideanNorm() <= v.GetWidth(pcbnew.F_Cu) // 2 or t.HitTest(v.GetPosition(), v.GetWidth(pcbnew.F_Cu) // 2):
            c += 1; what.append("track " + b.GetLayerName(t.GetLayer()))
    for p in byn[n]["p"]:
        if p.HitTest(v.GetPosition(), v.GetWidth(pcbnew.F_Cu) // 2): c += 1; what.append("pad")
    if c < 2: weak.append((n, mm(v.GetPosition().x), mm(v.GetPosition().y), ",".join(what) or "nothing", g(v)))
print("vias joining fewer than two things: %d" % len(weak))
for w in weak: print("   %-16s (%.3f,%.3f) %s [%s]" % w)
near = []
for v in V:
    r = v.GetWidth(pcbnew.F_Cu) / 2
    for p in P:
        if abs(p.GetPosition().x - v.GetPosition().x) > 4e6 or abs(p.GetPosition().y - v.GetPosition().y) > 4e6: continue
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not p.IsOnLayer(L) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH): continue
            poly = p.GetEffectivePolygon(L)
            d = (poly.SquaredDistance(v.GetPosition()) ** 0.5 - r) / 1e6 if not poly.Contains(v.GetPosition()) else -1
            if d < 0.05:
                near.append((v.GetNetname(), mm(v.GetPosition().x), mm(v.GetPosition().y), p.GetParentFootprint().GetReference() + "." + p.GetNumber(), p.GetNetname(), "in" if d < 0 else "%.3f" % d))
print("vias in or within 0.05 mm of an SMD pad: %d" % len(near))
for x in near: print("   %-14s (%.3f,%.3f) %s [%s] %s" % x)

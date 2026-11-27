"""Same-net vias (not GND) within D mm of each other whose surface copper (F.Cu or B.Cu tracks and pads) does not join
them: two pads of one rail each dropping to the plane next to each other. usage: KPY via_pairs.py BOARD [D]"""
import sys, pcbnew
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1]); D = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0; mm = lambda v: v / 1e6
T = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]; V = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
P = [p for p in b.GetPads() if p.GetNetname()]
par = {}
def f(x):
    par.setdefault(x, x)
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
def u(x, y): par[f(x)] = f(y)
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    ts = [t for t in T if t.GetLayer() == L]
    byn = defaultdict(list)
    for t in ts: byn[t.GetNetname()].append(t)
    for n, lst in byn.items():
        for i, t in enumerate(lst):
            for o in lst[i + 1:]:
                if any((p - q).EuclideanNorm() < 2000 for p in (t.GetStart(), t.GetEnd()) for q in (o.GetStart(), o.GetEnd())) or o.HitTest(t.GetStart(), 1000) or o.HitTest(t.GetEnd(), 1000) or t.HitTest(o.GetStart(), 1000) or t.HitTest(o.GetEnd(), 1000):
                    u(("t", t.m_Uuid.AsString()), ("t", o.m_Uuid.AsString()))
    for p in P:
        if not p.IsOnLayer(L): continue
        for t in byn.get(p.GetNetname(), []):
            if p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()): u(("p", p.m_Uuid.AsString()), ("t", t.m_Uuid.AsString()))
    for v in V:
        r = v.GetWidth(pcbnew.F_Cu) // 2
        for t in byn.get(v.GetNetname(), []):
            if (t.GetStart() - v.GetPosition()).EuclideanNorm() <= r or (t.GetEnd() - v.GetPosition()).EuclideanNorm() <= r: u(("v", v.m_Uuid.AsString(), L), ("t", t.m_Uuid.AsString()))
        for p in P:
            if p.GetNetname() == v.GetNetname() and p.IsOnLayer(L) and p.HitTest(v.GetPosition(), r): u(("v", v.m_Uuid.AsString(), L), ("p", p.m_Uuid.AsString()))
def serves(v):
    out = set()
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        root = f(("v", v.m_Uuid.AsString(), L))
        for p in P:
            if p.GetNetname() == v.GetNetname() and f(("p", p.m_Uuid.AsString())) == root: out.add(p.GetParentFootprint().GetReference() + "." + p.GetNumber())
    return out
rows = []
for i, v in enumerate(V):
    if v.GetNetname() in ("GND", ""): continue
    for w in V[i + 1:]:
        if w.GetNetname() != v.GetNetname(): continue
        d = mm((v.GetPosition() - w.GetPosition()).EuclideanNorm())
        if d > D: continue
        joined = any(f(("v", v.m_Uuid.AsString(), L)) == f(("v", w.m_Uuid.AsString(), L)) for L in (pcbnew.F_Cu, pcbnew.B_Cu))
        if joined: continue
        sv, sw = serves(v), serves(w)
        if not sv or not sw: continue
        rows.append((v.GetNetname(), d, mm(v.GetPosition().x), mm(v.GetPosition().y), ",".join(sorted(sv)), mm(w.GetPosition().x), mm(w.GetPosition().y), ",".join(sorted(sw))))
print("same-net via pairs within %.1f mm, not joined on the surface, each serving pads: %d" % (D, len(rows)))
for r in sorted(rows): print("  %-14s %.2f mm  (%.2f,%.2f) %s  |  (%.2f,%.2f) %s" % r)

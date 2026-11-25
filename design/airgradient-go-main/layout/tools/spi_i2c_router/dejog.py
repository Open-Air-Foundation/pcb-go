"""Remove tiny jogs in the spi-i2c group: a track under 0.2 mm between two others (no pad or via at either end) goes,
and one neighbour is stretched to the far end of it, when the stretched piece clears other copper.
usage: KPY dejog.py BOARD"""
import sys, math
import pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
grp = next(g for g in b.Groups() if g.GetName() == "spi-i2c")
def at(p, q): return (p - q).EuclideanNorm() < 2000
def anchored(net, layer, p):
    for pad in b.GetPads():
        if pad.GetNetname() == net and pad.IsOnLayer(layer) and pad.HitTest(p): return True
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and (v.GetPosition() - p).EuclideanNorm() <= v.GetWidth(pcbnew.F_Cu) // 2: return True
    return False
def clear(net, layer, a, c, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(w); t.SetLayer(layer)
    s = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, layer, 100000 - 2000, 5000, pcbnew.ERROR_OUTSIDE)
    for u in b.GetTracks():
        if u.GetNetname() == net or not u.IsOnLayer(layer): continue
        o = pcbnew.SHAPE_POLY_SET(); u.TransformShapeToPolygon(o, layer, 0, 5000, pcbnew.ERROR_OUTSIDE); o.BooleanIntersection(s)
        if o.OutlineCount(): return False
    for pad in b.GetPads():
        if pad.GetNetname() == net or not pad.IsOnLayer(layer): continue
        o = pcbnew.SHAPE_POLY_SET(); pad.TransformShapeToPolygon(o, layer, 0, 5000, pcbnew.ERROR_OUTSIDE); o.BooleanIntersection(s)
        if o.OutlineCount(): return False
    return True
done = 0
for _ in range(5):
    changed = False
    tracks = [t for t in grp.GetItems() if t.GetClass() == "PCB_TRACK"]
    for s in tracks:
        if s.GetLength() >= 200000: continue
        net, L = s.GetNetname(), s.GetLayer()
        P, Q = s.GetStart(), s.GetEnd()
        if anchored(net, L, P) and anchored(net, L, Q): continue
        sid = s.m_Uuid.AsString()
        nb = lambda p: [u for u in b.GetTracks() if u.m_Uuid.AsString() != sid and u.GetClass() == "PCB_TRACK" and u.GetNetname() == net and u.GetLayer() == L and (at(u.GetStart(), p) or at(u.GetEnd(), p))]
        for X, Y in ((P, Q), (Q, P)):            # drop node X: its other neighbour is stretched to Y
            if anchored(net, L, X): continue
            n = nb(X)
            if len(n) != 1: continue
            u = n[0]
            far = u.GetEnd() if at(u.GetStart(), X) else u.GetStart()
            if not clear(net, L, far, Y, u.GetWidth()): continue
            if at(u.GetStart(), X): u.SetStart(Y)
            else: u.SetEnd(Y)
            b.Delete(s); done += 1; changed = True
            break
        if changed: break
    if not changed: break
pcbnew.SaveBoard(path, b)
print("jogs removed:", done)

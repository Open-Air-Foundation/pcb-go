"""Tracks wholly inside one same-net pad whose two ends touch no other track (only the pad, maybe vias in it): copper that
duplicates the pad and joins nothing. usage: KPY inpad_iso.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: v / 1e6
g = lambda t: t.GetParentGroup().GetName() if t.GetParentGroup() else "-"
pads = list(b.GetPads()); T = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
n = 0
for t in T:
    L = t.GetLayer(); a, c = t.GetStart(), t.GetEnd(); mid = pcbnew.VECTOR2I((a.x + c.x) // 2, (a.y + c.y) // 2)
    pad = next((p for p in pads if p.GetNetname() == t.GetNetname() and p.IsOnLayer(L) and all(p.GetEffectivePolygon(L).Contains(q) for q in (a, c, mid))), None)
    if not pad: continue
    def touches(e):
        for o in T:
            if o is t or o.GetNetname() != t.GetNetname() or o.GetLayer() != L: continue
            if (o.GetStart() - e).EuclideanNorm() < 2000 or (o.GetEnd() - e).EuclideanNorm() < 2000 or o.HitTest(e, 1000): return True
        return False
    if touches(a) or touches(c): continue
    n += 1
    print("  %-14s %-5s %s.%s (%.3f,%.3f)-(%.3f,%.3f) w%.2f [%s]" % (t.GetNetname(), b.GetLayerName(L), pad.GetParentFootprint().GetReference(), pad.GetNumber(), mm(a.x), mm(a.y), mm(c.x), mm(c.y), mm(t.GetWidth()), g(t)))
print("isolated in-pad pieces:", n)

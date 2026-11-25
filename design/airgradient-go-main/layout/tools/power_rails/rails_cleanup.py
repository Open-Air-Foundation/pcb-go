"""Remove dangling tails of the power-rails group: a track end that meets nothing of its net (pad, via, other track, or
a zone fill of the net on its layer), and a via that meets one track only and no fill of its net on any layer.
Repeats until nothing changes. NO_STUBS=1 leaves stubs inside a via alone; GROUP=name works on another group.  usage: KPY rails_cleanup.py BOARD"""
import os
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
COPPER = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
removed = []
for rnd in range(20):
    grp = next(g for g in b.Groups() if g.GetName() == os.environ.get("GROUP", "power-rails"))
    mine = [t for t in grp.GetItems() if t.GetClass() in ("PCB_TRACK", "PCB_VIA")]
    fills = {}
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        for lid in COPPER:
            if z.IsOnLayer(lid):
                fills.setdefault((z.GetNetname(), lid), []).append(z.GetFilledPolysList(lid))
    def in_fill(net, lid, p):
        return any(f.Contains(p) for f in fills.get((net, lid), []))
    tracks = [t for t in b.GetTracks()]
    pads = [p for p in b.GetPads()]
    kill = []
    vias_of = {}
    for o in tracks:
        if o.GetClass() == "PCB_VIA":
            vias_of.setdefault(o.GetNetname(), []).append(o)
    for t in (mine if not os.environ.get("NO_STUBS") else []):   # a stub lying wholly inside one via of its net joins nothing: it only hides a dead via
        if t.GetClass() == "PCB_TRACK" and any(v.HitTest(t.GetStart()) and v.HitTest(t.GetEnd()) for v in vias_of.get(t.GetNetname(), [])):
            kill.append(t)
    for t in mine:
        if any(t is k for k in kill):
            continue
        net = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            if any(in_fill(net, lid, p) for lid in COPPER):
                continue
            n = sum(1 for o in tracks if o.GetNetname() == net and o is not t and o.GetClass() == "PCB_TRACK"
                    and (o.GetStart() == p or o.GetEnd() == p or t.HitTest(o.GetStart()) or t.HitTest(o.GetEnd())))
            n += sum(1 for q in pads if q.GetNetname() == net and q.HitTest(p))
            n += sum(1 for o in tracks if o.GetClass() == "PCB_VIA" and o.GetNetname() == net and o.m_Uuid.AsString() != t.m_Uuid.AsString()
                     and o.HitTest(p))
            if n <= 1:
                kill.append(t)
            continue
        lid = t.GetLayer()
        for e in (t.GetStart(), t.GetEnd()):
            ok = in_fill(net, lid, e) or any(q.GetNetname() == net and q.IsOnLayer(lid) and q.HitTest(e) for q in pads)
            if not ok:
                for o in tracks:
                    if o.GetNetname() != net or o.m_Uuid.AsString() == t.m_Uuid.AsString():
                        continue
                    if o.GetClass() == "PCB_VIA":
                        if o.HitTest(e):
                            ok = True; break
                    elif o.GetLayer() == lid and o.HitTest(e, 1000):
                        ok = True; break
            if not ok:
                kill.append(t); break
    if not kill:
        break
    for t in kill:
        removed.append("%s %s %s" % (t.GetClass()[4:], t.GetNetname(), (round(mm(t.GetPosition().x), 3), round(mm(t.GetPosition().y), 3))
                       if t.GetClass() == "PCB_VIA" else ((round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)), (round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3)), b.GetLayerName(t.GetLayer()))))
        b.Delete(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("removed %d:" % len(removed))
for r in removed:
    print("  ", r)

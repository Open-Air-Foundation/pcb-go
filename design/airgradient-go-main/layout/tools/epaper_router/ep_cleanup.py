"""Remove dangling copper of a group by what the copper touches, not by end coordinates:
- a track end is joined when it lies in a pad, a via, another track's body or a fill of its net on its layer;
- a via is kept when it touches copper of its net (a track's end or body, a pad, a fill) on two layers or more.
Repeats until nothing changes.  usage: KPY ep_cleanup.py BOARD [GROUP]"""
import sys
import pcbnew

path = sys.argv[1]; G = sys.argv[2] if len(sys.argv) > 2 else "epaper"
b = pcbnew.LoadBoard(path)
mm = lambda v: round(v / 1e6, 3)
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
removed = []
for rnd in range(30):
    grp = next(g for g in b.Groups() if g.GetName() == G)
    mine = [i for i in grp.GetItems() if i.GetClass() in ("PCB_TRACK", "PCB_VIA")]
    tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    pads = list(b.GetPads())
    fills = {}
    for z in b.Zones():
        if not z.GetIsRuleArea():
            for L in CU:
                if z.IsOnLayer(L):
                    fills.setdefault((z.GetNetname(), L), []).append(z.GetFilledPolysList(L))
    infill = lambda n, L, p: any(f.Contains(p) for f in fills.get((n, L), []))
    uid = lambda i: i.m_Uuid.AsString()
    kill = []
    for t in mine:
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); layers = set()
            for L in CU:
                if infill(n, L, p):
                    layers.add(L)
            for o in tracks:
                if o.GetNetname() == n and o.GetEffectiveShape(o.GetLayer()).Collide(t.GetEffectiveShape(o.GetLayer()), 0):
                    layers.add(o.GetLayer())
            for q in pads:
                if q.GetNetname() != n:
                    continue
                for L in CU:
                    if q.IsOnLayer(L) and (q.FlashLayer(L) or q.GetDrillSize().x > 0) and q.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L), 0):
                        layers.add(L)
            if len(layers) < 2:
                kill.append(t)
            continue
        L = t.GetLayer()
        for e in (t.GetStart(), t.GetEnd()):
            ok = infill(n, L, e) or any(q.GetNetname() == n and q.IsOnLayer(L) and q.HitTest(e) for q in pads) \
                or any(v.GetNetname() == n and v.HitTest(e) for v in vias) \
                or any(o.GetNetname() == n and o.GetLayer() == L and uid(o) != uid(t) and o.HitTest(e, 1000) for o in tracks)
            if not ok:
                kill.append(t); break
    if not kill:
        break
    for t in kill:
        removed.append("%s %s %s" % (t.GetClass()[4:], t.GetNetname(), (mm(t.GetPosition().x), mm(t.GetPosition().y)) if t.GetClass() == "PCB_VIA"
                       else ((mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), b.GetLayerName(t.GetLayer()))))
        b.Delete(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("removed %d" % len(removed))
for r in removed:
    print("  ", r)

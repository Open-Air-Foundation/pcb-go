"""After the router (group chg-sig): two of its 0.3/0.15 vias stood under 0.2 mm (hole) from a pad, and the silk.
- /PMID_GD's via (151.362, 114.79), 0.098 mm from R77.2: to (151.362, 115.0) on R10.2's top edge (same net); its F.Cu
  and B.Cu ends follow.
- /EEPA's via (120.962, 117.24), hole 0.196 mm from U4.22: to (121.012, 117.29); a 45-degree jog on B.Cu.
- TS where the router meets the hand-drawn run to the NTC at (105.5, 96.14): a 45-degree step instead of the corner.
- Pieces of chg-sig wholly inside one pad that touch no other track (left by the pad-exit fix) go.
- R10's reference on F.Fab only (as R77 and C90); U5's pin-1 dot from R10.1's pad to (153.15, 116.1), east of pin 1.
usage: KPY charger_tidy.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
g = next(g for g in b.Groups() if g.GetName() == "chg-sig")
def find_t(net, L, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or t.GetLayer() != L: continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600: return t
    raise SystemExit("not found %s %s %s" % (net, a, c))
def find_v(net, x, y):
    return next(v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and abs(v.GetPosition().x - N(x)) < 600 and abs(v.GetPosition().y - N(y)) < 600)
def set_end(t, old, new):
    if abs(t.GetStart().x - N(old[0])) < 600 and abs(t.GetStart().y - N(old[1])) < 600: t.SetStart(pcbnew.VECTOR2I(N(new[0]), N(new[1])))
    else: t.SetEnd(pcbnew.VECTOR2I(N(new[0]), N(new[1])))
# PMID_GD
find_v("/PMID_GD", 151.362, 114.79).SetPosition(pcbnew.VECTOR2I(N(151.362), N(115.0)))
b.Delete(find_t("/PMID_GD", pcbnew.F_Cu, (151.362, 115.09), (151.362, 114.79)))
set_end(find_t("/PMID_GD", pcbnew.F_Cu, (151.362, 115.43), (151.362, 115.09)), (151.362, 115.09), (151.362, 115.0))
set_end(find_t("/PMID_GD", pcbnew.B_Cu, (151.362, 114.79), (151.362, 116.39)), (151.362, 114.79), (151.362, 115.0))
# EEPA
find_v("/EEPA", 120.962, 117.24).SetPosition(pcbnew.VECTOR2I(N(121.012), N(117.29)))
set_end(find_t("/EEPA", pcbnew.F_Cu, (121.112, 117.39), (120.962, 117.24)), (120.962, 117.24), (121.012, 117.29))
t = find_t("/EEPA", pcbnew.B_Cu, (120.962, 117.24), (120.962, 114.29))
j = pcbnew.PCB_TRACK(b); j.SetStart(pcbnew.VECTOR2I(N(121.012), N(117.29))); j.SetEnd(pcbnew.VECTOR2I(N(120.962), N(117.24)))
j.SetWidth(t.GetWidth()); j.SetLayer(pcbnew.B_Cu); j.SetNet(t.GetNet()); j.SetLocked(True); b.Add(j); g.AddItem(j)
# TS corner
b.Delete(find_t("Net-(U5-TS)", pcbnew.F_Cu, (105.562, 96.14), (105.5, 96.14)))
set_end(find_t("Net-(U5-TS)", pcbnew.F_Cu, (106.962, 96.14), (105.562, 96.14)), (105.562, 96.14), (105.8, 96.14))
set_end(find_t("Net-(U5-TS)", pcbnew.F_Cu, (105.5, 96.14), (105.5, 79.9)), (105.5, 96.14), (105.5, 95.84))
j = pcbnew.PCB_TRACK(b); j.SetStart(pcbnew.VECTOR2I(N(105.8), N(96.14))); j.SetEnd(pcbnew.VECTOR2I(N(105.5), N(95.84)))
j.SetWidth(N(0.2)); j.SetLayer(pcbnew.F_Cu); j.SetNet(b.FindNet("Net-(U5-TS)")); j.SetLocked(True); b.Add(j); g.AddItem(j)
# in-pad slivers
pads = list(b.GetPads()); T = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]; kill = []
for t in [i for i in g.GetItems() if i.GetClass() == "PCB_TRACK"]:
    L = t.GetLayer(); a, c = t.GetStart(), t.GetEnd(); m = pcbnew.VECTOR2I((a.x + c.x) // 2, (a.y + c.y) // 2)
    if not any(p.GetNetname() == t.GetNetname() and p.IsOnLayer(L) and all(p.GetEffectivePolygon(L).Contains(q) for q in (a, c, m)) for p in pads): continue
    touch = lambda e: any(o.m_Uuid.AsString() != t.m_Uuid.AsString() and o.GetNetname() == t.GetNetname() and o.GetLayer() == L and ((o.GetStart() - e).EuclideanNorm() < 2000 or (o.GetEnd() - e).EuclideanNorm() < 2000 or o.HitTest(e, 1000)) for o in T)
    if not touch(a) and not touch(c): kill.append(t)
for t in kill: b.Delete(t)          # after the loop: a deleted track must not be looked at again
# silk
r10 = b.FindFootprintByReference("R10"); r10.Reference().SetLayer(pcbnew.F_Fab)
for it in b.FindFootprintByReference("U5").GraphicalItems():
    if it.GetLayer() == pcbnew.F_SilkS and it.GetClass() == "PCB_SHAPE" and it.GetShape() == pcbnew.SHAPE_T_CIRCLE:
        it.Move(pcbnew.VECTOR2I(N(153.15) - it.GetPosition().x, N(116.1) - it.GetPosition().y))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print("tidied")

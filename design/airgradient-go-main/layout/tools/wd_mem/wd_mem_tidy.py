"""After the router: NAND CS's old way down (via (122.372, 108.43) and B.Cu to (123.472, 110.59)) is a dead branch once the new
via (124.962, 105.39) joins CS's B.Cu run lower down; it goes, and the join becomes one 45-degree run onto the old vertical
at (123.472, 111.18). Without that via In1 and In2 flow into its old antipad through four necks 0.034-0.088 mm wide (DRC
connection width): rule area 'cs-old-via-lobe' (In1, In2, no fill) keeps the planes as they were there. Pieces of wd-mem
wholly inside one pad that touch no other track go. usage: KPY wd_mem_tidy.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda p: pcbnew.VECTOR2I(nm(p[0]), nm(p[1]))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
NET = "/NAND CS"
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == NET and t.GetLayer() == pcbnew.B_Cu]
def find(a, c):
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not on the board (already applied?)", a, c, len(hit))
    return hit[0]
via = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == NET and R(v.GetPosition()) == (122.372, 108.43)]
assert len(via) == 1, "old CS via not found"
for a, c in (((122.372, 108.43), (122.622, 108.43)), ((122.622, 108.43), (123.472, 109.28)), ((123.472, 110.59), (123.472, 109.28)),
             ((124.062, 110.59), (123.562, 110.59)), ((123.562, 110.59), (123.472, 110.59)), ((123.472, 112.367), (123.472, 110.59))):
    t = find(a, c); tr.remove(t); b.Delete(t)
b.Delete(via[0])
d = find((124.962, 109.69), (124.062, 110.59))
if R(d.GetStart()) == (124.062, 110.59):
    d.SetStart(V((123.472, 111.18)))
else:
    d.SetEnd(V((123.472, 111.18)))
t = pcbnew.PCB_TRACK(b); t.SetStart(V((123.472, 111.18))); t.SetEnd(V((123.472, 112.367))); t.SetWidth(nm(0.25)); t.SetLayer(pcbnew.B_Cu)
t.SetNet(b.FindNet(NET)); t.SetLocked(True); b.Add(t)
g = d.GetParentGroup()
if g:
    g.AddItem(t)
import math
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("cs-old-via-lobe")
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In1_Cu); ls.AddLayer(pcbnew.In2_Cu); z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
o = z.Outline(); o.NewOutline()
for k in range(8):                                            # octagon round the old antipad (0.25 via radius + 0.25 plane clearance)
    a = math.radians(22.5 + 45 * k); o.Append(nm(122.372 + 0.54 * math.cos(a)), nm(108.43 + 0.54 * math.sin(a)))
b.Add(z)
g = next(g for g in b.Groups() if g.GetName() == "wd-mem")      # in-pad slivers
pads = list(b.GetPads()); T = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]; kill = []
for t in [i for i in g.GetItems() if i.GetClass() == "PCB_TRACK"]:
    L = t.GetLayer(); a, c = t.GetStart(), t.GetEnd(); m = pcbnew.VECTOR2I((a.x + c.x) // 2, (a.y + c.y) // 2)
    if not any(p.GetNetname() == t.GetNetname() and p.IsOnLayer(L) and all(p.GetEffectivePolygon(L).Contains(q) for q in (a, c, m)) for p in pads):
        continue
    touch = lambda e: any(o.m_Uuid.AsString() != t.m_Uuid.AsString() and o.GetNetname() == t.GetNetname() and o.GetLayer() == L and
                          ((o.GetStart() - e).EuclideanNorm() < 2000 or (o.GetEnd() - e).EuclideanNorm() < 2000 or o.HitTest(e, 1000)) for o in T)
    if not touch(a) and not touch(c):
        kill.append(t)
for t in kill:
    b.Delete(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("CS dead branch out, join redrawn, lobe closed, %d in-pad slivers out" % len(kill))

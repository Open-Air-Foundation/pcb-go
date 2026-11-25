"""L2 (XGL4020, shielded) gets the planes under it: the rule area l2-noplane keeps only F.Cu (no pour, no via between the two
switch-node pads); and SCL's In3 run down x 135.35, 0.24 mm from L2's body, goes (route.py lays it again 1 mm off L2).
usage: KPY l2_scl.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
z = next(z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "l2-noplane")
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); z.SetLayerSet(ls)
GONE = [((136.162, 118.59), (135.362, 119.39)), ((135.362, 119.39), (135.35, 119.5)), ((135.35, 119.5), (135.35, 128.2))]
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/SCL" and t.GetLayer() == pcbnew.In3_Cu]
for a, c in GONE:
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (a, c)
    tr.remove(hit[0]); b.Delete(hit[0])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
print("l2-noplane: F.Cu only; SCL: 3 pieces out")

"""FPC1's capacitor nodes C58, C53, C51 on B.Cu (from the e-paper step: ccd19ab5's 0.25 mm stubs overlapping the router's
0.2 mm pieces, diagonals 2 degrees off): each now one 45-degree piece from its via and a straight drop into its FPC pin,
0.25 mm. usage: KPY fpc_nodes.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.B_Cu]
g = next(g for g in b.Groups() if g.GetName() == "epaper")
NODES = {"Net-(C58-Pad2)": ((135.486, 71.646), 134.62, [((135.486, 71.646), (135.412, 71.19)), ((135.412, 71.19), (134.712, 70.54)), ((134.62, 70.481), (134.62, 69.82)), ((134.712, 70.54), (134.712, 69.82))]),
         "Net-(C53-Pad2)": ((136.483, 71.643), 135.62, [((136.483, 71.643), (136.412, 71.19)), ((135.712, 70.54), (135.712, 69.82)), ((135.62, 70.482), (135.62, 69.82)), ((136.412, 71.19), (135.712, 70.54))]),
         "Net-(C51-Pad2)": ((137.482, 71.642), 136.62, [((136.62, 70.44), (136.62, 69.82)), ((136.662, 70.54), (136.662, 69.82)), ((137.482, 71.642), (137.312, 71.39)), ((137.312, 71.39), (136.662, 70.74)), ((136.662, 70.74), (136.662, 70.54))])}
for net, (via, px, gone) in NODES.items():
    for a, c in gone:
        hit = [t for t in tr if t.GetNetname() == net and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
        assert len(hit) == 1, (net, a, c, len(hit)); tr.remove(hit[0]); b.Delete(hit[0])
    k = via[0] - px
    for a, c in ((via, (px, round(via[1] - k, 3))), ((px, round(via[1] - k, 3)), (px, 70.3))):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(0.25)); t.SetLayer(pcbnew.B_Cu)
        t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("FPC nodes redrawn")

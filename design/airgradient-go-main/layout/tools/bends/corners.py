"""The six corners the bend check had carried since the power steps: 90-degree corners cut to 45 degrees (+5V twice, /REGN,
VBUS on In2, Q3's gate line on B.Cu), and BAT+_RS at Q3.A1 (two vias joined by off-grid pieces) redrawn: both vias at 45
degrees to one point, straight into the pad (that shared piece 0.45 mm, the rest 0.3 mm as before). usage: KPY corners.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
LY = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "2": pcbnew.In2_Cu}
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
def swap(net, layer, gone, pts, w):
    grp = None
    for a, c in gone:
        hit = [t for t in tr if t.GetNetname() == net and t.GetLayer() == LY[layer] and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
        assert len(hit) == 1, ("not on the board (already applied?)", net, a, c, len(hit))
        grp = grp or hit[0].GetParentGroup(); tr.remove(hit[0]); b.Delete(hit[0])
    for run in pts:
        for a, c in zip(run, run[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(LY[layer])
            t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)
            if grp: grp.AddItem(t)
swap("+5V", "F", [((140.69, 118.155), (141.55, 118.155)), ((141.55, 118.155), (141.55, 123.2)), ((141.55, 123.2), (140.15, 123.2))],
     [[(140.69, 118.155), (141.15, 118.155), (141.55, 118.555), (141.55, 122.8), (141.15, 123.2), (140.15, 123.2)]], 0.5)
swap("/REGN", "F", [((151.785, 115.45), (152.6, 115.45)), ((152.6, 115.45), (152.6, 114.8))],
     [[(151.785, 115.45), (152.3, 115.45), (152.6, 115.15), (152.6, 114.8)]], 0.2)
swap("VBUS", "2", [((155.9, 125.4), (125.6, 125.4)), ((125.6, 125.4), (125.6, 115.35))],
     [[(155.9, 125.4), (126.4, 125.4), (125.6, 124.6), (125.6, 115.35)]], 0.8)
swap("Net-(Q3-G-PadB2)", "B", [((159.788, 101.562), (158.275, 101.562)), ((158.27, 101.56), (158.27, 102.9))],
     [[(159.788, 101.562), (158.57, 101.562), (158.27, 101.862), (158.27, 102.9)]], 0.2)
swap("/BAT+_RS", "F", [((157.65, 102.15), (157.33, 102.102)), ((157.33, 102.102), (157.16, 102.272)), ((157.16, 102.272), (157.16, 102.427)),
                       ((157.16, 102.43), (157.72, 102.72))],
     [[(157.65, 102.15), (157.4, 102.4)], [(157.72, 102.72), (157.4, 102.4)]], 0.3)
swap("/BAT+_RS", "F", [], [[(157.4, 102.4), (157.16, 102.4)]], 0.45)       # both vias' current: wider
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("six corners done")

"""VDD_BAK (step 13) ran on B.Cu along y 71.0 under FPC1, between its lower pad row and the vias of C58, C53, C51 and C49's
nodes, which reach those pads on B.Cu: its piece from x 133.0 to 140.0 goes (rerouted by route.py with B.Cu closed under the
connector). usage: KPY vddbak_off_fpc.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
t = next(t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "VDD_BAK" and t.GetLayer() == pcbnew.B_Cu
         and {R(t.GetStart()), R(t.GetEnd())} == {(126.25, 71.0), (142.6, 71.0)})
g = t.GetParentGroup()
west, east = (126.25, 71.0), (142.6, 71.0)
t.SetStart(pcbnew.VECTOR2I(nm(126.25), nm(71.0))); t.SetEnd(pcbnew.VECTOR2I(nm(133.0), nm(71.0)))
u = pcbnew.PCB_TRACK(b); u.SetStart(pcbnew.VECTOR2I(nm(140.0), nm(71.0))); u.SetEnd(pcbnew.VECTOR2I(nm(142.6), nm(71.0)))
u.SetWidth(t.GetWidth()); u.SetLayer(t.GetLayer()); u.SetNet(t.GetNet()); u.SetLocked(True); b.Add(u)
if g: g.AddItem(u)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
print("VDD_BAK: B.Cu 133.0-140.0 at y 71.0 out")

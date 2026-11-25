"""FPC1 pin 8 (GND, B.Cu, lower row) to the planes: every spot beside it is taken (BUSY's via above, RESE/VDD_SW/RES on In3
under the rows), so its via goes just below the pad at (129.62, 70.80), 0.3/0.15: 0.205 mm from the pad, hole 0.285 mm
from RES on In3 (rule 0.2 + drill/2 = 0.275). ePaper CS on F.Cu (y 71.15) and VDD_BAK on B.Cu (y 71.0) dip 0.2 / 0.3 mm
around it; both stay inside the notch's 0.2 mm edge clearance (y 71.541).
usage: KPY fpc8.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
def track(a, c, w, layer, net, grp):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer)
    t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); grp.AddItem(t)
grps = {g.GetName(): g for g in b.Groups()}
old = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "VDD_BAK" and t.GetLayer() == pcbnew.B_Cu
       and {R(t.GetStart()), R(t.GetEnd())} == {(126.25, 71.0), (133.0, 71.0)}]
assert len(old) == 1, "VDD_BAK run not found (already applied?)"
b.Delete(old[0])
for a, c in (((126.25, 71.0), (129.07, 71.0)), ((129.07, 71.0), (129.37, 71.3)), ((129.37, 71.3), (129.87, 71.3)),
             ((129.87, 71.3), (130.17, 71.0)), ((130.17, 71.0), (132.862, 71.0))):
    track(a, c, 0.2, pcbnew.B_Cu, "VDD_BAK", grps["one-ldo"])
old = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/ePaper CS" and t.GetLayer() == pcbnew.F_Cu
       and {R(t.GetStart()), R(t.GetEnd())} == {(121.64, 71.15), (130.9, 71.15)}]
assert len(old) == 1, "CS run not found"
b.Delete(old[0])
for a, c in (((121.64, 71.15), (129.0, 71.15)), ((129.0, 71.15), (129.2, 71.35)), ((129.2, 71.35), (130.04, 71.35)),
             ((130.04, 71.35), (130.24, 71.15)), ((130.24, 71.15), (130.9, 71.15))):
    track(a, c, 0.2, pcbnew.F_Cu, "/ePaper CS", grps["spi-i2c"])
v = pcbnew.PCB_VIA(b); v.SetPosition(V(129.62, 70.80)); v.SetWidth(nm(0.3)); v.SetDrill(nm(0.15))
v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet("GND")); v.SetIsFree(True); v.SetLocked(True); b.Add(v); grps["display-gnd"].AddItem(v)
track((129.62, 69.82), (129.62, 70.80), 0.2, pcbnew.B_Cu, "GND", grps["display-gnd"])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("FPC1.8 via in, VDD_BAK dips")

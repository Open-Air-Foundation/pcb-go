"""U5.7 (/QON) escape: U5.7 is closed in by the Pack+ pour (F.Cu) west and the SW pour east; no 0.4 via fits. A 0.3/0.15
via under U5's body at the pad's inner end, (150.85, 117.53): copper >= 0.175 mm (U5.8, U5.6, the SW vias), holes 0.35 mm;
In2 there is the SW strip. Stub on F.Cu straight from the pad centre, a 45-degree step into the via. usage: KPY qon_escape.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
g = next(g for g in b.Groups() if g.GetName() == "ui"); net = b.FindNet("/QON")
v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(N(150.85), N(117.53))); v.SetWidth(N(0.3)); v.SetDrill(N(0.15))
v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); v.SetNet(net); v.SetLocked(True); b.Add(v); g.AddItem(v)
for a, c in (((150.245, 117.555), (150.825, 117.555)), ((150.825, 117.555), (150.85, 117.53))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(0.2)); t.SetLayer(pcbnew.F_Cu); t.SetNet(net); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print("U5.7 escape added")

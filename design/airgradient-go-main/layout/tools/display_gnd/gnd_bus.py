"""GND of the capacitor row under FPC1: C43.1, C58.1, C53.1, C51.1, C49.1 (y 69.67, 1.0 mm apart) joined pad to pad along
y 69.67, C54.1 and C55.1 dropped onto it (there is no room for a via beside each). usage: KPY gnd_bus.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
g = next((g for g in b.Groups() if g.GetName() == "display-gnd"), None)
if g is None:
    g = pcbnew.PCB_GROUP(b); g.SetName("display-gnd"); b.Add(g)
for a, c in (((133.47, 69.67), (137.47, 69.67)), ((136.47, 68.63), (136.47, 69.67)), ((137.47, 68.63), (137.47, 69.67))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(0.3)); t.SetLayer(pcbnew.F_Cu)
    t.SetNet(b.FindNet("GND")); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("bus in")

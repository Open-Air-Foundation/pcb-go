"""Step 51: SDA through SGP41 pin 3 (U10.3) as Tanapat drew it in green: the via (151.05,131.75) straight down into the pad
from the north, out of the pad to the west, then up to the trunk at y 133.808. Two vias were in the way and move:
Net-(U10-VDD)'s via (151.112,134.29) 0.35 mm west onto its own B.Cu lead, and the 'usb' GND via (152.1,132.45) to the
nearest spot clear of the new drop (GND_AT, found by find_gnd.py).
usage: KPY sgp_sda.py BOARD GX GY   (GX,GY: the GND via's new place, mm)"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); GX, GY = float(sys.argv[2]), float(sys.argv[3])
N = lambda v: int(round(v * 1e6))
def find_t(net, L, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or b.GetLayerName(t.GetLayer()) != L: continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600: return t
    raise SystemExit("not found %s %s %s %s" % (net, L, a, c))
def find_v(net, x, y):
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and abs(v.GetPosition().x - N(x)) < 600 and abs(v.GetPosition().y - N(y)) < 600: return v
    raise SystemExit("via not found %s %s %s" % (net, x, y))
grp = {g.GetName(): g for g in b.Groups()}
def track(net, L, a, c, w, g=None):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(w)); t.SetLayer(b.GetLayerID(L)); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)
    if g: grp[g].AddItem(t)
rm = []
# SDA on B.Cu
for a, c in (((151.05, 131.75), (151.414, 132.114)), ((151.414, 132.114), (151.414, 133.808)), ((151.867, 134.26), (151.414, 133.808)),
             ((151.414, 133.808), (148.622, 133.808))):
    rm.append(find_t("/SDA", "B.Cu", a, c))
track("/SDA", "B.Cu", (151.05, 131.75), (151.8666, 132.5666), 0.2)        # to the pad centre's x (151.8666)
track("/SDA", "B.Cu", (151.8666, 132.5666), (151.8666, 134.26), 0.2)
track("/SDA", "B.Cu", (151.8666, 134.26), (151.45, 134.26), 0.2)
track("/SDA", "B.Cu", (151.45, 134.26), (150.9977, 133.8077), 0.2)        # onto the trunk's y (133.8077)
track("/SDA", "B.Cu", (150.9977, 133.8077), (148.6219, 133.8077), 0.2)
# Net-(U10-VDD): via 0.35 mm west onto its B.Cu lead (x 150.762); the lead's 45-degree kink goes, F.Cu run 0.35 mm longer
v = find_v("Net-(U10-VDD)", 151.112, 134.29); v.SetPosition(pcbnew.VECTOR2I(N(150.762), N(134.29)))
rm.append(find_t("Net-(U10-VDD)", "B.Cu", (150.762, 134.64), (151.112, 134.29)))
rm.append(find_t("Net-(U10-VDD)", "B.Cu", (150.762, 135.29), (150.762, 134.64)))
track("Net-(U10-VDD)", "B.Cu", (150.762, 135.29), (150.762, 134.29), 0.2, "sensors")
f = find_t("Net-(U10-VDD)", "F.Cu", (151.112, 134.29), (155.997, 134.29))
if abs(f.GetStart().x - N(151.112)) < 600: f.SetStart(pcbnew.VECTOR2I(N(150.762), N(134.29)))
else: f.SetEnd(pcbnew.VECTOR2I(N(150.762), N(134.29)))
# the 'usb' GND via
g = find_v("GND", 152.1, 132.45); g.SetPosition(pcbnew.VECTOR2I(N(GX), N(GY))); g.SetNet(b.FindNet("GND"))
for x in rm: b.Delete(x)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("done, GND via at", GX, GY)

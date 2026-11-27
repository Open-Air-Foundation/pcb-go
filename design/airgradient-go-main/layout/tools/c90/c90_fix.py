"""Step 55: C90 (U25's VOUT bypass) straight onto U25.2 on F.Cu, the two of them on one via (Tanapat: "แก้เลย").
TPS27081A SLVSBE9E 10.1 p17: VOUT bypass "placed as close to the device pins as possible". Before: U25.2 and C90.1 each
dropped to In3's VDD_SW pour through a via of its own (1.36 mm apart). Now U25.2 -> C90.1 on F.Cu (y 112.305, 0.3 mm),
then C90's via; U25's via (152.662, 112.84) and its lead go. usage: KPY c90_fix.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
def find_t(net, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or t.GetLayer() != pcbnew.F_Cu: continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600: return t
    raise SystemExit("not found %s %s %s" % (net, a, c))
v = next(v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "VDD_SW" and abs(v.GetPosition().x - N(152.662)) < 600 and abs(v.GetPosition().y - N(112.84)) < 600)
rm = [v, find_t("VDD_SW", (151.715, 112.305), (152.127, 112.305)), find_t("VDD_SW", (152.127, 112.305), (152.662, 112.840))]
for x in rm: b.Delete(x)
t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(151.715), N(112.305))); t.SetEnd(pcbnew.VECTOR2I(N(153.125), N(112.305)))
t.SetWidth(N(0.3)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("VDD_SW")); t.SetLocked(True); b.Add(t)
# VDD_S12 from JP4.2 to C50.2 as Tanapat redrew it by hand: a 0.02 mm jog at (147.262, 114.29) and a 0.14 mm stub to
# (147.372, 114.37) lying on the diagonal (bend check: wedges of 36 and 5 degrees) go; the diagonal is one piece.
for a, c in (((146.912, 113.940), (147.262, 114.290)), ((147.262, 114.290), (147.2816, 114.290)), ((147.2816, 114.290), (147.5216, 114.530)),
             ((147.262, 114.290), (147.3716, 114.370)), ((147.5216, 114.530), (148.2216, 114.530))):
    b.Delete(find_t("VDD_S12", a, c))
for a, c in (((146.912, 113.940), (147.502, 114.530)), ((147.502, 114.530), (148.2216, 114.530))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(0.3)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("VDD_S12")); t.SetLocked(True); b.Add(t)
# +3.3V at R76.2: a 0.05 mm piece left from the hand edit doubles back on the new track, both inside the pad: it goes.
b.Delete(find_t("+3.3V", (147.6004, 112.1996), (147.565, 112.235)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("done")

"""Step 56: JP3 (VDD_SPL rail select) beside U13, the SPL07 it feeds (Tanapat: "เอา jumper ของแต่ละตัวไปไว้ใกล้กับ sensor ตัวนั้น
อย่างของ U13 ยังอยู่ไกล"). JP3 stood at (156.695, 123.495), 16 mm from U13, VDD_SPL 19.5 mm with 2 vias. Now (143.1, 131.7)
rot 90 (jp_spot.py: nearest spot whose courtyard, pads and in-pad vias are clear), pads 1 VDD_SW / 3 +3.3V with a via in
the pad each as JP1/JP5/JP8 have, pad 2 east then 45 degrees down to (145.222, 133.47), where the old VDD_SPL via stood,
onto the existing lead to U13.10, C52 and C57. Removed: JP3's old leads and their two vias, the VDD_SPL trunk (F.Cu, the
via at (148.35, 129.8), In3, the via at (145.222, 133.47)). usage: KPY jp3_move.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
def find_t(net, L, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or t.GetLayer() != b.GetLayerID(L): continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600: return t
    raise SystemExit("not found %s %s %s %s" % (net, L, a, c))
def find_v(net, x, y):
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and abs(v.GetPosition().x - N(x)) < 600 and abs(v.GetPosition().y - N(y)) < 600: return v
    raise SystemExit("via not found %s %s %s" % (net, x, y))
rm = [find_t("VDD_SW", "F.Cu", (155.795, 123.495), (155.290, 122.990)), find_t("VDD_SW", "F.Cu", (155.290, 122.990), (155.112, 122.990)), find_v("VDD_SW", 155.112, 122.990),
      find_t("+3.3V", "F.Cu", (157.476, 123.376), (157.862, 122.990)), find_t("+3.3V", "F.Cu", (157.862, 122.990), (159.212, 122.990)), find_v("+3.3V", 159.212, 122.990)]
for a, c in (((156.776, 123.576), (156.362, 123.990)), ((156.362, 123.990), (156.362, 124.140)), ((156.362, 124.140), (156.162, 124.340)),
             ((156.162, 124.340), (154.212, 124.340)), ((154.212, 124.340), (153.762, 124.790)), ((153.762, 124.790), (153.762, 125.040)),
             ((153.762, 125.040), (151.762, 127.040)), ((151.762, 127.040), (151.162, 127.040)), ((151.162, 127.040), (148.562, 129.640)),
             ((148.562, 129.640), (148.350, 129.800))):
    rm.append(find_t("VDD_SPL", "F.Cu", a, c))
rm += [find_v("VDD_SPL", 148.350, 129.800), find_t("VDD_SPL", "In3.Cu", (148.350, 129.800), (145.200, 132.950)),
       find_t("VDD_SPL", "In3.Cu", (145.200, 132.950), (145.200, 133.400)), find_v("VDD_SPL", 145.222, 133.470)]
assert len({id(x) for x in rm}) == len(rm)
for x in rm: b.Delete(x)
fp = b.FindFootprintByReference("JP3")
fp.SetPosition(pcbnew.VECTOR2I(N(143.1), N(131.7))); fp.SetOrientationDegrees(90)
pads = {p.GetNumber(): p for p in fp.Pads()}
assert abs(pads["1"].GetPosition().y - N(132.6)) < 2000 and abs(pads["3"].GetPosition().y - N(130.8)) < 2000
for k in ("1", "3"):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pads[k].GetPosition()); v.SetWidth(N(0.5)); v.SetDrill(N(0.3))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); v.SetNet(b.FindNet(pads[k].GetNetname())); v.SetLocked(True); b.Add(v)
for a, c in (((143.1, 131.7), (143.452, 131.7)), ((143.452, 131.7), (145.222, 133.47))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(0.25)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("VDD_SPL")); t.SetLocked(True); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("done: removed %d, JP3 at (143.1, 131.7) rot 90" % len(rm))

"""Step 53, the two notes of the whole check (Tanapat: "แก้").
1. ePaper SCLK and D/C on In3 ran 3.9 / 3.3 mm through the keepout 'bt1-minus-pad' (no plane on any inner layer) at
   x 104.3-104.7: both move east as far as CS (x 105.612, fixed) allows with the old 0.15 mm gaps: SCLK x 104.662 ->
   105.262, D/C x 104.312 -> 104.912 (its edge 0.10 mm outside the keepout). Same lengths; the diagonals below keep
   their lines.
2. In1 GND and In2 +3.3V kept a 0.19 mm2 lobe between USB1.4's leg and the hole west of it, on a 0.034 mm neck: a rule
   area 'usb1-leg-sliver' (no zone fill, In1 and In2 only) takes it out.
usage: KPY fix_notes.py BOARD X1   (X1: east edge of the rule area, mm)"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); X1 = float(sys.argv[2])
N = lambda v: int(round(v * 1e6))
def find_t(net, L, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or t.GetLayer() != b.GetLayerID(L): continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600: return t
    raise SystemExit("not found %s %s %s %s" % (net, L, a, c))
def track(net, L, a, c, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(w)); t.SetLayer(b.GetLayerID(L)); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)
DC, SC, L = "/ePaper D{slash}C", "/ePaper SCLK", "In3.Cu"
rm = [find_t(DC, L, (104.212, 77.140), (104.212, 80.890)), find_t(DC, L, (104.212, 80.890), (104.312, 80.990)),
      find_t(DC, L, (104.312, 80.990), (104.312, 92.590)), find_t(DC, L, (104.312, 92.590), (112.562, 100.840)),
      find_t(SC, L, (104.662, 92.190), (104.662, 78.890)), find_t(SC, L, (113.012, 100.540), (104.662, 92.190))]
track(DC, L, (104.212, 77.140), (104.212, 79.200), 0.15)
track(DC, L, (104.212, 79.200), (104.912, 79.900), 0.15)
track(DC, L, (104.912, 79.900), (104.912, 93.190), 0.20)
track(DC, L, (104.912, 93.190), (112.562, 100.840), 0.20)
track(SC, L, (104.662, 78.890), (105.262, 79.490), 0.20)
track(SC, L, (105.262, 79.490), (105.262, 92.790), 0.20)
track(SC, L, (105.262, 92.790), (113.012, 100.540), 0.20)
for x in rm: b.Delete(x)
assert not any(z.GetIsRuleArea() and z.GetZoneName() == "usb1-leg-sliver" for z in b.Zones())
a = pcbnew.ZONE(b); a.SetIsRuleArea(True)
a.SetDoNotAllowZoneFills(True)
for off in (a.SetDoNotAllowTracks, a.SetDoNotAllowVias, a.SetDoNotAllowPads, a.SetDoNotAllowFootprints): off(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In1_Cu); ls.AddLayer(pcbnew.In2_Cu); a.SetLayerSet(ls)
a.SetZoneName("usb1-leg-sliver")
o = a.Outline(); o.NewOutline()
for x, y in ((147.85, 136.25), (X1, 136.25), (X1, 136.95), (147.85, 136.95)): o.Append(N(x), N(y))
b.Add(a)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("done, rule area to x", X1)

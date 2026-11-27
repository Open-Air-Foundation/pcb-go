"""Step 50: one net routed twice side by side, and same-net copper doubled. usage: KPY twins_fix.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
N = lambda v: int(round(v * 1e6))
def find_t(net, L, a, c, w=None):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or b.GetLayerName(t.GetLayer()) != L: continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600:
                if w is None or abs(t.GetWidth() - N(w)) < 1000: return t
    raise SystemExit("not found %s %s %s %s" % (net, L, a, c))
def find_v(net, x, y):
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == net and abs(v.GetPosition().x - N(x)) < 600 and abs(v.GetPosition().y - N(y)) < 600: return v
    raise SystemExit("via not found %s %s %s" % (net, x, y))
def track(net, L, a, c, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(w)); t.SetLayer(b.GetLayerID(L)); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)
rm = []
# 1. SDA: U14's branch left U13.4 on F.Cu round below U13, came up through a via at (147.622,134.24) and ran back west on
#    B.Cu 0.2 mm beside the trunk from SGP41. Now it leaves the trunk's via at U13.4 (145.7216,135.1775) on B.Cu.
for a, c in (((145.6718, 135.7398), (145.8720, 135.9400)), ((145.8720, 135.9400), (146.0720, 136.1400)), ((146.0720, 136.1400), (147.2220, 136.1400)),
             ((147.2220, 136.1400), (147.6220, 135.7400)), ((147.6220, 135.7400), (147.6220, 134.2400))):
    rm.append(find_t("/SDA", "F.Cu", a, c))
rm.append(find_v("/SDA", 147.6220, 134.2400))
rm.append(find_t("/SDA", "B.Cu", (147.6220, 134.2400), (147.4220, 134.4400)))
rm.append(find_t("/SDA", "B.Cu", (147.4220, 134.4400), (144.0220, 134.4400)))
track("/SDA", "B.Cu", (145.7216, 135.1775), (144.9841, 134.4400), 0.2)
track("/SDA", "B.Cu", (144.9841, 134.4400), (144.0220, 134.4400), 0.2)
# 2. SCL at U4.7: two leads up to two vias 0.45 mm apart; the one at (113.37,122.27) goes, its B.Cu run west starts at the other.
rm.append(find_v("/SCL", 113.37, 122.27))
rm.append(find_t("/SCL", "F.Cu", (113.37, 122.27), (113.37, 122.67)))
rm.append(find_t("/SCL", "F.Cu", (113.37, 122.67), (113.67, 122.97)))
rm.append(find_t("/SCL", "B.Cu", (113.37, 122.27), (107.92, 127.72)))
track("/SCL", "B.Cu", (113.8216, 121.6), (113.8216, 121.8184), 0.2)
track("/SCL", "B.Cu", (113.8216, 121.8184), (107.92, 127.72), 0.2)
# 2b. the two hand-drawn joins there, straightened: SCL's 2-um jog at (113.82,122.17) (read as a 45-degree wedge) and SDA's
#     via stub, which met the horizontal run at 45 degrees; it now drops straight onto it.
for a, c in (((113.8216, 121.6), (113.8216, 122.1684)), ((113.8216, 122.1684), (113.82, 122.17)), ((113.82, 122.17), (113.82, 122.82)),
             ((113.82, 122.82), (113.67, 122.97))):
    rm.append(find_t("/SCL", "F.Cu", a, c))
track("/SCL", "F.Cu", (113.8216, 121.6), (113.8216, 122.8184), 0.2)
track("/SCL", "F.Cu", (113.8216, 122.8184), (113.67, 122.97), 0.2)
for a, c in (((114.4616, 125.03), (114.4711, 125.0395)), ((114.4711, 125.0395), (114.4711, 125.4095)), ((114.4711, 125.4095), (114.4916, 125.43)),
             ((113.7916, 125.43), (114.4916, 125.43)), ((114.4916, 125.43), (116.2016, 125.43))):
    rm.append(find_t("/SDA", "F.Cu", a, c))
track("/SDA", "F.Cu", (114.4616, 125.03), (114.4616, 125.43), 0.2)
track("/SDA", "F.Cu", (113.7916, 125.43), (114.4616, 125.43), 0.2)
track("/SDA", "F.Cu", (114.4616, 125.43), (116.2016, 125.43), 0.2)
# 3. doubled copper: a piece lying on another lead of its net, or wholly in its pad joining nothing
dup = [("GND", "F.Cu", (160.47, 84.62), (160.10, 84.62)), ("GND", "F.Cu", (160.10, 84.62), (159.85, 84.87)),   # C82.2 old stub
       ("GND", "F.Cu", (117.597, 133.075), (117.922, 133.400)),        # Q4.2
       ("GND", "F.Cu", (108.352, 144.260), (108.222, 144.130)),        # C39.1
       ("GND", "F.Cu", (145.722, 134.130), (146.222, 134.130)),        # U13.9-8, inside the lead 9-8-via
       ("GND", "B.Cu", (143.828, 67.156), (144.062, 67.390)), ("GND", "B.Cu", (143.910, 67.320), (143.800, 67.210)),  # C68.1
       ("/RESE", "F.Cu", (139.306, 68.996), (139.062, 69.240)),        # R43.2
       ("/SW", "F.Cu", (151.900, 117.965), (152.850, 117.965)),        # U5.16
       ("/ePaper RES", "F.Cu", (110.157, 95.995), (109.977, 95.815)),  # U17.4
       ("VDD_SGP", "B.Cu", (154.167, 135.060), (154.432, 135.060)),    # U10.5
       ("GND", "F.Cu", (151.900, 118.365), (152.850, 118.365)), ("GND", "F.Cu", (152.350, 118.390), (152.375, 118.365)),  # U5.15
       ("+3.3V", "F.Cu", (137.950, 59.950), (137.950, 59.900)),        # JP5.3
       ("+3.3V", "B.Cu", (133.120, 67.580), (133.120, 67.000)),        # FPC1.15
       ("/SDA", "F.Cu", (112.312, 98.265), (112.263, 98.265)),         # U17.13
       ("/SCL", "F.Cu", (111.575, 99.002), (111.575, 98.953)),         # U17.12
       ("/PREVGL", "B.Cu", (137.155, 67.615), (137.120, 67.580)),      # FPC1.23
       ("/SCLK", "F.Cu", (114.765, 107.285), (114.715, 107.285)),      # R63.1
       ("/VCOM", "B.Cu", (137.620, 69.870), (137.620, 69.820)),        # FPC1.24
       ("/ePaper RES", "B.Cu", (130.620, 69.870), (130.620, 69.820))]  # FPC1.10
for n, L, a, c in dup:
    rm.append(find_t(n, L, a, c))
assert len(set(id(x) for x in rm)) == len(rm)
for x in rm: b.Delete(x)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("removed %d" % len(rm))

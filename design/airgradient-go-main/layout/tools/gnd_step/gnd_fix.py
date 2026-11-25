"""Lead ends the router left at odd angles, a few loops, one via near VDD_BAK and one near a pad, redrawn (group 'gnd'):
each lead becomes one straight or 45-degree piece from inside the pad to its via, or pad-to-pad where two GND pads stand
side by side. usage: KPY gnd_fix.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "gnd")
items = list(g.GetItems())
L = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
def gone_t(a, c):
    hit = [t for t in items if t.GetClass() == "PCB_TRACK" and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("track", a, c, len(hit))
    items.remove(hit[0]); b.Delete(hit[0])
def gone_v(p):
    hit = [t for t in items if t.GetClass() == "PCB_VIA" and R(t.GetPosition()) == p]
    assert len(hit) == 1, ("via", p)
    items.remove(hit[0]); b.Delete(hit[0])
def track(pts, w, layer="F"):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(L[layer])
        t.SetNet(b.FindNet("GND")); t.SetLocked(True); b.Add(t); g.AddItem(t)
def via(x, y, d, h):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(d)); v.SetDrill(nm(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet("GND")); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
# C68.1 and C69.1 (bottom side): pad to pad, then C69.1 at 45 degrees to a via 0.24 mm clear of VDD_BAK on F.Cu
for a, c in (((144.062, 67.39), (144.412, 67.74)), ((144.412, 67.74), (145.062, 67.74)), ((144.744, 67.21), (144.962, 67.44)),
             ((144.962, 67.44), (144.962, 67.49)), ((144.962, 67.49), (145.062, 67.74))): gone_t(a, c)
gone_v((145.062, 67.74)); via(145.25, 67.716, 0.4, 0.2)
track([(143.774, 67.21), (144.744, 67.21), (145.25, 67.716)], 0.3, "B")
# U4.63
gone_t((121.52, 122.97), (121.912, 122.54)); gone_t((121.912, 122.54), (122.212, 122.54))
track([(121.52, 122.97), (121.95, 122.54), (122.212, 122.54)], 0.3)
# U26.10, U26.9 (big tabs): one straight piece from inside the tab
gone_t((116.425, 106.005), (115.662, 105.19)); gone_t((115.662, 105.19), (115.362, 105.19)); track([(115.9, 105.19), (115.362, 105.19)], 0.3)
gone_t((116.425, 97.705), (115.662, 96.69)); gone_t((115.662, 96.69), (115.362, 96.69)); gone_v((115.362, 96.69))
via(115.362, 96.85, 0.4, 0.2); track([(115.9, 96.85), (115.362, 96.85)], 0.3)
# CN1.6, CN1.7: one 45-degree piece from inside the tab
gone_t((135.492, 108.752), (135.062, 107.74)); gone_t((135.062, 107.74), (134.762, 107.74)); track([(135.192, 108.17), (134.762, 107.74)], 0.3)
gone_t((141.892, 108.752), (141.462, 107.74)); gone_t((141.462, 107.74), (141.162, 107.74)); track([(141.592, 108.17), (141.162, 107.74)], 0.3)
# U22.7 (not fitted)
for a, c in (((149.11, 100.0), (148.762, 99.84)), ((148.762, 99.84), (148.762, 99.79)), ((148.762, 99.79), (148.637, 99.665))): gone_t(a, c)
track([(148.887, 99.915), (148.637, 99.665)], 0.15)
# U14: 6-5 and 8-7 pad to pad, 5 and 7 to their vias; 3 to C57.1, C57.1-C52.1 pad to pad, C57.1 down into the via
for a, c in (((141.152, 133.9), (141.287, 133.64)), ((141.287, 133.64), (141.512, 133.64)), ((141.512, 133.64), (141.652, 133.9)),
             ((141.652, 133.9), (141.787, 133.64)), ((141.787, 133.64), (141.787, 133.59)), ((141.787, 133.59), (141.912, 133.465)),
             ((140.522, 134.03), (140.337, 133.865)), ((140.337, 133.865), (140.337, 133.64)), ((140.522, 134.53), (140.262, 134.365)),
             ((140.262, 134.365), (140.262, 134.165)), ((140.262, 134.165), (140.522, 134.03)),
             ((143.172, 134.94), (143.462, 134.89)), ((143.462, 134.89), (143.512, 134.89)), ((143.512, 134.89), (143.172, 134.94)),
             ((144.092, 134.94), (143.762, 135.09)), ((143.762, 135.09), (143.562, 135.09)), ((143.562, 135.09), (143.162, 135.49))): gone_t(a, c)
track([(141.152, 133.9), (141.652, 133.9)], 0.15); track([(141.652, 133.9), (141.652, 133.725), (141.912, 133.465)], 0.15)
track([(140.522, 134.53), (140.522, 134.03)], 0.15); track([(140.522, 134.03), (140.522, 133.825), (140.337, 133.64)], 0.15)
track([(143.172, 134.94), (144.092, 134.94)], 0.3); track([(143.162, 135.2), (143.162, 135.49)], 0.3)
# C17.1 - C21.1 pad to pad, C21.1 into the via
for a, c in (((108.912, 124.79), (108.912, 124.89)), ((109.152, 125.41), (108.862, 125.09)), ((108.912, 124.89), (109.152, 124.49)),
             ((108.862, 125.09), (108.562, 125.09)), ((109.152, 124.49), (108.912, 124.79))): gone_t(a, c)
track([(109.152, 124.49), (109.152, 125.41)], 0.3); track([(108.962, 125.49), (108.562, 125.09)], 0.3)
# C50.1 straight east through R77.2 (it joins that pad too); R77.2's own triangle goes
for a, c in (((149.182, 114.53), (149.462, 114.34)), ((149.462, 114.34), (151.162, 114.34)), ((151.162, 114.215), (150.875, 114.455)),
             ((150.875, 114.455), (151.137, 114.215)), ((151.137, 114.215), (151.162, 114.215))): gone_t(a, c)
track([(149.3, 114.34), (151.162, 114.34)], 0.15)
# U15.3: via 0.1 mm from the pad and 0.35 mm from the SYS strip's outline on In2
for a, c in (((138.142, 114.98), (138.412, 115.065)), ((138.412, 115.065), (138.412, 115.115)), ((138.412, 115.115), (138.537, 115.24))): gone_t(a, c)
gone_v((138.537, 115.24)); via(138.55, 115.3, 0.3, 0.15); track([(138.142, 114.98), (138.23, 114.98), (138.55, 115.3)], 0.15)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("leads redrawn")

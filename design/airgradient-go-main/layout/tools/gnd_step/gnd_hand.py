"""GND by hand where a pattern is wanted (group 'gnd'):
U4 (ESP32-C5-MINI-1): vias in the gaps of the 3 x 3 EPAD as the module datasheet's land pattern shows (v1.4 Fig. 11-1, "via
for thermal pad"); its EPAD is one copper, this footprint has nine pads, so a 0.3 mm track through each row joins them and
the row's two 0.3/0.15 gap vias (the six vias of the vertical gaps would close loops: left out); the west column (pads 46-60, beside the antenna keepout, which ends at x 106.77) on a 0.3 mm
spine at x 108.55 under the module with a 0.4/0.2 via at every second pad; corner pads 65 and 62 joined to 46 and 60
inside the column, 62-1-2 along the south row with a via between 1 and 2, 42 and 43 each a via south of the pad.
U17 (TCA6408A VQFN-16): pins 6 and 16 into the exposed pad; no via of its own (U17 stands inside the In2 pour
'bat-return', /CELL-): pin 6 runs out west to the BMS GND via at (107.75, 98.3).
U20 (LP5036, bottom side): pin 37 to a via at the exposed pad's corner as the routed board had for pin 46, and six
0.3/0.15 vias in the exposed pad (2.8 x 3.8 mm; the routed board had a B.Cu pour instead).
usage: KPY gnd_hand.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
g = next((g for g in b.Groups() if g.GetName() == "gnd"), None)
if g is None:
    g = pcbnew.PCB_GROUP(b); g.SetName("gnd"); b.Add(g)
net = b.FindNet("GND")
def track(pts, w, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer)
        t.SetNet(net); t.SetLocked(True); b.Add(t); g.AddItem(t)
def via(x, y, d=0.4, h=0.2):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(d)); v.SetDrill(nm(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
# U4 EPAD gaps
X, Y = (112.87, 114.52, 116.17), (114.32, 115.97, 117.62)
for y in Y:                                                  # the nine pads are separate copper here: a 0.3 mm track
    for x0, x1 in zip(X, X[1:]): via((x0 + x1) / 2, y, 0.3, 0.15)   # through each row joins them and its two gap vias
    track([(X[0], y), ((X[0] + X[1]) / 2, y), (X[1], y), ((X[1] + X[2]) / 2, y), (X[2], y)], 0.3)
# U4 west column
col = [110.02, 110.87, 111.72, 113.42, 114.27, 115.12, 115.97, 116.82, 117.67, 118.52, 119.37, 120.22, 121.07]
SX = 108.55
spine = [110.02, 110.87, 111.72, 112.57, 113.42, 114.27, 115.12, 115.97, 116.82, 117.67, 118.52, 119.37, 120.22, 121.07]   # 60 joins via 62
track([(SX, y) for y in spine], 0.3)                         # split at every row: stubs meet track ends
for y in col: track([(107.52, y), (SX, y)], 0.3)
for y in (110.02, 111.72, 114.27, 115.97, 117.67, 119.37, 121.07): via(SX, y)
track([(107.52, 108.97), (107.52, 110.02)], 0.3)             # 65 - 46
track([(107.52, 121.92), (107.52, 122.97)], 0.3)             # 60 - 62
track([(107.52, 122.97), (108.57, 122.97), (108.995, 122.97), (109.42, 122.97)], 0.3)   # 62 - 1 - 2
track([(108.995, 122.97), (108.995, 122.05)], 0.3); via(108.995, 122.05)
for x in (110.27, 111.12): track([(x, 108.97), (x, 109.9)], 0.3); via(x, 109.9)
# U17
track([(109.388, 97.265), (110.4, 97.265)], 0.2)
track([(112.263, 96.765), (111.513, 96.765), (111.263, 97.015)], 0.2)
track([(109.388, 97.265), (108.783, 97.265), (107.75, 98.3)], 0.2)  # pin 6 out to the BMS GND via: U17 stands in bat-return (In2)
# U20 (B.Cu)
track([(145.919, 67.63), (145.95, 67.61), (147.05, 67.61), (147.25, 67.41), (147.292, 67.38)], 0.15, pcbnew.B_Cu); via(147.292, 67.38, 0.5, 0.3)
for x in (147.882, 148.882, 149.882):
    for y in (65.33, 66.33): via(x, y, 0.3, 0.15)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("hand GND in")

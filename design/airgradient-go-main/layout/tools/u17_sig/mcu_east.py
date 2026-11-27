"""MCU_TX and MCU_RX from the neck north of BT1's screw to their F.Cu lanes down the east strip, by hand (2026-11-26).
They replace the B.Cu diagonal under AE1 that the ESP32 step laid (MCU_RX was 0.25 mm from the feed pad; R-V3-31 asks
2.0 mm on every layer). SCL and SDA keep the neck's F.Cu lanes and MOSI its B.Cu lane hugging the screw, as before.
B.Cu, 0.12 mm, 0.11 mm gaps, both lanes north-east of MOSI (0.27 / 0.50 mm off its centre line): from vias at (154.00, 64.00) (TX) / (154.35, 63.20) (RX) down
east of U20 (0.15 mm from the GND via of L5 at (153.55, 66.92)), east along y 69.470 / 69.240, parallel to MOSI's bend, then east between AE1's clear area (pad bottom y 68.77 + 2.0) and LED4's
pads (top y 71.40) at y 71.15 (TX) / 70.90 (RX), down x 160.30 / 160.55 east of LED4, vias, and F.Cu into the strip's tops
(159.26, 78.69) / (159.71, 78.74) that the corner rip left. Turns are 45 degrees. Worked out before drawing: RX's bend
2.05 mm from AE1.1, the east run 2.07 mm; 0.19 mm to LED4 and the +3.3V via at (158.80, 71.60); 0.11 mm to MOSI, whose
vertical piece is 0.2 mm wide (a first draw at 0.15 mm and 0.25 mm off MOSI came 0.074 mm from that piece's end: DRC).
RX is the outer lane all the way (north, then east), as U18's pins 2 (RX) above 3 (TX) and the strip's lanes (TX west)
ask; from the west under U20 TX cannot come in (R47/R48 and MOSI). The router joins U18 pins 2/3 to the two top vias on F.Cu. usage: KPY mcu_east.py BOARD [GROUP]"""
import sys

import pcbnew

W, WB = 0.15, 0.12      # F.Cu pieces 0.15; the B.Cu lanes 0.12, the width of the earlier board's LED4 lanes in this corner
B = {
    "/MCU_TX": [(154.000, 64.000), (154.000, 69.220), (154.250, 69.470), (156.072, 69.470), (157.752, 71.150), (160.050, 71.150), (160.300, 71.400), (160.300, 75.000), (159.800, 75.500)],
    "/MCU_RX": [(154.350, 63.200), (154.350, 68.990), (154.600, 69.240), (156.167, 69.240), (157.827, 70.900), (160.300, 70.900), (160.550, 71.150), (160.550, 76.500), (160.050, 77.000)],
}
F = {
    "/MCU_TX": [(159.800, 75.500), (159.500, 75.800), (159.500, 78.450), (159.260, 78.690)],
    "/MCU_RX": [(160.050, 77.000), (160.050, 78.400), (159.710, 78.740)],
}
VIAS = {"/MCU_TX": [(159.800, 75.500), (154.000, 64.000)], "/MCU_RX": [(160.050, 77.000), (154.350, 63.200)]}
b = pcbnew.LoadBoard(sys.argv[1])
grp = None
if len(sys.argv) > 2:
    grp = next((g for g in b.Groups() if g.GetName() == sys.argv[2]), None)
    if grp is None:
        grp = pcbnew.PCB_GROUP(b); grp.SetName(sys.argv[2]); b.Add(grp)
mm = lambda x, y: pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))


def add(o):
    b.Add(o)
    if grp: grp.AddItem(o)


for layer, paths, w in ((pcbnew.B_Cu, B, WB), (pcbnew.F_Cu, F, W)):
    for net, pts in paths.items():
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(mm(*a)); t.SetEnd(mm(*c)); t.SetWidth(int(w * 1e6)); t.SetLayer(layer)
            t.SetNet(b.FindNet(net)); add(t)
for net, p in ((n, q) for n, qs in VIAS.items() for q in qs):
    v = pcbnew.PCB_VIA(b); v.SetPosition(mm(*p)); v.SetWidth(300000); v.SetDrill(150000); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("MCU east part by hand: vias (154.00, 64.00)/(154.35, 63.20), B.Cu down and through the neck, x 160.30/160.55, vias, F.Cu to the strip")

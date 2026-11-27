"""U20's LED1/LED2 outputs (pins 1-6) dropped to In2 right at the chip (2026-11-26, LED step; Tanapat chose In2 for LED1/LED2,
"In2 แบบบอร์ดเดิม"). Pins 1-6 stand at 0.4 mm pitch on U20's top row (B.Cu, x 146.48-148.48, y 63.37). Each gets a
0.15 mm stub north to a 0.3/0.15 via in two staggered rows: pins 1, 3, 5 at y 62.60, pins 2, 4, 6 at y 62.20. Clearances:
0.205 mm from the vias to the pads, 0.175 mm from each stub to the next row's vias, 0.27 mm between vias. LED3's lines
(pins 7-9) then pass north of the rows to LED3, and LED1/LED2 go west on In2. usage: KPY fanout.py BOARD"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
nm = lambda v: int(round(v * 1e6))
P = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
u20 = b.FindFootprintByReference("U20")
for p in u20.Pads():
    if p.GetNumber() not in ("1", "2", "3", "4", "5", "6"):
        continue
    n = int(p.GetNumber()); c = p.GetPosition(); x = c.x / 1e6
    vy = 62.60 if n % 2 else 62.20
    t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(P(x, vy)); t.SetWidth(150000); t.SetLayer(pcbnew.B_Cu); t.SetNet(p.GetNet()); b.Add(t)
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, vy)); v.SetWidth(300000); v.SetDrill(150000); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(p.GetNet()); v.SetIsFree(True); b.Add(v)
    print("U20.%d %-10s via (%.3f, %.2f)" % (n, p.GetNetname(), x, vy))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)

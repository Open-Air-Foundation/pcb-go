"""MCU_TX off the B.Cu north of U20 (2026-11-26, LED step). The U17 step ran MCU_TX on B.Cu at y 62.69, right over U20's
top pad row, which carries the twelve LED outputs; they had no way out. MCU_TX now runs on F.Cu round U18's top, beside
MCU_RX, as a pair: RX the outer lane (y 60.39, was 60.64), TX the inner (y 60.64), 0.15 mm, 0.1 mm gaps at least.
The pair turns south-east past U18 pin 18 to the vias at the head of their B.Cu lanes east of U20: (154.35, 63.20) RX,
as before, and (154.00, 64.128) TX, new. Clearances worked out: 0.17 mm to U18 pins 1/2/18, 0.29 mm to the +3.3V via at
(146.2, 61.25), 0.13 mm between the two lanes' diagonals. usage: KPY mcu_top.py BOARD"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
nm = lambda v: int(round(v * 1e6))
P = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
at = lambda p, q: abs(p.x - nm(q[0])) <= 2000 and abs(p.y - nm(q[1])) <= 2000
KILL_T = [
    ("/MCU_TX", "F.Cu", (142.862, 62.690), (142.050, 63.502)), ("/MCU_TX", "B.Cu", (152.562, 62.690), (142.862, 62.690)),
    ("/MCU_TX", "B.Cu", (153.812, 63.940), (152.562, 62.690)), ("/MCU_TX", "B.Cu", (153.812, 63.940), (154.000, 64.128)),
    ("/MCU_RX", "F.Cu", (143.812, 60.640), (142.049, 62.403)), ("/MCU_RX", "F.Cu", (152.062, 60.640), (143.812, 60.640)),
    ("/MCU_RX", "F.Cu", (154.262, 62.840), (152.062, 60.640)), ("/MCU_RX", "F.Cu", (154.262, 63.112), (154.262, 62.840)),
    ("/MCU_RX", "F.Cu", (154.350, 63.200), (154.262, 63.112)), ("/MCU_RX", "F.Cu", (142.049, 62.403), (141.502, 62.403)),
]
KILL_V = [("/MCU_TX", (142.862, 62.690))]
kill = []
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        if any(n == kn and at(t.GetPosition(), q) for kn, q in KILL_V): kill.append(t)
    elif t.GetClass() == "PCB_TRACK":
        L = b.GetLayerName(t.GetLayer())
        if any(n == kn and L == kl and ((at(t.GetStart(), a) and at(t.GetEnd(), c)) or (at(t.GetStart(), c) and at(t.GetEnd(), a))) for kn, kl, a, c in KILL_T):
            kill.append(t)
assert len(kill) == len(KILL_T) + len(KILL_V), (len(kill), sorted((k.GetNetname(), k.GetClass()) for k in kill))
for k in kill:
    b.Delete(k)
c2 = [p for p in b.FindFootprintByReference("U18").Pads() if p.GetNumber() == "2"][0].GetPosition()   # RX from pin 2's exact centre
cx, cy = c2.x / 1e6, c2.y / 1e6
ADD = [
    ("/MCU_RX", [(cx, cy), (142.049, cy), (142.049 + (cy - 60.390), 60.390), (152.300, 60.390), (154.350, 62.440), (154.350, 63.200)]),
    ("/MCU_TX", [(142.050, 63.502), (144.912, 60.640), (152.150, 60.640), (154.000, 62.490), (154.000, 64.128)]),
]
for net, pts in ADD:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(150000); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); b.Add(t)
v = pcbnew.PCB_VIA(b); v.SetPosition(P(154.000, 64.128)); v.SetWidth(300000); v.SetDrill(150000); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
v.SetNet(b.FindNet("/MCU_TX")); v.SetIsFree(True); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("MCU pair round U18's top on F.Cu: %d pieces out, 9 tracks and 1 via in" % len(kill))

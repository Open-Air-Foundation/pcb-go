"""The load switch's last nets by hand (2026-11-26): Net-(U25-R1/C1) (C89.1, R76.1, U25.6) and Net-(U25-R2) (U25.1, R77.1).
Why the copper round U25 moves:
- C89.1 was walled in on F.Cu: +3.3V ran U25.4 -> R76.2 -> JP4.3 straight through the column, VDD_SW to C89.2 above.
  No via fits under the column (U16's B.Cu pads 2-4 cover x 146.62-149.12), and In2 under U25 is Pack+, not +3.3V.
  The one via row there is y 110.17-110.96, between U16 pads 4 and 3, where In2 is the +3.3V plane. So U25.4 gets its own
  plane via at (148.20, 110.54), and the piece R76.2 -> JP4.3 goes (JP4.3 keeps its plane via at (146.16, 110.89)).
  C89.1 then runs west of the column to R76.1, and R76.1 runs straight to U25.6.
- R76.1 -> U25.6 is blocked by EN_SW's via at (148.16, 113.10), which the U17 step put between them. EN_SW now leaves U25.5
  east under U25's body to a via at (150.40, 112.305) and B.Cu onto its old run west (y 113.04). For that, VDD_S12's F.Cu
  run under U25 goes: VDD_S12 drops to its B.Cu run at a new via (150.049, 113.49), 0.5/0.3; the F.Cu run to C50.2 and
  JP4.2 joins there.
- R2: the GND track R77.2 -> via (152.24, 113.87) crossed between U25.1 and R77.1. It goes, and C50.1/R77.2's GND line
  gets a via at (150.20, 114.00), 45 degrees into R77.2's centre. Not on the line itself: In2 there is PMID's 0.5 mm strip,
  and a via at (150.20, 114.53) cut it (DRC: PMID unconnected).
usage: KPY ls_finish.py BOARD"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
nm = lambda v: int(round(v * 1e6))
P = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
at = lambda p, q: abs(p.x - nm(q[0])) <= 2000 and abs(p.y - nm(q[1])) <= 2000

KILL_T = [  # net, layer, a, c
    ("/EN_SW", "F.Cu", (149.015, 112.305), (148.360, 112.305)), ("/EN_SW", "F.Cu", (148.360, 112.305), (148.160, 112.505)),
    ("/EN_SW", "F.Cu", (148.160, 112.505), (148.160, 113.100)), ("/EN_SW", "B.Cu", (148.160, 113.100), (148.100, 113.040)),
    ("+3.3V", "F.Cu", (146.632, 112.920), (147.317, 112.235)), ("+3.3V", "F.Cu", (147.317, 112.235), (147.565, 112.235)),
    ("+3.3V", "F.Cu", (146.200, 112.920), (146.632, 112.920)),
    ("VDD_S12", "F.Cu", (153.012, 110.540), (151.212, 110.540)), ("VDD_S12", "F.Cu", (151.212, 110.540), (149.862, 111.890)),
    ("VDD_S12", "F.Cu", (149.862, 111.890), (149.862, 113.677)), ("VDD_S12", "F.Cu", (149.862, 113.677), (149.649, 113.890)),
    ("GND", "F.Cu", (150.875, 114.455), (151.465, 113.865)), ("GND", "F.Cu", (151.465, 113.865), (152.237, 113.865)),
]
KILL_V = [("/EN_SW", (148.160, 113.100)), ("GND", (152.237, 113.865))]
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

ADD = [  # net, layer, width, points
    ("/EN_SW", pcbnew.F_Cu, 0.15, [(149.015, 112.305), (150.400, 112.305)]),
    ("/EN_SW", pcbnew.B_Cu, 0.20, [(150.400, 112.305), (149.665, 113.040), (148.100, 113.040)]),
    ("+3.3V", pcbnew.F_Cu, 0.30, [(149.015, 111.355), (148.200, 110.540)]),
    ("VDD_S12", pcbnew.F_Cu, 0.30, [(150.049, 113.490), (149.649, 113.890)]),
    ("Net-(U25-R1{slash}C1)", pcbnew.F_Cu, 0.15, [(147.565, 111.285), (147.150, 111.285), (146.950, 111.485), (146.950, 112.500), (147.565, 113.115), (147.565, 113.255)]),
    ("Net-(U25-R1{slash}C1)", pcbnew.F_Cu, 0.20, [(147.565, 113.255), (149.015, 113.255)]),
    ("Net-(U25-R2)", pcbnew.F_Cu, 0.20, [(151.715, 113.255), (151.715, 114.275), (151.895, 114.455)]),
    ("GND", pcbnew.F_Cu, 0.15, [(150.200, 114.000), (150.655, 114.455), (150.875, 114.455)]),
]
VIAS = [("/EN_SW", (150.400, 112.305), 0.30, 0.15), ("+3.3V", (148.200, 110.540), 0.30, 0.15),
        ("VDD_S12", (150.049, 113.490), 0.50, 0.30), ("GND", (150.200, 114.000), 0.30, 0.15)]
for net, layer, w, pts in ADD:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t)
for net, (x, y), d, h in VIAS:
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(nm(d)); v.SetDrill(nm(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("load switch: %d pieces out, %d tracks and %d vias in" % (len(kill), sum(len(p) - 1 for *_, p in ADD), len(VIAS)))

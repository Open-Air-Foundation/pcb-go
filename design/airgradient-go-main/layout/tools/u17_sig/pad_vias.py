"""Vias at the centres of pads, 0.3/0.15 mm, so a net can leave a boxed-in pad straight down to an inner layer (rule 7
accepts a via at a pad's centre: the order says filled and capped). U17's pads are 0.25 x 0.88 mm at 0.5 mm pitch: the
via's ring stands 0.025 mm past the pad's sides and 0.225 mm from the next pads. With U25: EN_SW's escape from U25 pin 5,
which +3.3V, VDD_S12 and R76 close in on F.Cu: 0.15 mm from the pad's centre west, 45 degrees, down x 148.16 to a via at
(148.16, 113.10), between R76 (0.125 mm), U25 pin 6 (0.155 mm) and U16's B.Cu pads 3 and 2 (0.245 mm each).
usage: KPY pad_vias.py BOARD GROUP REF.PAD [REF.PAD ...] [U25]"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
gname = sys.argv[2]
grp = next((g for g in b.Groups() if g.GetName() == gname), None)
if grp is None:
    grp = pcbnew.PCB_GROUP(b); grp.SetName(gname); b.Add(grp)
mm = lambda x, y: pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))


def via(pos, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pos); v.SetWidth(300000); v.SetDrill(150000); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net); v.SetIsFree(False); b.Add(v); grp.AddItem(v)


for arg in sys.argv[3:]:
    if arg == "U25":
        net = b.FindNet("/EN_SW")
        pts = [(149.015, 112.305), (148.360, 112.305), (148.160, 112.505), (148.160, 113.100)]
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(mm(*a)); t.SetEnd(mm(*c)); t.SetWidth(150000); t.SetLayer(pcbnew.F_Cu); t.SetNet(net)
            b.Add(t); grp.AddItem(t)
        via(mm(148.16, 113.10), net)
        print("U25.5: stub and via at (148.160, 113.100)")
        continue
    ref, num = arg.split(".")
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
    via(p.GetPosition(), p.GetNet())
    print("%s: via at its centre (%.3f, %.3f) %s" % (arg, p.GetPosition().x / 1e6, p.GetPosition().y / 1e6, p.GetNetname()))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)

"""Compare all copper of two boards: tracks, vias (net, layer, ends, width), zones (name, net, layer, outline, fill area).
usage: KPY same_copper.py A B"""
import sys
from collections import Counter
import pcbnew


def key(b):
    tr = Counter(); zs = Counter()
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            tr[("V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue())] += 1
        else:
            a, c = sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
            tr[("T", t.GetNetname(), t.GetLayer(), a, c, t.GetWidth())] += 1
    for z in b.Zones():
        o = z.Outline(); pts = tuple((o.CVertex(i).x, o.CVertex(i).y) for i in range(o.FullPointCount()))
        z.CalculateFilledArea()
        zs[(z.GetZoneName(), z.GetNetname(), tuple(z.GetLayerSet().Seq()), pts, round(z.GetFilledArea() / 1e9))] += 1
    return tr, zs


A, B = key(pcbnew.LoadBoard(sys.argv[1])), key(pcbnew.LoadBoard(sys.argv[2]))
for name, a, b in (("tracks/vias", A[0], B[0]), ("zones", A[1], B[1])):
    print(name, "only in A:", sum((a - b).values()), "only in B:", sum((b - a).values()))
    for k in list((a - b).keys())[:5]: print("   A", k[:6])
    for k in list((b - a).keys())[:5]: print("   B", k[:6])

"""Copper B has that A has not (and the reverse), with each added item's group, for a replay. usage: KPY diff_dump2.py A B OUT.json"""
import sys, json
import pcbnew
A, B = pcbnew.LoadBoard(sys.argv[1]), pcbnew.LoadBoard(sys.argv[2])
def items(b):
    out = {}
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            k = ("V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue())
        else:
            k = ("T", t.GetNetname(), b.GetLayerName(t.GetLayer()), (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y), t.GetWidth())
        out[k] = t
    return out
ia, ib = items(A), items(B)
rm = [list(k) for k in ia if k not in ib]
add = [list(k) + [ib[k].GetParentGroup().GetName() if ib[k].GetParentGroup() else ""] for k in ib if k not in ia]
json.dump({"remove": rm, "add": add}, open(sys.argv[3], "w"), indent=0)
from collections import Counter
print("remove %d, add %d" % (len(rm), len(add)), Counter(a[-1] for a in add), Counter(r[1] for r in rm))

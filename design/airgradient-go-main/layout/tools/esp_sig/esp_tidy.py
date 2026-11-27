"""Tidy after the router and pad_centres.py, group 'esp-sig': pieces wholly inside a pad joined to nothing else (slivers),
dead stubs inside a pad whose track already reaches its centre (spurs), and U17.1's 90-degree turn at the pad edge
(EXP_RST from its via: now 45 degrees to the pad's row, then into the centre). Then run pad_centres.py again.
usage: [GROUP=esp-sig] KPY esp_tidy.py BOARD   (the U17.1 fix only for group esp-sig)"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "angles"))
import pcbnew
import geom
import fix_angles_core as core
from geom import V

path = sys.argv[1]
B = geom.Board(path)
b = B.b
near = lambda p, q: math.dist(p, q) < 0.003
import os
GROUP = os.environ.get("GROUP", "esp-sig")
grp = next((g for g in b.Groups() if g.GetName() == GROUP), None)
if grp is None:
    grp = pcbnew.PCB_GROUP(b); grp.SetName(GROUP); b.Add(grp)
mine = {i.m_Uuid.AsString() for i in grp.GetItems()}
B.nodes()
kill = []
for s in B.segs:
    if s.item.m_Uuid.AsString() not in mine:
        continue
    na, nb = B.node(s, s.a), B.node(s, s.b)
    for p in B.pads_by[(s.net, s.layer)]:
        poly = p.GetEffectivePolygon(s.layer)
        if not (poly.Contains(V(s.a)) or poly.Contains(V(s.b))):
            continue
        c = (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
        ends = [(s.a, na, s.b, nb), (s.b, nb, s.a, na)]
        if len(na.segs) == 1 and len(nb.segs) == 1 and not na.mid and not nb.mid and poly.Contains(V(s.a)) and poly.Contains(V(s.b)) \
                and not any(math.dist(e, v) <= r for e in (s.a, s.b) for v, r in B.vias_by[s.net]):
            kill.append((s, "sliver", p))
            break
        for e, ne, f, nf in ends:
            if len(ne.segs) == 1 and not ne.mid and poly.Contains(V(e)) and math.dist(e, c) > 0.011 and math.dist(f, c) <= 0.011 \
                    and len(nf.segs) + len(nf.mid) >= 2 and not any(math.dist(e, v) <= r for v, r in B.vias_by[s.net]):
                kill.append((s, "spur", p))
                break
        else:
            continue
        break
for s, why, p in kill:
    print("%-6s %-10s %s.%s (%.3f, %.3f)-(%.3f, %.3f)" % (why, s.net, p.GetParentFootprint().GetReference(), p.GetNumber(), *s.a, *s.b))
    b.Delete(s.item)
B.refresh(); B.nodes()


def seg(net, a, c):
    m = [s for s in B.segs if s.net == net and s.layer == pcbnew.F_Cu and ((near(s.a, a) and near(s.b, c)) or (near(s.a, c) and near(s.b, a)))]
    assert len(m) == 1, (net, a, c, len(m))
    return m[0]


# U17.1 (EXP_RST): via (111.962, 96.290) west, a 90-degree turn north at the pad's edge, 45 degrees into the centre
# (only in the ESP32 step: ESP_U17_FIX=1)
if os.environ.get("ESP_U17_FIX", "1" if GROUP == "esp-sig" else "0") != "1":
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); sys.exit(0)
c = [q for q in b.FindFootprintByReference("U17").Pads() if q.GetNumber() == "1"][0].GetPosition()
c = (c.x / 1e6, c.y / 1e6); via = (111.962, 96.290)
j = (via[0] - (via[1] - c[1]), c[1])
rm = [seg("/EXP_RST", (111.662, 96.290), via), seg("/EXP_RST", (111.662, 96.165), (111.662, 96.290)), seg("/EXP_RST", (111.662, 96.165), c)]
m = core.judge(B, "/EXP_RST", pcbnew.F_Cu, 0.2, rm, {}, [(via, j), (j, c)], [j])
assert m is not None, "U17.1 rejected"
core.apply(B, "/EXP_RST", pcbnew.F_Cu, 0.2, grp, False, rm, {}, [(via, j), (j, c)])
print("U17.1  EXP_RST: via 45 degrees to (%.3f, %.3f), then into the centre" % j)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)

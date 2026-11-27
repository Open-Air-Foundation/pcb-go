"""Take out the copper of NETS that comes within the box X0,Y0,X1,Y1 (a piece with an end in it, or a via in it), so the
router can lay these nets' ends again together with the new ones; what lies outside stays and the router joins to it.
usage: KPY rip_local.py BOARD X0,Y0,X1,Y1 NET[,NET...]"""
import sys

import pcbnew

path = sys.argv[1]; x0, y0, x1, y1 = map(float, sys.argv[2].split(",")); NETS = set(sys.argv[3].split(","))
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
inb = lambda p: x0 <= mm(p.x) <= x1 and y0 <= mm(p.y) <= y1
kill = []
for t in b.GetTracks():
    if t.GetNetname() not in NETS:
        continue
    if t.GetClass() == "PCB_VIA":
        if inb(t.GetPosition()): kill.append(t)
    elif inb(t.GetStart()) or inb(t.GetEnd()):
        kill.append(t)
from collections import Counter
print("out:", dict(Counter(t.GetNetname() for t in kill)))
for t in kill:
    b.Delete(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
# pieces of NETS that now reach no pad of their net (cut off by the box) go too. Joined means copper that overlaps on a
# shared layer (a track's end may sit anywhere inside a via's ring, not on its centre: an end-point test took whole
# chains out, 2026-11-26); a zone of the net joins what it touches.
b = pcbnew.LoadBoard(path)
dead = 0


def cu(it):
    return list(it.GetLayerSet().CuStack()) if it.GetClass() in ("PCB_VIA", "PAD") else [it.GetLayer()]


def shape(it, L):
    return it.GetFilledPolysList(L) if it.GetClass() == "ZONE" else it.GetEffectiveShape(L)


def joined(a, c):
    return any(shape(a, L).Collide(shape(c, L), 0) for L in set(cu(a)) & set(cu(c)))


for net in NETS:
    items = [t for t in b.GetTracks() if t.GetNetname() == net]
    nodes = items + [p for p in b.GetPads() if p.GetNetname() == net] + [z for z in b.Zones() if z.GetNetname() == net and not z.GetIsRuleArea()]
    seen = {i for i, n in enumerate(nodes) if n.GetClass() == "PAD"}
    todo = list(seen)
    while todo:
        i = todo.pop()
        for k, n in enumerate(nodes):
            if k not in seen and joined(nodes[i], n):
                seen.add(k); todo.append(k)
    for k, n in enumerate(nodes[:len(items)]):
        if k not in seen:
            b.Delete(n); dead += 1
print("cut-off pieces out:", dead)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)

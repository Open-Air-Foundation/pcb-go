"""Trial: move the U17 group (U17, R60, R61, R62, C63, C70, JP7) so that U17 stands at X,Y (same turn and relative layout),
take out its signal copper so the router lays it again: whole nets EXP_RST, EXP_INT, CHG_INT, ACC_INT, ePaper RES, EN_PM1,
VDD_EXP; SCL and SDA only from U17's pads to the first junction or via of the bus; the group's own plane vias (GND, +3.3V,
VDD_SW on its pads) and their stubs. usage: KPY u17_try.py BOARD X,Y"""
import math
import sys

import pcbnew

path = sys.argv[1]; X, Y = map(float, sys.argv[2].split(","))
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6
GRP = ["U17", "R60", "R61", "R62", "C63", "C70", "JP7"]
WHOLE = ["/EXP_RST", "/EXP_INT", "/CHG_INT", "/ACC_INT", "/ePaper RES", "/EN_PM1", "VDD_EXP", "/EN_SW", "/INT", "/PRTRG"]
u = b.FindFootprintByReference("U17").GetPosition()
dx, dy = nm(X) - u.x, nm(Y) - u.y
pads = [p for r in GRP for p in b.FindFootprintByReference(r).Pads()]
old = [(p.GetNetname(), mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in pads]
kill = set()
tracks = list(b.GetTracks())
ends = lambda t: [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
for t in tracks:
    if t.GetNetname() in WHOLE:
        kill.add(t.m_Uuid.AsString())
# SCL / SDA: chains from the group's pads up to a node with 3+ pieces or a via
for net in ("/SCL", "/SDA"):
    mine = [t for t in tracks if t.GetNetname() == net and t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu]
    vias = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in tracks if t.GetNetname() == net and t.GetClass() == "PCB_VIA"]
    def deg(p):
        return sum(1 for t in mine for e in (t.GetStart(), t.GetEnd()) if math.dist(p, (mm(e.x), mm(e.y))) < 0.003)
    for n, px, py in old:
        if n != net: continue
        p = (px, py); prev = None
        for _ in range(40):
            nxt = [t for t in mine if t.m_Uuid.AsString() not in kill and any(math.dist(p, (mm(e.x), mm(e.y))) < 0.003 for e in (t.GetStart(), t.GetEnd()))]
            if len(nxt) != 1: break
            t = nxt[0]; kill.add(t.m_Uuid.AsString())
            a, c = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
            p = c if math.dist(a, p) < 0.003 else a
            if any(math.dist(p, v) < 0.003 for v in vias) or deg(p) >= 3: break
# plane vias on the group's pads (and the stubs to them)
for t in tracks:
    if t.GetNetname() in ("GND", "+3.3V", "VDD_SW"):
        for n, px, py in old:
            if n != t.GetNetname(): continue
            if t.GetClass() == "PCB_VIA" and math.dist((px, py), (mm(t.GetPosition().x), mm(t.GetPosition().y))) < 1.2:
                kill.add(t.m_Uuid.AsString())
            if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu and any(math.dist((px, py), (mm(e.x), mm(e.y))) < 0.01 for e in (t.GetStart(), t.GetEnd())) and t.GetLength() < 1.5e6:
                kill.add(t.m_Uuid.AsString())
n = 0
for t in tracks:
    if t.m_Uuid.AsString() in kill:
        b.Delete(t); n += 1
for r in GRP:
    f = b.FindFootprintByReference(r)
    f.SetPosition(pcbnew.VECTOR2I(f.GetPosition().x + dx, f.GetPosition().y + dy))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("group moved by (%.2f, %.2f) mm, U17 at (%.2f, %.2f); %d copper items out" % (mm(dx), mm(dy), X, Y, n))

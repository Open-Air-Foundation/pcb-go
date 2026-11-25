"""Cut the copied ePaper chains (SCLK, BUSY, D/C, CS) at y 76 in the left strip.  usage: KPY prepB.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6; V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
grp = next(g for g in b.Groups() if g.GetName() == "spi-i2c")
CUT = {"/ePaper SCLK", "/ePaper BUSY", "/ePaper D{slash}C", "/ePaper CS"}
cut = gone = 0
for t in list(grp.GetItems()):
    if t.GetNetname() not in CUT or t.GetClass() not in ("PCB_TRACK", "PCB_VIA"): continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        if mm(p.x) < 112 and mm(p.y) > 76: b.Delete(t); gone += 1
        continue
    a, c = t.GetStart(), t.GetEnd(); ya, yc = mm(a.y), mm(c.y)
    if max(mm(a.x), mm(c.x)) > 112: continue
    if ya > 76 and yc > 76: b.Delete(t); gone += 1
    elif (ya - 76) * (yc - 76) < 0:
        k = (76 - ya) / (yc - ya); x = mm(a.x) + k * (mm(c.x) - mm(a.x))
        (t.SetStart if ya > 76 else t.SetEnd)(V(x, 76.0)); cut += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
print("ePaper chains: %d cut at y 76, %d items removed" % (cut, gone))

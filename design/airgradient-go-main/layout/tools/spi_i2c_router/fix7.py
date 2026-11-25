"""The seven spots pcb_tidy left (short arms from copied pieces, router joins): redrawn at 45 degrees by hand.
usage: KPY fix7.py BOARD"""
import sys, math
import pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6; V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
grp = next(g for g in b.Groups() if g.GetName() == "spi-i2c")
LAY = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
def find(net, layer, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net or t.GetLayer() != LAY[layer]: continue
        s, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if (math.dist(s, a) < 0.002 and math.dist(e, c) < 0.002) or (math.dist(s, c) < 0.002 and math.dist(e, a) < 0.002): return t
    raise LookupError((net, layer, a, c))
def delete(net, layer, a, c): b.Delete(find(net, layer, a, c))
def add(net, layer, pts, w=0.2):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(LAY[layer]); t.SetNet(b.FindNet(net))
        t.SetLocked(True); b.Add(t); grp.AddItem(t)
def move_end(net, layer, a, c, old, new):
    t = find(net, layer, a, c)
    if math.dist((mm(t.GetStart().x), mm(t.GetStart().y)), old) < 0.002: t.SetStart(V(*new))
    else: t.SetEnd(V(*new))
# 1 SDA F.Cu at U20: via -> 45 degrees -> straight up
delete("/SDA", "F", (145.762, 70.590), (146.007, 70.590)); delete("/SDA", "F", (146.007, 70.590), (146.102, 66.983))
add("/SDA", "F", [(145.762, 70.590), (146.102, 70.250), (146.102, 66.983)])
# 2 SDA B.Cu from the same via: one 45-degree leg onto y 71.0
for a, c in (((145.762, 70.590), (145.812, 70.640)), ((145.812, 70.640), (146.102, 70.640)), ((146.102, 70.640), (146.150, 70.700)), ((146.150, 70.700), (146.450, 71.000))):
    delete("/SDA", "B", a, c)
move_end("/SDA", "B", (146.450, 71.000), (151.300, 71.000), (146.450, 71.000), (146.172, 71.000))
add("/SDA", "B", [(145.762, 70.590), (146.172, 71.000)])
# 3 SDA B.Cu under USB1: 45 degrees then straight down
delete("/SDA", "B", (150.074, 129.727), (151.524, 131.177)); delete("/SDA", "B", (151.524, 131.177), (151.462, 131.240)); delete("/SDA", "B", (151.462, 131.240), (151.414, 133.808))
add("/SDA", "B", [(150.074, 129.727), (151.414, 131.067), (151.414, 133.808)])
# 4 SDA B.Cu by U23: a 45-degree cut
delete("/SDA", "B", (150.250, 109.450), (150.250, 107.650)); delete("/SDA", "B", (150.250, 107.650), (150.312, 107.640)); delete("/SDA", "B", (150.312, 107.640), (151.262, 107.640))
add("/SDA", "B", [(150.250, 109.450), (150.250, 107.940), (150.550, 107.640), (151.262, 107.640)])
# 5 SCL F.Cu at U20: one true 45-degree leg
delete("/SCL", "F", (146.753, 70.403), (146.753, 70.504)); delete("/SCL", "F", (146.753, 70.504), (147.800, 71.450))
add("/SCL", "F", [(146.753, 70.403), (147.800, 71.450)])
# 6 SCLK into R64.1: from its via straight east, then 45 degrees into the pad
for a, c in (((122.412, 110.780), (122.671, 111.039)), ((122.673, 111.039), (122.818, 111.184)), ((123.215, 110.865), (122.912, 111.090)),
             ((122.862, 111.090), (123.215, 110.865)), ((122.912, 111.090), (122.862, 111.090)), ((122.412, 110.470), (122.412, 110.780))):
    try: delete("/SCLK", "F", a, c)
    except LookupError as e: print("not found", e)
add("/SCLK", "F", [(122.412, 110.470), (122.820, 110.470), (123.215, 110.865)])
# 7 SDA B.Cu node by USB1: a square T, the SE leg from the T point
delete("/SDA", "B", (156.424, 131.177), (156.450, 131.203)); delete("/SDA", "B", (156.450, 131.177), (156.450, 131.203))
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/SDA" and t.GetLayer() == pcbnew.B_Cu:
        for get, set_ in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            p = (mm(get().x), mm(get().y))
            if math.dist(p, (156.424, 131.177)) < 0.002: set_(V(156.450, 131.177)); print("west leg end moved")
            if math.dist(p, (156.450, 131.203)) < 0.002: set_(V(156.450, 131.177)); print("SE leg start moved")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("fixed")

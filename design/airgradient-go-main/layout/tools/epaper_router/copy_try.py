"""Copy the SPI and I2C copper (F.Cu, B.Cu, vias) of the routed board into a copy of the current board, then drop what
clashes and what hangs on nothing. usage: KPY copy_try.py OLD BOARD (BOARD written in place; its project beside it)"""
import sys, math, collections, subprocess, json
import pcbnew
OLD, path = sys.argv[1], sys.argv[2]
NETS = ["/GDR", "/RESE", "Net-(C41-Pad2)", "Net-(C58-Pad2)", "Net-(C53-Pad2)", "/PREVGH", "Net-(C51-Pad2)", "/PREVGL", "/VCOM", "Net-(Q5-D)", "Net-(C48-Pad2)"]
o = pcbnew.LoadBoard(OLD); b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
grp = pcbnew.PCB_GROUP(b); grp.SetName("epaper"); b.Add(grp)
# parts on these nets that moved since the routed board: their pads' surroundings are new
moved = {}
for ref in ():                       # every part of these nets stands as on the routed board
    f = b.FindFootprintByReference(ref); g = o.FindFootprintByReference(ref)
    moved[ref] = [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in g.Pads() if p.GetNetname() in NETS]
def near_old_moved_pad(t):
    pts = [(mm(t.GetPosition().x), mm(t.GetPosition().y))] if t.GetClass() == "PCB_VIA" else \
          [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
    return any(math.dist(p, q) < 0.4 for v in moved.values() for q in v for p in pts)
n = 0
for t in o.GetTracks():
    if t.GetNetname() not in NETS: continue
    if t.GetClass() == "PCB_TRACK" and t.GetLayer() not in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In3_Cu): continue
    if t.GetClass() == "PCB_ARC": continue
    if near_old_moved_pad(t): continue
    if t.GetClass() == "PCB_VIA":
        c = pcbnew.PCB_VIA(b); c.SetPosition(t.GetPosition()); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrill())
        c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); c.SetIsFree(True)
    else:
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    c.SetNet(b.FindNet(t.GetNetname())); c.SetLocked(True); b.Add(c); grp.AddItem(c); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("copied", n)

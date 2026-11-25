"""Copy the power rails' tracks and vias of the routed board (ccd19ab5) into BOARD, group 'power-rails', locked; skip
copper within 0.4 mm of where a moved part's rail pad stood. Then prune_rails.py drops clashes and dead chains.
usage: KPY copy_rails.py OLD BOARD"""
import sys, math
import pcbnew

RAILS = {"+3.3V", "VDD_SW", "VDD_SGP", "VDD_SHT", "VDD_SPL", "VDD_S12", "VDD_GPS", "VDD_CN3", "VDD_EXP", "VDD_ACC"}
OLD, path = sys.argv[1], sys.argv[2]
o = pcbnew.LoadBoard(OLD); b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
P = lambda v: (mm(v.x), mm(v.y))
moved_pads = []
for f in b.GetFootprints():
    g = o.FindFootprintByReference(f.GetReference())
    if not g:
        continue
    pn = {(p.GetNumber(), p.GetNetname()): P(p.GetPosition()) for p in f.Pads()}
    po = {(p.GetNumber(), p.GetNetname()): P(p.GetPosition()) for p in g.Pads()}
    if pn != po or f.IsFlipped() != g.IsFlipped():
        moved_pads += [P(p.GetPosition()) for p in g.Pads() if p.GetNetname() in RAILS]
grp = pcbnew.PCB_GROUP(b); grp.SetName("power-rails"); b.Add(grp)
n = skip = 0
for t in o.GetTracks():
    if t.GetNetname() not in RAILS or t.GetClass() == "PCB_ARC":
        continue
    pts = [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())]
    if any(math.dist(p, q) < 0.4 for p in pts for q in moved_pads):
        skip += 1; continue
    if t.GetClass() == "PCB_VIA":
        c = pcbnew.PCB_VIA(b); c.SetPosition(t.GetPosition()); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrill())
        c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); c.SetIsFree(True)
    else:
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    c.SetNet(b.FindNet(t.GetNetname())); c.SetLocked(True); b.Add(c); grp.AddItem(c); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("copied", n, "skipped at moved pads", skip)

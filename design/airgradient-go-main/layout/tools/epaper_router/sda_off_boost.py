"""Take SDA's B.Cu run off the e-paper boost converter and give the charge pump its own copper back.
SDA (step 16) ran on B.Cu along y 65.69/65.84 from its via at (144.138, 65.657) to (135.512, 66.64), between C48.2 and D4.2
(the node of C48, D3, D4 on both sides) and 0.3 mm from C48.1 (Q5's drain, the boost switch node). Its five pieces there go
(rerouted by route.py with B.Cu closed under the converter); the routed board's B.Cu link C48.2 - D4.2 and its via at
(138.001, 65.886) to D3.1's F.Cu lead come back. usage: KPY sda_off_boost.py OLD BOARD"""
import sys
import pcbnew
OLD, path = sys.argv[1], sys.argv[2]
o = pcbnew.LoadBoard(OLD); b = pcbnew.LoadBoard(path)
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
GONE = [((144.138, 65.657), (143.912, 65.69)), ((143.912, 65.69), (139.412, 65.69)), ((139.412, 65.69), (139.262, 65.84)),
        ((139.262, 65.84), (136.312, 65.84)), ((136.312, 65.84), (135.512, 66.64))]
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/SDA" and t.GetLayer() == pcbnew.B_Cu]
for a, c in GONE:
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (a, c, len(hit))
    tr.remove(hit[0]); b.Delete(hit[0])
grp = next(g for g in b.Groups() if g.GetName() == "epaper")
back = 0
for t in o.GetTracks():
    if t.GetNetname() != "Net-(C48-Pad2)":
        continue
    if t.GetClass() == "PCB_VIA" and R(t.GetPosition()) == (138.001, 65.886):
        c = pcbnew.PCB_VIA(b); c.SetPosition(t.GetPosition()); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrillValue())
        c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); c.SetIsFree(True)
    elif t.GetClass() == "PCB_TRACK" and {R(t.GetStart()), R(t.GetEnd())} == {(138.062, 65.31), (138.062, 66.19)}:
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    else:
        continue
    c.SetNet(b.FindNet("Net-(C48-Pad2)")); c.SetLocked(True); b.Add(c); grp.AddItem(c); back += 1
assert back == 2, back
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("SDA: 5 pieces out; C48-Pad2: via and B.Cu link back")

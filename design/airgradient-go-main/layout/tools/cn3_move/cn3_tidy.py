"""The router's SCL/SDA leads to CN3 end in short off-angle pieces from the path ends to the pad centres (and SCL has a
0.1 mm jog at U23.10): each end redrawn as 45-degree legs into the pad centre; SCL's via under CN3 goes down to y 118.0
so SDA's lead can turn into pin 4 above it; SDA's B.Cu leg starts at the bus via's centre (its via 0.05 mm up).
usage: KPY cn3_tidy.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "cn3")
TR = {"/SDA": [((151.262, 107.64), (151.362, 107.79)), ((151.362, 107.79), (159.062, 115.49)), ((159.062, 115.49), (159.062, 116.64)),
               ((159.062, 116.64), (158.212, 117.49)), ((158.212, 117.49), (157.65, 117.75))],
      "/SCL": [((154.025, 107.255), (154.712, 107.34)), ((154.712, 107.34), (154.812, 107.34)), ((154.812, 107.34), (155.212, 107.74)),
               ((155.212, 107.74), (155.212, 108.69)), ((159.562, 113.04), (159.562, 117.14)), ((159.562, 117.14), (158.212, 118.49)),
               ((158.212, 118.49), (157.65, 118.75))]}
VI = {"/SDA": (159.062, 115.49), "/SCL": (159.562, 117.14)}
items = [i for i in g.GetItems()]
for net, segs in TR.items():
    for a, c in segs:
        hit = [t for t in items if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
        assert len(hit) == 1, (net, a, c)
        items.remove(hit[0]); b.Delete(hit[0])
    hit = [t for t in items if t.GetClass() == "PCB_VIA" and t.GetNetname() == net and R(t.GetPosition()) == VI[net]]
    assert len(hit) == 1, (net, "via"); items.remove(hit[0]); b.Delete(hit[0])
def track(pts, net, layer):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(0.2)); t.SetLayer(layer)
        t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
def via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(0.4)); v.SetDrill(nm(0.2)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
track([(151.262, 107.64), (159.062, 115.44)], "/SDA", pcbnew.B_Cu); via(159.062, 115.44, "/SDA")
track([(159.062, 115.44), (159.062, 117.288), (158.6, 117.75), (157.65, 117.75)], "/SDA", pcbnew.F_Cu)
track([(154.025, 107.255), (154.712, 107.255), (155.212, 107.755), (155.212, 108.69)], "/SCL", pcbnew.F_Cu)
track([(159.562, 113.04), (159.562, 118.0)], "/SCL", pcbnew.B_Cu); via(159.562, 118.0, "/SCL")
track([(159.562, 118.0), (158.812, 118.75), (157.65, 118.75)], "/SCL", pcbnew.F_Cu)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("CN3 leads tidied")

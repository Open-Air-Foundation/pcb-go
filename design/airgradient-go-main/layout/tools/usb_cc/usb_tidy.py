"""Ends of the CC and shield routes redrawn (group 'usb-cc'): router joins to pad centres at odd angles, CC2's unused via
under B5 with its B.Cu stubs, CC2's 90-degree corner west of R11, the 0.03 mm jog between C1.2 and R1.2. Pieces now start
inside the pads or end in via centres, straight or at 45 degrees. usage: KPY usb_tidy.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "usb-cc")
items = list(g.GetItems())
L = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
def gone_t(net, a, c):
    hit = [t for t in items if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (net, a, c, len(hit)); items.remove(hit[0]); b.Delete(hit[0])
def gone_v(net, p):
    hit = [t for t in items if t.GetClass() == "PCB_VIA" and t.GetNetname() == net and R(t.GetPosition()) == p]
    assert len(hit) == 1, (net, p); items.remove(hit[0]); b.Delete(hit[0])
def track(net, pts, w, layer):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(L[layer])
        t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(0.4)); v.SetDrill(nm(0.2)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
CC1, CC2, SH = "Net-(USB1-CC1)", "Net-(USB1-CC2)", "Net-(C1-Pad2)"
# CC1: A5 straight north, 45 degrees into a via, B.Cu west, 45 degrees into the via at R7
for a, c in (((151.812, 130.688), (151.712, 130.04)), ((151.712, 130.04), (151.712, 129.94)), ((151.712, 129.94), (151.462, 129.69))): gone_t(CC1, a, c)
for a, c in (((151.462, 129.69), (150.962, 129.19)), ((150.962, 129.19), (146.062, 129.19)), ((146.062, 129.19), (145.362, 129.89)), ((145.362, 129.89), (145.152, 130.07))): gone_t(CC1, a, c)
gone_v(CC1, (151.462, 129.69)); via(CC1, 151.562, 129.69)
track(CC1, [(151.812, 130.688), (151.812, 129.94), (151.562, 129.69)], 0.2, "F")
track(CC1, [(151.562, 129.69), (151.062, 129.19), (146.032, 129.19), (145.152, 130.07)], 0.2, "B")
# CC2: B5 down and west on F.Cu without the old via; west end 45 degrees and straight into the via at R11
for a, c in (((154.932, 131.86), (154.662, 131.89)), ((154.932, 131.86), (154.822, 131.75)), ((154.662, 131.89), (153.862, 131.89))): gone_t(CC2, a, c)
for a, c in (((154.932, 131.86), (154.932, 131.92)), ((154.932, 131.92), (154.992, 131.98))): gone_t(CC2, a, c)
gone_v(CC2, (154.932, 131.86))
track(CC2, [(154.822, 131.75), (154.682, 131.89), (153.862, 131.89)], 0.2, "F")
for a, c in (((148.212, 133.39), (146.612, 131.79)), ((146.612, 131.79), (145.812, 131.79)), ((145.812, 131.79), (145.732, 131.79)),
             ((145.732, 131.79), (145.732, 130.26)), ((145.732, 130.26), (145.892, 130.1)), ((145.892, 130.1), (146.192, 130.1))): gone_t(CC2, a, c)
track(CC2, [(148.212, 133.39), (146.192, 131.37), (146.192, 130.1)], 0.2, "B")
# shield: links start and end inside the pads; C1.2 - R1.2 one straight piece
for a, c in (((148.742, 131.308), (148.662, 132.34)), ((148.662, 132.34), (148.662, 134.54)), ((148.662, 134.54), (148.742, 135.488)),
             ((148.742, 135.488), (149.212, 135.29)), ((149.212, 135.29), (156.862, 135.29)), ((156.862, 135.29), (157.382, 135.488)),
             ((146.552, 130.77), (147.452, 130.77)), ((147.452, 130.77), (147.482, 130.74)), ((147.482, 130.74), (148.174, 130.74))): gone_t(SH, a, c)
track(SH, [(148.662, 132.2), (148.662, 134.75)], 0.2, "F")
track(SH, [(149.0, 135.29), (157.1, 135.29)], 0.2, "F")
track(SH, [(146.552, 130.74), (148.174, 130.74)], 0.25, "F")
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("ends redrawn")

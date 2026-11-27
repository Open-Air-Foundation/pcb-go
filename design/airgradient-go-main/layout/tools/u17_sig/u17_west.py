"""INT, CHG_INT and U5-TS on U17's west side by hand (2026-11-26), after the router laid INT down the west strip on In3 and
the box (106.6, 95.9)-(109.0, 98.3) took CHG_INT's and U5-TS's pieces by U17 out. The router fits two of the three there,
never all three: on B.Cu U5-TS's run east (from (109.06, 98.24)) and CHG_INT's run south (x 108.26) wall each other in.
- INT: its In3 run goes on parallel to ePaper D/C (0.19 mm gap) to a via at (108.60, 97.43); F.Cu 45 degrees and east into
  U17 pin 7's centre. Its first via (107.46, 96.29) and F.Cu run go.
- CHG_INT: U17 pin 5 west, 45 degrees through the gap between the two vias (0.13 / 0.11 mm), down x 108.24, to its old via
  (108.41, 98.19) and its old B.Cu piece onto the run south.
- U5-TS: its old F.Cu start, 45 degrees to a via at (107.75, 97.09) (0.11 mm from INT on In3), B.Cu between the vias of INT
  and CHG_INT (0.13 mm each) along y 97.81, 45 degrees onto its run east, which now starts at x 109.63 (was 109.06).
The pieces between the vias are 0.15 mm: at 0.2 mm they came 0.26 mm from the 0.15 mm holes, short of the 0.275 mm that the
board's 0.2 mm hole clearance asks (DRC, four items). usage: KPY u17_west.py BOARD GROUP"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
gname = sys.argv[2]
grp = next((g for g in b.Groups() if g.GetName() == gname), None)
if grp is None:
    grp = pcbnew.PCB_GROUP(b); grp.SetName(gname); b.Add(grp)
nm = lambda v: int(round(v * 1e6))
P = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
near = lambda p, x, y: abs(p.x - nm(x)) < 3000 and abs(p.y - nm(y)) < 3000

# INT: drop the via at (107.462, 96.290) and the F.Cu pieces from it to U17.7
kill = []
for t in b.GetTracks():
    if t.GetNetname() != "/INT":
        continue
    if t.GetClass() == "PCB_VIA" and near(t.GetPosition(), 107.462, 96.290):
        kill.append(t)
    elif t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu and min(t.GetStart().y, t.GetEnd().y) > nm(96.0):
        kill.append(t)
# U5-TS: the run east starts at x 109.63 instead of 109.06
for t in b.GetTracks():
    if t.GetNetname() == "Net-(U5-TS)" and t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.B_Cu:
        for a, c in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            if near(a, 109.062, 98.240) and abs(c.y - a.y) < 3000:
                kill.append(t)
# CHG_INT: the old 45-degree stub at U17 pin 5, (109.312, 96.840)-(109.388, 96.765), left by the box (a spur once the new
# track leaves the pad's centre westward)
for t in b.GetTracks():
    if t.GetNetname() == "/CHG_INT" and t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu and \
            {(round(t.GetStart().x / 1e3), round(t.GetStart().y / 1e3)), (round(t.GetEnd().x / 1e3), round(t.GetEnd().y / 1e3))} == {(109312, 96840), (109388, 96765)}:
        kill.append(t)
assert len(kill) == 6, ("expected 1 INT via, 3 INT F pieces, 1 U5-TS piece, 1 CHG_INT stub", len(kill), [(k.GetNetname(), k.GetClass()) for k in kill])
for k in kill:
    b.Delete(k)

L3 = b.GetLayerID("In3.Cu")
ADD = [
    ("/INT", L3, 0.15, [(107.462, 96.290), (108.600, 97.430)]),
    ("/INT", pcbnew.F_Cu, 0.20, [(108.600, 97.430), (108.935, 97.765), (109.388, 97.765)]),
    ("/CHG_INT", pcbnew.F_Cu, 0.15, [(109.388, 96.765), (108.750, 96.765), (108.240, 97.275), (108.240, 98.018), (108.412, 98.190)]),
    ("/CHG_INT", pcbnew.B_Cu, 0.20, [(108.412, 98.190), (108.262, 98.340)]),
    ("Net-(U5-TS)", pcbnew.F_Cu, 0.20, [(105.800, 96.140), (106.800, 96.140), (107.750, 97.090)]),
    ("Net-(U5-TS)", pcbnew.B_Cu, 0.15, [(107.750, 97.090), (108.470, 97.810), (109.200, 97.810), (109.630, 98.240)]),
    ("Net-(U5-TS)", pcbnew.B_Cu, 0.20, [(109.630, 98.240), (121.062, 98.240)]),
]
VIAS = [("/INT", 108.600, 97.430, 0.30, 0.15), ("/CHG_INT", 108.412, 98.190, 0.30, 0.15), ("Net-(U5-TS)", 107.750, 97.090, 0.30, 0.15)]   # the sizes of the vias they replace
for net, layer, w, pts in ADD:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net))
        b.Add(t); grp.AddItem(t)
for net, x, y, d, h in VIAS:
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(nm(d)); v.SetDrill(nm(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(False); b.Add(v); grp.AddItem(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("U17 west: INT via (108.60, 97.43), CHG_INT through the gap to (108.41, 98.19), U5-TS via (107.75, 97.09) and B.Cu y 97.81")

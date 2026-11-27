"""Re-layout C, 2026-11-25: USB1 A1B12's GND first (Tanapat, on a screenshot of its 0.2 mm lead squeezed between shell leg 1
and the connector's peg hole: "เช็คหน่อยว่ามีทางที่ดีกว่าไหม", then "ขยับ trace อื่นหรือ via ออกให้ GND อันนี้เป็น priority
หลัก"). usage: <KiCad python> relayout_2026-11-25_a1b12_gnd.py BOARD.kicad_pcb    (project files beside it)

North of the pin stood SDA's layer change: its In3 run from (145.55, 126.25) dropped through a via at (149.374, 129.727)
onto B.Cu, which ran east under the pin row to (151.414, 131.067) and down to the junction at (151.414, 133.808) (U10.3
and the bus west). SDA now stays on In3, one straight 45-degree line on to a via at (151.05, 131.75) south-east of the pin
row (0.20 mm from pads A4B9 and B8, 0.32 mm from the peg hole), and B.Cu goes on 45 degrees and down to the same junction
(SDA about 5.7 -> 5.0 mm here), ungrouped like the rest of SDA. CC1 on B.Cu along y 129.19 stays.
A1B12 gets a 0.5/0.3 via right above it at (149.86, 129.65) on a 0.5 mm lead: 0.17 mm from the pad, 0.11 mm from CC1,
0.25 mm from VBUS's run, 0.29 mm from SDA's In3 line. Its 0.2 mm lead and two vias below stay.
"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
LY = {"F": pcbnew.F_Cu, "3": pcbnew.In3_Cu, "B": pcbnew.B_Cu}
tr = [t for t in b.GetTracks()]
def gone_t(net, layer, a, c):
    hit = [t for t in tr if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and t.GetLayer() == LY[layer] and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not on the board (already applied?)", net, a, c); tr.remove(hit[0]); b.Delete(hit[0])
def gone_v(net, p):
    hit = [t for t in tr if t.GetClass() == "PCB_VIA" and t.GetNetname() == net and R(t.GetPosition()) == p]
    assert len(hit) == 1, (net, p); tr.remove(hit[0]); b.Delete(hit[0])
grp = {g.GetName(): g for g in b.Groups()}
def track(net, pts, w, layer, g):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(LY[layer])
        t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t)
        if g: grp[g].AddItem(t)
def via(net, x, y, g):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(0.5)); v.SetDrill(nm(0.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); v.SetLocked(True); b.Add(v)
    if g: grp[g].AddItem(v)
SDA = "/SDA"
gone_v(SDA, (149.374, 129.727))
gone_t(SDA, "F", (149.374, 129.727), (149.481, 129.727))
gone_t(SDA, "3", (149.05, 129.75), (149.3, 129.75)); gone_t(SDA, "3", (149.3, 129.75), (149.374, 129.727))
gone_t(SDA, "B", (149.374, 129.727), (150.074, 129.727)); gone_t(SDA, "B", (150.074, 129.727), (151.414, 131.067))
gone_t(SDA, "B", (151.414, 131.067), (151.414, 133.808))
track(SDA, [(149.05, 129.75), (151.05, 131.75)], 0.2, "3", None); via(SDA, 151.05, 131.75, None)
track(SDA, [(151.05, 131.75), (151.414, 132.114), (151.414, 133.808)], 0.2, "B", None)
via("GND", 149.86, 129.65, "gnd"); track("GND", [(149.86, 130.3), (149.86, 129.65)], 0.5, "F", "gnd")
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("SDA moved off, A1B12 via in")

"""Re-layout C, 2026-11-25: GND vias checked for current (Tanapat, after the GND step: "งั้นไม่ต้องใส่แค่ให้มั่นใจว่า via มันไม่รับ
กระแสที่ GND มากไป" - no outer pours, but make sure no via carries too much GND current).
usage: <KiCad python> relayout_2026-11-25_usb_gnd.py BOARD.kicad_pcb    (project files beside it; group 'gnd')

Check: the six-layer DC solver (Reports/GO-v3-new-layout-2026-11-21/power-path-2026-11-24/, run on a copy of board f403a7a0),
GND cases BATTERY (no USB, everything on: 1.28 A back to the net tie) and CHARGE (USB at its 2.27 A input limit, 2 A into
the cell), each load returning at its own GND pads; limit PWR-52, 1 A per via of 0.3 mm drill, scaled by drill (0.67 A
for 0.2 mm, 1.33 A for 0.4 mm). BATTERY: 146 GND vias, worst 51 % (BMS via at (107.10, 98.65)). CHARGE: two over, both
new vias of USB1's GND pins, which carry the whole USB return: 1.54 A (B1A12) and 0.73 A (A1B12), each a 0.4/0.2 via.
Fix:
- B1A12: two vias at about the same distance from the pin, each on its own lead (in a row along one lead the near via
  took 1.29 A, the far one 0.37 A); the north one, which still takes the larger share, 0.7/0.4, 0.19 mm from VBUS's run
  to F1; the north-east one 0.5/0.3, 0.26 mm from shield pad 2.
- A1B12: shield pad 1 and the connector's unnumbered PTH hole leave room only for its 0.2 mm lead and 0.4/0.2 via; a
  0.5/0.3 via is added 0.67 mm below that one.
After: CHARGE worst 82 % (0.82 A in B1A12's north-east via; the north one 1.01 A of 1.33, 76 %; BMS via 0.81 A, 81 %),
BATTERY worst 51 %; no track neck over 10 K. DRC 115 -> 115, no new item, parity 0; no via within 0.05 mm of a pad.
"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "gnd")
items = list(g.GetItems())
for a, c in (((156.262, 130.688), (156.062, 130.04)), ((156.062, 130.04), (156.062, 129.74))):
    hit = [t for t in items if t.GetClass() == "PCB_TRACK" and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not on the board (already applied?)", a, c); items.remove(hit[0]); b.Delete(hit[0])
hit = [t for t in items if t.GetClass() == "PCB_VIA" and R(t.GetPosition()) == (156.062, 129.74)]
assert len(hit) == 1; b.Delete(hit[0])
def track(pts, w):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet("GND")); t.SetLocked(True); b.Add(t); g.AddItem(t)
def via(x, y, d=0.5, h=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(d)); v.SetDrill(nm(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet("GND")); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
track([(156.262, 130.688), (156.262, 129.45)], 0.5); via(156.262, 129.45, 0.7, 0.4)    # north, the nearer: drill 0.4
track([(156.45, 130.15), (156.9, 129.7)], 0.4); via(156.9, 129.7)                       # north-east, its own lead
track([(149.56, 132.23), (149.56, 132.9)], 0.3); via(149.56, 132.9)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("USB1 GND vias in")

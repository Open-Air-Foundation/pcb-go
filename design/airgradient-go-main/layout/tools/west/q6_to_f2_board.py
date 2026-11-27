"""Q6 and NT1 up to the cell fuse F2, and the cell-return zones with them (2026-11-27, R-V3-57).
Tanapat: "ถ้าหากว่าย้าย mosfet สีเหลืองแล้วลดขนาด zone ให้อยู่แถวนั้นหละ", then "ทำเลย".
usage: KPY q6_to_f2_board.py BOARD.kicad_pcb      parts and zones only; the tracks and vias are q6_to_f2_plan.py
(hand.py), which also refills. Run this first: the plan is checked against the moved pads.

Why: the /CELL- zone `bat-return` (In2, 114 mm2) carried the cell's return 14 mm from F2 down to Q6 and cut the +3.3V
plane in two across the west strip: the top band hung on one 0.2 mm track under BT1's screw hole. With Q6 beside F2
the zone is not needed, +3.3V fills the strip, and the cell's return goes into the ground planes at NT1.
- Q6 (109.155, 100.655) rot 0 -> (102.732, 90.20) rot 270: its /CELL- pads A1, C1 in the west column under F2 pad 2,
  its /BAT- pads A2, C2 in the east column.
- NT1 (108.0, 99.35) rot 180 -> (103.55, 92.00) rot 270: pad 1 (/BAT-) north, pad 2 (GND) south.
- Q6 stands 1.15 mm below F2 pad 2 (pad to pad), so that its pin-1 dot on the silk clears F2's outline.
- Zones on F.Cu, reshaped: /CELL- from F2 pad 2 to Q6's west column; /BAT- round Q6's east column and NT1 pad 1;
  `nt1-gnd` round NT1 pad 2 and its four vias. The second /CELL- zone on F.Cu and `bat-return` on In2 go.
- Silk: the logo on the front at (104.05, 90.60) lay where the parts stand now and moves to (103.35, 96.60), over
  masked tracks only. The labels of Q6 and NT1 stand east of the parts at x 104.95, turned like F2's.
Neither part is in the "Do not move" list of requirements.md (PCB constraints).
"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
mm = lambda v: v / 1e6


def first_pt(z):
    o = z.Outline().Outline(0)
    return round(mm(o.CPoint(0).x), 2), round(mm(o.CPoint(0).y), 2)


def reshape(z, pts, name):
    o = z.Outline()            # edit in place: SetOutline() takes ownership and leaves the zone empty
    o.RemoveAllContours()
    o.NewOutline()
    for x, y in pts:
        o.Append(nm(x), nm(y))
    z.SetZoneName(name)
    z.UnFill()
    z.HatchBorder()


q6 = b.FindFootprintByReference("Q6")
assert abs(mm(q6.GetPosition().x) - 109.155) < 0.01, "Q6 is not at its old place (already applied?)"
q6.SetPosition(pcbnew.VECTOR2I(nm(102.732), nm(90.20)))
q6.SetOrientationDegrees(270)
nt1 = b.FindFootprintByReference("NT1")
nt1.SetPosition(pcbnew.VECTOR2I(nm(103.55), nm(92.00)))
nt1.SetOrientationDegrees(270)
pads = {(f.GetReference(), p.GetNumber()): (p.GetNetname(), round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3))
        for f in (q6, nt1) for p in f.Pads()}
assert pads[("Q6", "A1")] == ("/CELL-", 102.412, 89.55) and pads[("Q6", "C2")] == ("/BAT-", 103.052, 90.85), pads
assert pads[("NT1", "1")] == ("/BAT-", 103.55, 91.5) and pads[("NT1", "2")] == ("GND", 103.55, 92.5), pads

zones = {}
for z in b.Zones():
    if not z.GetIsRuleArea():
        zones[(z.GetNetname(), pcbnew.LayerName(z.GetFirstLayer()), first_pt(z))] = z
reshape(zones[("/CELL-", "F.Cu", (109.65, 100.68))], [(101.7, 87.45), (103.3, 87.45), (103.3, 88.95), (102.6, 88.95), (102.6, 91.2), (101.7, 91.2)], "cell-f2")
reshape(zones[("/BAT-", "F.Cu", (108.15, 99.0))], [(102.9, 89.3), (104.05, 89.3), (104.05, 91.8), (102.9, 91.8)], "bat-q6")
reshape(zones[("GND", "F.Cu", (106.85, 97.65))], [(102.95, 92.2), (104.15, 92.2), (104.15, 94.35), (102.95, 94.35)], "nt1-gnd")
b.Remove(zones[("/CELL-", "F.Cu", (107.45, 100.75))])
b.Remove(zones[("/CELL-", "In2.Cu", (100.9, 84.59))])
for f, y in ((q6, 90.20), (nt1, 92.00)):
    r = f.Reference()
    r.SetPosition(pcbnew.VECTOR2I(nm(104.95), nm(y)))
    r.SetTextAngleDegrees(90)
logo = [f for f in b.GetFootprints() if f.GetValue() == "LOGO" and f.GetLayer() == pcbnew.F_Cu and abs(mm(f.GetPosition().x) - 104.05) < 0.01 and abs(mm(f.GetPosition().y) - 90.60) < 0.01]
assert len(logo) == 1, len(logo)
logo[0].SetPosition(pcbnew.VECTOR2I(nm(103.35), nm(96.60)))
pcbnew.SaveBoard(path, b)
print("Q6 and NT1 moved, 3 zones reshaped, 2 zones removed, logo and two labels moved (not refilled: run the plan next)")

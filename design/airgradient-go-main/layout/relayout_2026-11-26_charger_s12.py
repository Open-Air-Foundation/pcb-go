"""Re-layout C, 2026-11-26: the charger's signal pins and the S12's last two nets (Tanapat: "ทำ s12 กับ charger ให้เสร็จ"; when U5's
pins had no way out, of three ways offered: "ย้าย R เล็กเข้าใกล้ขา (Recommended)"). New group 'chg-sig'.
usage: <KiCad python> relayout_2026-11-26_charger_s12.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-26_switch_buzzer.py)

Nets: /PMID_GD, Net-(U5-ILIM), Net-(U5-TS_BIAS), Net-(U5-TS) (to the cell NTC), /CE, /CHG_INT, U5's /SDA and /SCL, Net-(Q2-D);
/QON and /REGN laid again; S12: /EEPA, Net-(U16-EN). How (scratch step58-59, tools/charger_sig/README.md):
- U5 (BQ25628, WQFN 2.5 x 3) is closed in: the Pack+ pour and its via column west, the SW pour and vias inside, the SYS
  pour and charger-pgnd round the pocket under pins 10-14, In2's SW strip under that pocket, REGN's B.Cu branch over the
  north pins, U16's B.Cu pads. Its small parts stood 2-10 mm away.
- Parts moved next to the pins they serve: R10 (PMID_GD pull-up to REGN) above pins 2-3, (151.9, 115.43) rot 180; R18
  (TS bias) above pins 4-5, (149.5, 115.48) rot 0; R19 (TS to GND) in R10's old place, (144.2, 116.15) rot 0. R21 and R4
  stay. R10's reference on F.Fab only; U5's pin-1 dot moved off R10.1's pad to (153.15, 116.1).
- Room made, each the least that frees a pin: REGN's B.Cu branch to R10's old place and its two vias out (REGN is now
  3.0 mm, no via); the middle Pack+ via west of U5 (0.22 A) to (146.2, 116.6); charger-pgnd zone A's bottom edge up to
  y 119.35 over x 153.07-154.3; the SYS pour's east edge in to x 150.35 over y 119.45-120.85.
- By hand (no 0.4 via of the router fits by these pins): REGN U5.2 up between R10's pads (0.15 mm); ILIM out at 45
  degrees (0.15 mm) to a 0.3/0.15 via at (150.73, 115.42); TS a 0.3/0.15 via at U5.6 (149.5, 117.05) and one in R18.1's pad
  over the B.Cu gap between U16's pads; CHG_INT and SDA to vias at (150.65, 119.95) and (150.65, 120.45) in the SYS notch
  (In2 off the SW strip); CE and SCL in two lanes east through the pocket, SCL to a via at (153.55, 120.35); TS's last
  stretch to NTC1 on F.Cu at x 105.5, clear of BT1-'s pad area, and a via at (102.6, 79.1).
- The rest by the grid router with 0.3/0.15 vias (In3 closed; BT1-'s pad area and the In3 VDD_SW neck by U17 kept out);
  ccd19ab5's copper of /EEPA and Net-(U16-EN) where it still fits; pad exits onto the 45-degree grid; two router vias
  moved off pads (hole clearance); in-pad slivers out.
Lengths: TS 77.9 mm (9 vias), CHG_INT 80.4 (6), EEPA 51.6 (3), QON 43.9 (4), PMID_GD 14.4 (2), Q2-D 5.4, ILIM 4.7 (2),
CE 4.0, REGN 3.0, U16-EN 2.0 (1), TS_BIAS 1.2; SDA +9.1 mm, SCL +9.8 mm (U5's branches).
Checks: DRC 113 -> 113, no new item; parity 0; unconnected 93 -> 77 (the eleven nets, no other item changed); zone pieces
unchanged, no plane neck (VDD_SW on In3 -9 mm2 for the vias; SYS F.Cu -0.7, charger-pgnd -1.2 for the notches); bend
check 0; no pad exit off the grid; no free end, loose via, doubled piece, twin or loop; no new copper off its GND plane;
DC solver: Pack+ 11.6 -> 11.9 mOhm, CELL- 6.0 -> 6.4, PMID 26.5 -> 27.6, GND charging 1.7 -> 1.8 mOhm, SW 5.0 -> 5.2 mV
(worst via 1.11 A, 95 % of PWR-52, as before).
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
N = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


assert not any(g.GetName() == "chg-sig" for g in b.Groups()), "group 'chg-sig' is on the board (already applied?)"
have = {json.dumps(key(t)): t for t in b.GetTracks()}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board", missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
for ref, x, y, r in (("R10", 151.9, 115.43, 180), ("R18", 149.5, 115.48, 0), ("R19", 144.2, 116.15, 0)):
    f = b.FindFootprintByReference(ref); f.SetPosition(pcbnew.VECTOR2I(N(x), N(y))); f.SetOrientationDegrees(r)
b.FindFootprintByReference("R10").Reference().SetLayer(pcbnew.F_Fab)
for it in b.FindFootprintByReference("U5").GraphicalItems():
    if it.GetLayer() == pcbnew.F_SilkS and it.GetClass() == "PCB_SHAPE" and it.GetShape() == pcbnew.SHAPE_T_CIRCLE:
        it.Move(pcbnew.VECTOR2I(N(153.15) - it.GetPosition().x, N(116.1) - it.GetPosition().y))


def reshape(name, net, left, pts):
    z = next(z for z in b.Zones() if z.GetZoneName() == name and z.GetNetname() == net and z.IsOnLayer(pcbnew.F_Cu) and abs(mm(z.GetBoundingBox().GetLeft()) - left) < 0.05)
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()      # the zone's own outline (SetOutline would leave it empty)
    for x, y in pts:
        o.Append(N(x), N(y))


reshape("charger-pgnd", "GND", 152.93, [(156.12, 118.42), (156.12, 120.32), (154.3, 120.32), (154.3, 119.35), (153.07, 119.35), (153.07, 118.62), (152.93, 118.5), (152.93, 118.18), (153.28, 118.18), (153.28, 118.42)])
reshape("SYS", "SYS", 147.72, [(147.72, 118.25), (150.99, 118.25), (150.99, 119.45), (150.35, 119.45), (150.35, 120.85), (150.99, 120.85), (150.99, 123.07), (147.72, 123.07)])
groups = {g.GetName(): g for g in b.Groups()}
g = pcbnew.PCB_GROUP(b); g.SetName("chg-sig"); b.Add(g); groups["chg-sig"] = g
for k in d["add"]:
    k, gname = k[:-1], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added, R10/R18/R19 moved, two pours reshaped" % (len(d["remove"]), len(d["add"])))

"""Re-layout C, 2026-11-25: one net routed twice side by side, and same-net copper doubled (Tanapat, with a screenshot of SDA
at U4.6 leaving the pad on two parallel tracks, one to its via and one to R26: "เช็คว่ามีแบบนี้อีกไหมถ้ามีแก้").
usage: <KiCad python> relayout_2026-11-25_twins.py BOARD.kicad_pcb    (project files beside it)

Start: the board as Tanapat saved it (a440560c: SDA and SCL at U4.6/U4.7 redrawn by hand, U4.6's twin gone). How (scratch
step50, tools/twins/): twin_scan.py finds two tracks of one net on one layer whose edges come within 0.8 mm while the copper
between those points is more than twice as long (zones and planes count as copper); it finds the old U4.6 twin on the board
before Tanapat's edit. An overlap scan finds same-net pieces lying on each other, inpad_iso.py pieces wholly inside their
pad that join no other track.
- SDA, U13/U14: U14's branch left U13.4 on F.Cu round below U13, came up through a via at (147.622, 134.24) and ran west on
  B.Cu 0.2 mm beside the trunk from the SGP41. It now leaves the trunk's via at U13.4 (145.7216, 135.1775) at 45 degrees on
  B.Cu; the F.Cu loop, that via and the parallel run go. SDA 260.8 -> 255.3 mm, vias 20 -> 19.
- SCL, U4.7: two leads up to two vias 0.45 mm apart; the via at (113.37, 122.27) goes and its B.Cu run west starts at the
  other via (113.8216, 121.6). SCL length unchanged, vias 24 -> 23. In Tanapat's hand edit there, SCL's 2-um jog at
  (113.82, 122.17) and SDA's via stub meeting the run to R26 at 45 degrees (bend check: two junctions with a 45-degree
  wedge) are straightened; SDA's via stub now drops straight onto that run.
- Doubled copper removed, 21 pieces, no net changed: the old bms-signals stub at C82.2 beside the GND lead; pieces lying on
  a lead of their net inside Q4.2, C39.1, C68.1 (two), R43.2 (/RESE), U17.4 (/ePaper RES), U5.16 (/SW), U10.5 (VDD_SGP),
  U13.9-U13.8 (inside the lead 9-8-via); pieces wholly inside a pad joining nothing at U5.15 (two), JP5.3, FPC1.15, U17.13,
  U17.12, FPC1.23, R63.1, FPC1.24, FPC1.10.
  Kept: CELL-'s three 0.5 mm strands out of F2.2 (one 1.3 mm strap), the U4 EPAD and display-capacitor combs (each pad its
  own lead), the USB D+/D- pairs of legs (USB-C's doubled pins), the D+ tuning pattern.
Checks (against Tanapat's board with its zones refilled; as saved, its two new vias stood in stale fills, 16 DRC items):
DRC 115 -> 115, no new item; parity 0; unconnected 104 -> 104, the same items; zone pieces unchanged, each plane +1.6 mm2
(two vias fewer); bend check 2 -> 0, no pad exit off the grid; twin scan and in-pad scan 0; DC solver unchanged but GND in
the charge case 5.0 -> 4.9 mV.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks()}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
for k in d["add"]:
    k, gname = k[:-1], k[-1]
    assert not gname
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

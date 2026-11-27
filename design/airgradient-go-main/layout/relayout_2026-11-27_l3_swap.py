"""Re-layout C, 2026-11-27: L3 away from the GNSS module's UART pads; L3 and C45 change sides (R-V3-58).
Tanapat: "L3 อยู่ใกล้กับ uart เกินไปไหม", "ย้ายจากฝั่งขวามาอยู่ฝั่งซ้ายได้ไหม", then "ทำเลย".
usage: <KiCad python> relayout_2026-11-27_l3_swap.py BOARD.kicad_pcb (project files beside it). It takes the old
copper out, moves L3 to (138.45, 62.95) and C45 to (139.75, 63.03), draws the new copper and refills. The labels of
L3 and C45 move with them (L3's between its pads, C45's below it), and D5's is hidden: L3 pad 2 stands where it was.
Plans: layout/tools/boost/l3_swap_plan.py, which says why the order matters.
- L3's pads to U18's pads 2 and 3 (MCU_RX, MCU_TX): 0.41 -> 1.46 mm (v2: 1.01 mm). Its switching pad to pad 3:
  0.49 -> 1.46 mm. C45, a capacitor from +3.3V to ground, stands between them now, 0.39 mm from U18's pads.
- The +3.3V via at (139.902, 63.51) is gone; a ground via stands in C45 pad 1's centre (139.75, 63.51); C45's old
  ground via is gone. L3 gets +3.3V through the via in JP5 pad 3 alone.
- A first version (C45 at x 139.902, L3 at y 63.14) put C45's courtyard 0.10 mm inside U18's and D5's silk on L3
  pad 2; it was installed for a few minutes and taken back (project DRC read 122).
Checks (scratch copies, on Tanapat's board fdb90697):
- DRC 172 -> 172, the same items, read item by item; unconnected 0, parity 0. angles.py 0, bend check 0, pad audit
  0 off-centre.
- Necks, twins, AE1 and the planes' pieces as before. +3.3V to the farthest load 4.4 -> 4.7 mV (L3 on one via).
- Switch node track 4.2 -> 4.9 mm. L3's pads 0.77 mm from the board's edge (1.82 mm before). C45's pads 0.54 mm
  from U18's, its courtyard 0.05 mm clear of U18's.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    if t.Type() == pcbnew.PCB_VIA_T:
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {}
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_ARC_T:
        have.setdefault(json.dumps(key(t)), []).append(t)
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", len(missing), missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)].pop())
nm = lambda v: int(round(v * 1e6))
l3, c45 = b.FindFootprintByReference("L3"), b.FindFootprintByReference("C45")
assert abs(l3.GetPosition().x - nm(139.502)) < 20000 and abs(c45.GetPosition().x - nm(137.982)) < 20000, "L3 or C45 is not at its old place"
l3.SetPosition(pcbnew.VECTOR2I(nm(138.45), nm(62.95)))      # after the old copper is out, before the new goes in
c45.SetPosition(pcbnew.VECTOR2I(nm(139.75), nm(63.03)))
for ref, x, y, rot in (("L3", 138.45, 62.95, 0), ("C45", 140.15, 64.75, 90)):
    r = b.FindFootprintByReference(ref).Reference()
    r.SetPosition(pcbnew.VECTOR2I(nm(x), nm(y)))
    r.SetTextAngleDegrees(rot)
b.FindFootprintByReference("D5").Reference().SetVisible(False)
not_free = [json.dumps(k) for k in d.get("not_free", [])]
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(json.dumps(k) not in not_free)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

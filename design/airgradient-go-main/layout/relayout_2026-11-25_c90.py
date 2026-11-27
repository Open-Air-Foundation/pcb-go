"""Re-layout C, 2026-11-25: C90, U25's VOUT bypass, straight onto U25.2 (Tanapat circled the two VDD_SW vias of U25.2 and C90.1:
"มีอะไรแบบนี้อีกไหม", then "แก้เลย").
usage: <KiCad python> relayout_2026-11-25_c90.py BOARD.kicad_pcb    (project files beside it)

Start: the board as Tanapat saved it (2442186f: +3.3V, VDD_SW and VDD_S12 around U25 redrawn by hand). TPS27081A SLVSBE9E
10.1 p17: the VOUT bypass "should be placed as close to the device pins as possible". U25.2 and C90.1 (pads 0.55 mm apart)
each dropped to In3's VDD_SW pour through a via of its own, 1.36 mm apart, and met only there. Now U25.2 -> C90.1 on
F.Cu (y 112.305, 0.3 mm, 1.41 mm), then C90's via (153.762, 112.04); U25's via (152.662, 112.84) and its lead go.
The scans (tools/c90/) found no other cap of this kind; the look-alikes and why they stay are in tools/c90/README.md.
In the hand edit, cleaned: VDD_S12's diagonal from JP4.2 to C50.2 is one piece (a 0.02 mm jog at (147.262, 114.29) and a
0.14 mm stub lying on the diagonal read as junctions with 36- and 5-degree wedges); a 0.05 mm +3.3V piece inside R76.2
that doubled back on the new track.
Checks (against Tanapat's board refilled): DRC 113 -> 113, no new item; parity 0; unconnected 104, the same items; zone
pieces unchanged (In1, In2, In4 +0.8 mm2: one via fewer); bend check 2 -> 0; no pad exit off the grid; no doubled piece,
free end or loose via; the new track 0.50 mm from U25.1; DC solver: VDD_SW U25 to the jumpers 24.5 -> 25.4 mOhm
(+0.1 mV at 50 mA), VDD_S12 23.6 -> 23.8 mOhm, the rest unchanged.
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
    k = k[:-1]
    o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

"""Re-layout C, 2026-11-25: the sensors finished (Tanapat: "ต่อไปทำ SGP41, SHT40, presure sensor, accelarometor ให้เสร็จ").
New group 'sensors'; one change in group 'gnd'.
usage: <KiCad python> relayout_2026-11-25_sensors.py BOARD.kicad_pcb    (project files beside it)

SHT40 (U12) and SPL07 (U13) had nothing left open; their rails (JP2, JP3), SGP41's (JP1) and the accelerometer's (JP8)
were done. Left: SGP41's VDD filter node Net-(U10-VDD) (U10.1, C44.2, R41.1, bottom side), the LIS2DH12's CS pull-up
Net-(U14-CS) (U14.2 to R59.1) and its interrupt /ACC_INT (U14.12 to the expander's input U17.8, 48.8 mm apart).
How (scratch step48, tools/sensors/): ccd19ab5's copper of the first two nets (their parts stand as there), what clashes
dropped; the gaps and /ACC_INT by the grid router, In3 closed, no via within 0.07 mm of a pad; ends redrawn.
- U17's GND lead from pin 6 out west to the BMS via (107.75, 98.3) (relayout_2026-11-25_gnd.py) lay across the only way
  out of pins 7 (/INT) and 8 (/ACC_INT), which NT1's GND pour and /BAT-'s pour close in on F.Cu: it goes, and the exposed
  pad gets its own 0.3/0.15 via in its corner at (111.263, 97.015) (0.83 mm from the In3 lines under U17).
- U17 stands inside In2's 'bat-return' (/CELL-), which the router keeps vias out of: for /ACC_INT it was let in there,
  as the BMS's three GND vias already are. 'bat-return' stays one piece, fill 93.37 -> 92.84 mm2 (both new vias); the DC
  solver's CELL- path F2 to Q6 at 2 A: 11.9 -> 12.1 mV, 6.0 mOhm unchanged, +0.3 mW.
- Net-(U10-VDD): 9.2 mm (B.Cu at the SGP41, F.Cu along y 134.29 to R41's via). Net-(U14-CS): 6.8 mm, its via under U14's
  body as on ccd19ab5. /ACC_INT: 56.2 mm, F.Cu west along y 136.39 below U14, a via at (130.062, 127.49), B.Cu at 45
  degrees under U4 (clear of its antenna keepout) up to U17, a via at (108.762, 98.59) beside pin 8.
Checks: DRC 115 -> 115, no new item; parity 0; unconnected 108 -> 104 (the three nets 4 -> 0); every other pour unchanged;
no via in or within 0.05 mm of a pad; bend check unchanged; no loop or spur in 'sensors'.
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


assert not any(g.GetName() == "sensors" for g in b.Groups()), "group 'sensors' is on the board (already applied?)"
have = {json.dumps(key(t)): t for t in b.GetTracks()}
for k in d["remove"]:
    t = have.get(json.dumps(k))
    assert t is not None, ("not on the board", k)
    b.Delete(t)
groups = {g.GetName(): g for g in b.Groups()}
g = pcbnew.PCB_GROUP(b); g.SetName("sensors"); b.Add(g); groups["sensors"] = g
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
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

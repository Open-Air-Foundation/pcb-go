"""Re-layout C, 2026-11-26: CO read-out block, part 1 (Tanapat: "ทำจนครบทั้งหมด"; every part in the block is DNP).
usage: <KiCad python> relayout_2026-11-26_co_part1.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-26_c75.py). Made by Reports/GO-v3-new-layout-2026-11-21/co-2026-11-26/ in this order:
1. layout/tools/co/co_pre.py (by hand): VDD_BAK vias in R70.2 and C76.1, over B.Cu VDD_BAK. U22 pin 11 (VREF) to pin 6
   (VDD) on B.Cu under U22 at y 101.35. One In2 run down to R70.2's via.
2. route_batch_e.sh (router, In2 for short hops at cost 1.0), in four batches:
   - C2, C1, WE, CO_RE, CO_CE, CO_S, CO_VOUT
   - CO_ZERO
   - VDD_BAK
   - CO_AIN1
3. layout/tools/co/co_fix.py (by hand):
   - CO_RE through a via in U22 pin 13 and In2 to U11.1.
   - CO_CE below the EP and In2 to U11.3.
   - VDD_BAK under U23 on pin 4's centre line.
   - CO_AIN1's via 0.06 mm further from SDA.
Joined: 21 of the block's 23 links. Open: CO_MENB (U17.10 to R70.1, R70.1 to U22.2).
Why In2: the block sits where B.Cu is striped edge to edge by the BMS lines, ePaper MOSI, BAT+_RS, VDD_BAK and EEPA,
and F.Cu is crossed by MCU_TX/RX and SCL/SDA. In2 carries CO_RE, CO_CE, CO_VOUT, WE, CO_ZERO and VDD_BAK hops.
Checks:
- DRC 172 -> 172, the same items (scratch copies); unconnected 23 -> 2.
- angles.py 0, bend check 0, pad audit 0.
- Twins, doubled pieces and AE1 as before. 3 new vias in pads, all at the centre. No plane neck.
- Planes: +3.3V on In2 still 2 pieces, -38.5 mm2. Pack+ (In2) -1 mm2.
- DC solver:
  - +3.3V 7.8 -> 8.2 mV at 0.81 A.
  - Pack+ charger to Q3 12.1 -> 12.7 mOhm (VDD_BAK's In2 run beside the strip near U9).
  - VDD_SW to JP5 +0.2 mOhm.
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

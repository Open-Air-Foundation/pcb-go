"""Re-layout C, 2026-11-26: the load switch's last nets (Tanapat: "วาด load switch ต่อ"): Net-(U25-R1/C1) (C89.1, R76.1,
U25.6) and Net-(U25-R2) (U25.1, R77.1). By hand: layout/tools/load_switch/ls_finish.py, whose docstring says why each piece
moves. usage: <KiCad python> relayout_2026-11-26_load_switch.py BOARD.kicad_pcb    (project files beside it; after
relayout_2026-11-26_u17.py and the PRTRG ECO)

- C89.1 was walled in on F.Cu by +3.3V (U25.4 -> R76.2 -> JP4.3 through the column) and VDD_SW. No via fits under the column
  (U16's B.Cu pads), and In2 under U25 is Pack+. U25.4 gets a +3.3V plane via at (148.20, 110.54), in the one via row there
  (between U16 pads 4 and 3, where In2 is the +3.3V plane). The +3.3V piece R76.2 -> JP4.3 goes; JP4.3 keeps its plane via.
  C89.1 runs west of the column to R76.1, and R76.1 runs straight to U25.6.
- EN_SW's via at (148.16, 113.10), from the U17 step, stood between R76.1 and U25.6. EN_SW now leaves U25.5 east under
  U25's body to a via at (150.40, 112.305), then B.Cu onto its old run. VDD_S12's F.Cu run under U25 goes; VDD_S12 drops to
  its B.Cu run at a new 0.5/0.3 via (150.049, 113.49).
- R2: the GND track R77.2 -> via (152.24, 113.87) crossed between U25.1 and R77.1. It goes; R77.2/C50.1's GND gets a via at
  (150.20, 114.00). At (150.20, 114.53), on the GND line, the via cut PMID's 0.5 mm In2 strip (DRC: PMID unconnected).
Checks: DRC 172 -> 172, the same items (scratch copies); parity 0; unconnected 49 -> 46 (the three load switch items).
angles.py 0, bend check 0, pad audit 0 off-centre (591 pads at the centre, 586 before); free ends, twins, doubled pieces
and vias in pads as before. Zones the same pieces: +3.3V In2 2419.1 -> 2419.4 mm2, Pack+ -0.5, GND -1.3, VDD_SW -1.3 mm2;
no plane neck. DC solver: VDD_S12 JP4 -> U16 23.8 -> 8.4 mOhm; the rest within 0.1 mV.
15 pieces out (EN_SW 5, +3.3V 3, VDD_S12 4, GND 3), 19 in (15 tracks, 4 vias); no group, unlocked.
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

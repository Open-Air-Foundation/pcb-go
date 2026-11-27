"""Re-layout C, 2026-11-26: VDD_SW's In3 link through the BT1/AE1 neck clear of AE1's 2.0 mm (Tanapat marked it on a
screenshot: "เช็คอันนี้หน่อย"). usage: <KiCad python> relayout_2026-11-26_vdd_sw_neck.py BOARD.kicad_pcb (project files
beside it; after relayout_2026-11-26_co_part1.py). Plan: layout/tools/ae1/vdd_sw_neck.py.
The 0.3 mm track joins the top band's VDD_SW pour (In3, 123 mm2) to the main pour.
- Its diagonal came 1.964 mm from AE1's pads, against the 2.0 mm of R-V3-31. It moves 0.1 mm towards ePaper BUSY:
  2.06 mm from AE1, 0.17 mm from BUSY.
- It now ends inside the east strip's pour along y 71.0.
Checks:
- DRC 172 -> 172, the same items (scratch copies).
- AE1: only the feed GNSS_T (1.34 mm, allowed by R-V3-31) is left within 2.0 mm.
- Everything else as before. DC: VDD_SW to JP5 61.6 -> 61.4 mOhm.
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

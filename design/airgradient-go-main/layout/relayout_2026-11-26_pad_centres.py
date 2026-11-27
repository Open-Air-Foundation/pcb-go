"""Re-layout C, 2026-11-26: the tracks of the watchdog and memory step end on their pads' centres (Tanapat circled U26.8, where
SD_DAT1 stopped at the pad's edge: "ลากให้มันเริ่มที่จุดกึ่งกลางของ pad สิเพิ่มในกฏด้วยแล้วก็เช็คใหม่ทั้งวงจร"; rule RT-10 in the
pcb-layout-rules skill). usage: <KiCad python> relayout_2026-11-26_pad_centres.py BOARD.kicad_pcb    (after relayout_2026-11-26_wd_mem.py)

tools/angles/pad_centres.py with GROUP wd-mem: 14 track ends inside a pad but 0.006-0.817 mm off its centre (U26 pads 1, 2, 3,
5, 7, 8, R54, R58, R64, R66, C33, U7.3, U7.4, U4.8: pad_exits.py had moved them onto the grid and the stubs to the centre
went as in-pad slivers). Each end slides along its own line to where a straight or 45-degree jog reaches the centre while
turning no more than 45 degrees from the line, and the jog is added. 13 jogs lie inside their pads (no copper outside the
pad changes); SD_DAT2 at U26.1 ran along the pad's lower edge, so its jog starts 0.34 mm right of the pad.
(A first version jogged at any angle and left ten 90- and 135-degree turns inside pads: never installed as such, replaced.)
Checks: angles.py corner / off-grid / short cut 0, pad ends 278 -> 264 (the rest of the board, see the whole check of
2026-11-26), pad bends 2 (C27.1, C20.2, older); DRC 113 -> 113, parity 0, unconnected 67, the same items; bend check 0;
no pad exit off the grid, in-pad sliver, free end, loose via, doubled piece, twin or loop; zone fills unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


def key(t):
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", len(missing), missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
groups = {g.GetName(): g for g in b.Groups()}
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))

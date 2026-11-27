"""Re-layout C, 2026-11-25: every bend off the 45-degree house rule fixed (Tanapat, on a screenshot of C25's GND lead leaving
its pad at 122.6 degrees: "หักแบบนี้โอเคใช่ไหม", then "แก้จุดหัก"). Run after relayout_2026-11-25_a1b12_gnd.py.
usage: <KiCad python> relayout_2026-11-25_bends.py BOARD.kicad_pcb    (project files beside it)

1. Pad exits: 167 track pieces left a pad off the grid (tools/bends/pad_exits.py: off by 0.5 degrees or more). The bend
   check never saw them: a corner inside a pad is not counted. In each, the end inside the pad moved, still at least
   0.03 mm inside the pad edge, onto the grid direction nearest the piece's own; the other end stayed. DRC put none back.
   They were in all groups and in ungrouped copper (75 of them), hand edits included: only the end inside the pad moved.
2. FPC1's capacitor nodes C58, C53, C51 on B.Cu (the e-paper step had left ccd19ab5's stubs over the router's pieces and
   2-degree diagonals, which item 1 turned into two 133-degree corners): each one 45-degree piece from its via and a
   straight drop into its pin, 0.25 mm.
3. The six corners the bend check had reported since the power steps: +5V twice, /REGN, VBUS on In2 and Q3's gate line
   cut to 45 degrees; BAT+_RS at Q3.A1 (two vias on off-grid pieces) redrawn, both vias at 45 degrees to one point and a
   0.45 mm piece into the pad.
The copper is replayed from relayout_2026-11-25_bends.json (nm; 'remove' and 'add', each added item with its group, ''
for none). Checks on the installed board: DRC 115 -> 115, no new item; parity 0; unconnected 104; bend check 6 -> 0; no
pad exit off the grid; DC solver: BAT+_RS 4.6 -> 4.7 mOhm, VBUS, SYS, +5V, PMID, GND unchanged.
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
for k in d["remove"]:
    t = have.get(json.dumps(k))
    assert t is not None, ("not on the board (already applied?)", k)
    b.Delete(t)
groups = {g.GetName(): g for g in b.Groups()}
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

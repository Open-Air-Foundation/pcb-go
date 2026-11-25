"""Give each re-imported part the footprint it had on v3-reroute, at its new place.

The strip deleted the footprints and the import brought them back from the library. That lost what had been
set on the board, part by part: labels of 0.5 mm set in rows (the library's are 1 mm, on top of their
neighbours), silkscreen outlines trimmed where they lay on a neighbour's pads (L3, Q5, F2), 3D models seated
on the board (U8 and U3 sat inside it), courtyards. This script puts the old footprint of every part that
v3-reroute had in place of the imported one: same position, turn and side as the import now has, pad nets
of the import (they come from the schematic of today). A label so keeps its place relative to its part.

Labels that then meet something new are found by DRC and set again by pcb_silk.py (run it with --keep for
all the others). The parts that are new (D6, Q7, R78) only get the 0.5 mm text.

The two logos and the board's name stood where CN3 stands now: they move to where the BMS stood, below the cell.

Run once, with the board closed in KiCad:
  git show v3-reroute:PCB/airgradient-go-main/airgradient-go-main.kicad_pcb > /tmp/old.kicad_pcb
  <KiCad's python> silk_carry_over.py board.kicad_pcb /tmp/old.kicad_pcb
"""
import sys

import pcbnew

KEPT = {"U16", "BT1", "FPC1", "CN1", "CN2", "SW1", "SW2", "USB1", "U12", "U4"}     # never deleted: still the old footprints

board = pcbnew.LoadBoard(sys.argv[1])
old = pcbnew.LoadBoard(sys.argv[2])
mm, nm = pcbnew.ToMM, pcbnew.FromMM

swapped, fresh = 0, []
for imported in list(board.GetFootprints()):
    ref = imported.GetReference()
    if imported.GetPath().AsString() == "" or ref in KEPT:
        continue
    was = old.FindFootprintByReference(ref)
    if was is not None and was.m_Uuid.AsString() == imported.m_Uuid.AsString():
        continue                                   # already the old footprint
    if was is None or was.GetFPIDAsString() != imported.GetFPIDAsString() or was.IsFlipped() != imported.IsFlipped():
        label = imported.Reference()
        label.SetTextSize(pcbnew.VECTOR2I(nm(0.5), nm(0.5)))
        label.SetTextThickness(nm(0.1))
        fresh.append(ref)
        continue
    nets = {}
    for pad in imported.Pads():
        nets.setdefault(pad.GetNumber(), pad.GetNetname())
    fp = pcbnew.FOOTPRINT(was)
    board.Add(fp)
    fp.SetPosition(imported.GetPosition())
    fp.SetOrientationDegrees(imported.GetOrientationDegrees())
    fp.SetPath(imported.GetPath())
    fp.SetAttributes(imported.GetAttributes())
    fp.SetDNP(imported.IsDNP())
    fp.SetLocked(imported.IsLocked())
    fp.SetValue(imported.GetValue())
    for pad in fp.Pads():
        name = nets.get(pad.GetNumber(), "")
        net = board.FindNet(name) if name else None
        if net is not None:
            pad.SetNet(net)
        else:
            pad.SetNetCode(0)
    # BOARD.Delete, never BOARD.Remove: Remove hands the item back to Python and corrupts SWIG's type table.
    board.Delete(imported)
    swapped += 1

# The logos and the name that stood in the top-left corner, where CN3 and its jumper stand now.
MOVES = {"logo (106.5, 62.1)": (112.5, 98.6), "logo (106.5, 64.7)": (116.6, 98.6)}
moved = []
for fp in board.GetFootprints():
    if fp.GetPath().AsString() == "" and fp.GetFPIDAsString().endswith("LOGO") and not fp.IsFlipped():
        p = fp.GetPosition()
        key = f"logo ({mm(p.x):.1f}, {mm(p.y):.1f})"
        if key in MOVES:
            fp.SetPosition(pcbnew.VECTOR2I(nm(MOVES[key][0]), nm(MOVES[key][1])))
            moved.append(key)
for d in board.GetDrawings():
    if d.GetClass() == "PCB_TEXT" and d.GetText().startswith("GO-mainboard") and mm(d.GetPosition().y) < 80:
        d.Move(pcbnew.VECTOR2I(nm(5.6), nm(34.1)))
        moved.append("board name")

pcbnew.SaveBoard(sys.argv[1], board)
print(f"{swapped} footprints of v3-reroute put back; library footprints kept for: {', '.join(sorted(fresh)) or 'none'}; moved: {', '.join(moved) or 'nothing'}")

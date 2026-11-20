"""Strip the board down to the parts the enclosure fixes: the start of a new layout (Tanapat, 2026-11-20).

Kept, each where it stands:
  U16 (S12), BT1, FPC1, CN1, CN2, SW1, SW2, USB1, U12 (SHT4x), U4 (ESP32-C5 module);
  the outline and whatever 'Update PCB from Schematic' cannot bring back: the footprints without a schematic
  symbol (enclosure reference, the two screw holes, the SPS30's body, the logos), the board's name and licence
  text, the two mask openings at USB1, the rule areas of the enclosure and of the battery contacts.
Removed:
  every other footprint, every track and via, every copper zone, the route groups, the silkscreen frames and
  labels of the old blocks, and the rule areas of removed parts (cn3-plug, gnss-antenna, l2-noplane).

The schematic is not touched, so the removed parts come back unplaced with 'Update PCB from Schematic'.
Run once, with the board closed in KiCad:  <KiCad's python> strip_to_fixed_parts.py board.kicad_pcb
"""
import sys

import pcbnew

KEEP_PARTS = {"U16", "BT1", "FPC1", "CN1", "CN2", "SW1", "SW2", "USB1", "U12", "U4"}
KEEP_RULE_AREAS = {"enclosure-br", "enclosure-bl", "bt1-plus-clip", "bt1-minus-clip", "bt1-plus-pad", "bt1-minus-pad"}
BOARD_NAME_TEXT = "GO-mainboard"
SILK = (pcbnew.F_SilkS, pcbnew.B_SilkS)

path = sys.argv[1]
board = pcbnew.LoadBoard(path)

present = {f.GetReference() for f in board.GetFootprints()}
if KEEP_PARTS - present:
    sys.exit(f"not on the board: {sorted(KEEP_PARTS - present)}")
if not board.GetTracks():
    sys.exit("already stripped (the board has no track)")


def has_symbol(footprint):
    return footprint.GetPath().AsString() != ""


def is_old_block_silk(drawing):
    if drawing.GetLayer() not in SILK:
        return False
    is_text = drawing.GetClass() in ("PCB_TEXT", "PCB_TEXTBOX")
    return not (is_text and drawing.GetText().startswith(BOARD_NAME_TEXT))


# BOARD.Delete, never BOARD.Remove: Remove hands the item back to Python and corrupts SWIG's type table.
for group in list(board.Groups()):
    group.RemoveAll()
    board.Delete(group)

removed = {"tracks and vias": 0, "zones and rule areas": 0, "footprints": 0, "silkscreen items": 0}
for track in list(board.GetTracks()):
    board.Delete(track)
    removed["tracks and vias"] += 1
for zone in list(board.Zones()):
    if zone.GetIsRuleArea() and zone.GetZoneName() in KEEP_RULE_AREAS:
        continue
    board.Delete(zone)
    removed["zones and rule areas"] += 1
for footprint in list(board.GetFootprints()):
    if footprint.GetReference() in KEEP_PARTS or not has_symbol(footprint):
        continue
    board.Delete(footprint)
    removed["footprints"] += 1
for drawing in list(board.GetDrawings()):
    if is_old_block_silk(drawing):
        board.Delete(drawing)
        removed["silkscreen items"] += 1

pcbnew.SaveBoard(path, board)
print("removed:", ", ".join(f"{n} {what}" for what, n in removed.items()))
print("left:", len(board.GetFootprints()), "footprints,", len(list(board.Zones())), "rule areas,", len(list(board.GetDrawings())), "drawings")

"""Rule areas that keep footprints out of where a cable or its plug goes. Tracks, vias and pours may stay: they are flat.

  cn1-cable   from CN1's mouth north to the tab of the cell cut-out: the SPS30's cable (Tanapat, 2026-11-20)
  cn2-plug    before CN2's mouth, to the notch: the plug of the touch pad's cable

usage: <KiCad's python> cable_areas.py board.kicad_pcb     (board closed in KiCad; an area that exists is left alone)
"""
import sys

import pcbnew

AREAS = {"cn1-cable": (132.6, 97.4, 144.5, 107.7), "cn2-plug": (117.3, 60.7, 121.7, 68.2)}

board = pcbnew.LoadBoard(sys.argv[1])
have = {z.GetZoneName() for z in board.Zones()}
added = []
for name, (x0, y0, x1, y1) in AREAS.items():
    if name in have:
        continue
    area = pcbnew.ZONE(board)
    area.SetIsRuleArea(True)
    area.SetDoNotAllowFootprints(True)
    for off in (area.SetDoNotAllowTracks, area.SetDoNotAllowVias, area.SetDoNotAllowPads, area.SetDoNotAllowZoneFills):
        off(False)
    area.SetLayer(pcbnew.F_Cu)
    area.SetZoneName(name)
    area.Outline().NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        area.Outline().Append(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    board.Add(area)
    added.append(name)
pcbnew.SaveBoard(sys.argv[1], board)
print("rule areas added:", ", ".join(added) or "none")

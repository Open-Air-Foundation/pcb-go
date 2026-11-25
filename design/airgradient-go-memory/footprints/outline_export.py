"""Dump the memory module's board outline (Edge.Cuts) around J1's origin, for the footprints that draw it.

usage: <KiCad python> outline_export.py
       reads PCB/airgradient-go-memory/airgradient-go-memory.kicad_pcb, writes design/airgradient-go-memory/footprints/outline.json

The board's Edge.Cuts is the source (Tanapat drew its rounded corners in KiCad on 2026-11-23). Each shape becomes
{"line": [a, b]} or {"arc": [start, mid, end]}, in mm from J1's origin, KiCad axes (y down).
"""
import json
from pathlib import Path

import pcbnew

REPO = Path(__file__).resolve().parents[3]
b = pcbnew.LoadBoard(str(REPO / "PCB/airgradient-go-memory/airgradient-go-memory.kicad_pcb"))
o = b.FindFootprintByReference("J1").GetPosition()
P = lambda v: [round((v.x - o.x) / 1e6, 4), round((v.y - o.y) / 1e6, 4)]
shapes = []
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    if d.GetShape() == pcbnew.SHAPE_T_ARC:
        shapes.append({"arc": [P(d.GetStart()), P(d.GetArcMid()), P(d.GetEnd())]})
    elif d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        shapes.append({"line": [P(d.GetStart()), P(d.GetEnd())]})
    else:
        raise SystemExit(f"Edge.Cuts shape {d.GetShapeStr()} not handled")
out = REPO / "design/airgradient-go-memory/footprints/outline.json"
json.dump({"origin": "J1", "shapes": shapes}, open(out, "w"), indent=1)
print("wrote", out, len(shapes), "shapes")

"""Write the memory module's castellated footprint over TF1's land on the GO main board.

usage: <KiCad python> make_land.py
       writes libraries/airgradient-go-memory/airgradient-go-memory.pretty/TF-CARD-XG8P_Land_Castellated.kicad_mod

The pads sit where TF1's pads are (easyeda2kicad-oaf:TF-SMD_TF-CARD-XG8P-H1.5, origin at the footprint origin),
seen from the top, so the module placed over TF1 with the same origin and rotation lands on TF1's pads.
- Pads 2 to 7 (signals, 1.10 mm pitch, y +1.55): plated half-holes on the module's bottom edge between its legs,
  which runs through their centres. Drill 0.6 mm: 0.5 mm between holes (requirements R-07, DFM-12 hole >= 0.50,
  >= 0.50 apart). Pads 1 (DAT2) and 8 (DAT1) are not connected on the module and get no half-hole, so each leg's
  inner edge keeps DFM-12's 1 mm from the holes on both sides of it.
- Pads 9, 10, 11, 12 (TF1's shield tabs, x -/+6.88, y -/+4.15): half-holes on the side edges, drill 0.8 mm; the legs
  carry the lower two (Tanapat's sketch of 2026-11-23).
"""
import json
from pathlib import Path

import pcbnew

REPO = Path(__file__).resolve().parents[3]
LIB = REPO / "libraries/airgradient-go-memory/airgradient-go-memory.pretty"
NAME = "TF-CARD-XG8P_Land_Castellated"
EDGE_Y = 1.55                                     # the module's bottom edge: through the signal pads' centres
SIDE_X = 6.88                                     # the module's side edges: through the shield tabs' centres
TOP_Y = -8.06                                     # TF1's outline
SIGNALS = {2: 2.1, 3: 1.0, 4: -0.1, 5: -1.2, 6: -2.3, 7: -3.4}
TABS = {9: (-SIDE_X, -4.15), 10: (-SIDE_X, 4.15), 11: (SIDE_X, 4.15), 12: (SIDE_X, -4.15)}

nm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))

fp = pcbnew.FOOTPRINT(None)
fp.SetFPID(pcbnew.LIB_ID("airgradient-go-memory", NAME))
fp.SetLibDescription("GO memory module: castellated half-holes over TF1's land (TF-CARD XG8P H1.5), seen from the top")
fp.SetKeywords("castellated module TF microSD land")
fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
fp.Reference().SetPosition(V(0, TOP_Y - 0.8))
fp.Value().SetPosition(V(0, TOP_Y + 1.0))
fp.Value().SetLayer(pcbnew.F_Fab)


def castellated(number: int, x: float, y: float, size: tuple[float, float], drill: float) -> None:
    p = pcbnew.PAD(fp)
    p.SetNumber(str(number))
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetProperty(pcbnew.PAD_PROP_CASTELLATED)
    p.SetShape(pcbnew.PAD_SHAPE_RECT)
    p.SetSize(V(*size))
    p.SetDrillSize(V(drill, drill))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    p.SetPosition(V(x, y))
    fp.Add(p)



def draw_outline(fp, layer: int, width: float) -> None:
    """The module's outline from outline.json (outline_export.py: the board's Edge.Cuts around J1's origin)."""
    data = json.load(open(Path(__file__).with_name("outline.json")))
    for s in data["shapes"]:
        if "line" in s:
            g = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
            g.SetStart(V(*s["line"][0])); g.SetEnd(V(*s["line"][1]))
        else:
            g = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_ARC)
            g.SetArcGeometry(V(*s["arc"][0]), V(*s["arc"][1]), V(*s["arc"][2]))
        g.SetLayer(layer); g.SetWidth(nm(width))
        fp.Add(g)


for n, x in SIGNALS.items():
    castellated(n, x, EDGE_Y, (0.9, 1.8), 0.6)        # annular 0.15, 0.2 between pads
for n, (x, y) in TABS.items():
    castellated(n, x, y, (1.8, 1.4), 0.8)


def rect(layer: int, x0: float, y0: float, x1: float, y1: float, width: float) -> None:
    r = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT)
    r.SetStart(V(x0, y0)); r.SetEnd(V(x1, y1)); r.SetLayer(layer); r.SetWidth(nm(width))
    fp.Add(r)


draw_outline(fp, pcbnew.F_Fab, 0.1)                                        # the module's outline, a U
# courtyards round the pads only: the module's own parts sit between them
xs = sorted(SIGNALS.values())
rect(pcbnew.F_CrtYd, xs[0] - 0.65, EDGE_Y - 1.15, xs[-1] + 0.65, EDGE_Y + 1.15, 0.05)
for x, y in TABS.values():
    rect(pcbnew.F_CrtYd, x - 1.15, y - 0.95, x + 1.15, y + 0.95, 0.05)

LIB.mkdir(parents=True, exist_ok=True)
pcbnew.PCB_IO_KICAD_SEXPR().FootprintSave(str(LIB), fp)
print("wrote", LIB / f"{NAME}.kicad_mod")

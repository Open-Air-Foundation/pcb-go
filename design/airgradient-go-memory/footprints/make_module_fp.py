"""Write the main board's footprint for the GO memory module: TF1's land with the module's outline and 3D model.

usage: <KiCad python> make_module_fp.py
       writes libraries/airgradient-go-memory/airgradient-go-memory.pretty/GO_Memory_Module_Land.kicad_mod

The origin is TF1's (easyeda2kicad-oaf:TF-SMD_TF-CARD-XG8P-H1.5), so the footprint takes TF1's place on the main board
with the same position and rotation. Pads as TF1's land. Pads 1 and 8 (DAT2, DAT1) are not on the module: they keep
their copper for a microSD socket on the same land (R-V3-47, option B) but get no paste, because the module's edge
covers half of each and paste there would ball under it in reflow; a socket's pins 1 and 8 are soldered by hand. The 3D model is the module's own board exported to STEP with its
origin on J1 (`kicad-cli pcb export step --user-origin`), bottom at z = 0, so it needs no offset.
"""
import json
from pathlib import Path

import pcbnew

REPO = Path(__file__).resolve().parents[3]
LIB = REPO / "libraries/airgradient-go-memory/airgradient-go-memory.pretty"
NAME = "GO_Memory_Module_Land"
MODEL = "${KIPRJMOD}/../../libraries/airgradient-go-memory/airgradient-go-memory.3dshapes/GO_Memory_Module.step"
SIGNALS = {2: 2.1, 3: 1.0, 4: -0.1, 5: -1.2, 6: -2.3, 7: -3.4}       # TF1's pads, y +1.55, 0.80 x 1.50
SIG_Y = 1.55
TABS = {9: (-6.88, -4.15), 10: (-6.88, 4.15), 11: (6.88, 4.15), 12: (6.88, -4.15)}   # 1.45 x 2.00
SIDE_X, TOP_Y, LEG_Y = 6.88, -8.06, 5.6                                   # the module's outline (outline.json)

nm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))

fp = pcbnew.FOOTPRINT(None)
fp.SetFPID(pcbnew.LIB_ID("airgradient-go-memory", NAME))
fp.SetLibDescription("GO memory module (W25N512GV, castellated) on TF1's land of the GO main board 3.0; a microSD socket fits too (pads 1, 8 without paste)")
fp.SetKeywords("GO memory module castellated NAND W25N512 TF land")
fp.SetAttributes(pcbnew.FP_SMD)
fp.Reference().SetPosition(V(0, TOP_Y - 1.0))
fp.Value().SetPosition(V(0, -2.0))
fp.Value().SetLayer(pcbnew.F_Fab)


def pad(number: int, x: float, y: float, w: float, h: float, paste: bool = True) -> None:
    p = pcbnew.PAD(fp)
    p.SetNumber(str(number))
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetShape(pcbnew.PAD_SHAPE_RECT)
    p.SetSize(V(w, h))
    ls = pcbnew.PAD.SMDMask()
    if not paste:
        ls.RemoveLayer(pcbnew.F_Paste)
    p.SetLayerSet(ls)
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
    pad(n, x, SIG_Y, 0.8, 1.5)
for n, x in {1: 3.2, 8: -4.5}.items():               # TF1's DAT2 and DAT1: copper for a socket, no paste
    pad(n, x, SIG_Y, 0.8, 1.5, paste=False)
for n, (x, y) in TABS.items():
    pad(n, x, y, 1.45, 2.0)


def line(layer: int, a, b, width: float) -> None:
    s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetLayer(layer); s.SetWidth(nm(width))
    fp.Add(s)


draw_outline(fp, pcbnew.F_Fab, 0.1)
# silkscreen: the module's top edge with its 0.5 mm corners and the side edges between the tab pads, 0.15 mm outside
R, S, CY = 0.5, SIDE_X + 0.15, TOP_Y + 0.5
line(pcbnew.F_SilkS, (-(SIDE_X - R), TOP_Y - 0.15), (SIDE_X - R, TOP_Y - 0.15), 0.12)
for sgn in (-1, 1):
    a = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_ARC)
    cx = sgn * (SIDE_X - R)
    k = 0.70710678 * (R + 0.15)
    a.SetArcGeometry(V(cx, TOP_Y - 0.15), V(cx + sgn * k, CY - k), V(sgn * S, CY))
    a.SetLayer(pcbnew.F_SilkS); a.SetWidth(nm(0.12))
    fp.Add(a)
    line(pcbnew.F_SilkS, (sgn * S, CY), (sgn * S, -5.35), 0.12)
    line(pcbnew.F_SilkS, (sgn * S, -2.95), (sgn * S, 2.95), 0.12)
dot = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)   # orientation: pad 9's side, between the top corner and the tab
dot.SetCenter(V(-S - 0.45, -6.6)); dot.SetEnd(V(-S - 0.45 + 0.15, -6.6))  # (the corner itself is U15's pad 2)
dot.SetLayer(pcbnew.F_SilkS); dot.SetWidth(nm(0.12)); dot.SetFilled(True)
fp.Add(dot)
crt = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT)
crt.SetStart(V(-7.86, TOP_Y - 0.25)); crt.SetEnd(V(7.86, LEG_Y + 0.25))
crt.SetLayer(pcbnew.F_CrtYd); crt.SetWidth(nm(0.05))
fp.Add(crt)

m = pcbnew.FP_3DMODEL()
m.m_Filename = MODEL
m.m_Show = True
fp.Models().push_back(m)

LIB.mkdir(parents=True, exist_ok=True)
pcbnew.PCB_IO_KICAD_SEXPR().FootprintSave(str(LIB), fp)
print("wrote", LIB / f"{NAME}.kicad_mod")

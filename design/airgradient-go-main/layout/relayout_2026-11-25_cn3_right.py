"""Re-layout C, 2026-11-25: CN3 (the I2C expansion header, HCZZ0032-5 side entry) from the top-left corner to the right edge
beside U5 (Tanapat, on a 3D screenshot with CN3 circled and an arrow to the bare board east of C30/C6, below R44: "ย้ายมา
ตรงนี้แล้วเดิน trace ใหม่"). New group 'cn3'.
usage: <KiCad python> relayout_2026-11-25_cn3_right.py BOARD.kicad_pcb    (project files beside it)

Start: the board as Tanapat saved it (564175f6: C40 moved beside CN3 pin 5 and CN3's SCL/SDA/VDD_CN3 leads redrawn by hand).
1. CN3 at (159.6, 118.75), rot 90: mouth to the right edge as it was to the top edge, its mounting tabs 1.66 mm from the edge
   as before (pins 1-5 at x 157.65, y 120.75 to 116.75; box x 157.05-162.57, y 114.97-122.53, 0.30 mm above JP3), locked.
   JP6 (its VDD_SW / +3.3V supply jumper) and C40 (its 1 uF) go with it into the strip between R44 and CN3: JP6 at
   (159.6, 113.8) rot 0, C40 at (157.65, 113.85) rot 270 straight above pin 5. Left behind, VDD_CN3 would cross the board
   (about 60 mm). C30's reference moves west of C30 (it lay on CN3 pin 5).
2. The old corner: copper that reached only CN3, JP6 or C40 goes, by what the copper touches (20 pieces of SCL, SDA,
   VDD_CN3, VDD_SW, +3.3V; CN2's own leads and vias stay), and the 0.05 mm SDA piece left inside CN2's via (113.4, 65.44).
   The VDD_SW link of the e-paper step (In3 y 69.99, F.Cu over FPC1, In3 y 67.49, two 0.3/0.15 vias) fed only JP6.1 through
   the In3 pour north-west of the cell cut-out: it goes, and with it that pour island (no pad left in it; VDD_SW's
   unconnected count unchanged).
3. New copper: VDD_CN3 0.3 mm JP6.2 -> C40.2 -> CN3.5; 0.4/0.2 vias for JP6.1 (VDD_SW, In3) and JP6.3 (+3.3V, In2); GND vias
   for C40.1, CN3.1 and both tabs (tab 6's via kept off U16's GND pad 8 under it on B.Cu). SCL and SDA from pins 3 and 4 by
   the grid router (scratch step43, tools/epaper_router with the I2C islands only): F.Cu out of the pins, B.Cu at 45 degrees
   to the bus at U23 (SCL to the lead of U23.10, SDA to the via (151.262, 107.64)); ends redrawn as 45-degree legs.
   SCL 258.3 -> 265.1 mm, SDA 258.8 -> 265.0 mm (bus capacitance up by about 1 pF).
Every new via at least 0.19 mm from any pad on F.Cu or B.Cu. Checks on the installed board: DRC 116 -> 115 (C40's reference
over the board edge gone), no new item; parity 0; unconnected 249 -> 245 (GND 134 -> 130: CN3's three GND pads and C40.1;
U16 pad 8 waits for the GND step); no loop or spur in 'cn3'; bend check unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
A = lambda deg: pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T)

cn3 = b.FindFootprintByReference("CN3")
assert abs(cn3.GetPosition().x - nm(106.9)) < 1000, "CN3 is not at its old place (already applied?)"
# ref: (x, y, rotation, reference text x, y, text angle)
PLACE = {"CN3": (159.6, 118.75, 90, 159.6, 118.75, 90), "JP6": (159.6, 113.8, 0, 159.6, 112.25, 0),
         "C40": (157.65, 113.85, 270, 156.95, 113.85, 90)}
for r, (x, y, rot, tx, ty, ta) in PLACE.items():
    f = b.FindFootprintByReference(r)
    f.SetOrientation(A(rot)); f.SetPosition(V(x, y))
    t = f.Reference(); t.SetPosition(V(tx, ty)); t.SetTextAngle(A(ta))
cn3.SetLocked(True)
t = b.FindFootprintByReference("C30").Reference(); t.SetPosition(V(153.45, 116.84)); t.SetTextAngle(A(90))


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {json.dumps(key(t)): t for t in b.GetTracks()}
for k in d["remove"]:
    t = have.get(json.dumps(k))
    assert t is not None, ("not on the board", k)
    b.Delete(t)
groups = {g.GetName(): g for g in b.Groups()}
if "cn3" not in groups:
    g = pcbnew.PCB_GROUP(b); g.SetName("cn3"); b.Add(g); groups["cn3"] = g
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
print("done: CN3, JP6, C40 moved; %d removed, %d added" % (len(d["remove"]), len(d["add"])))

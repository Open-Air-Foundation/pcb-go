"""Re-layout C, 2026-11-25: U26's own passives in one column at its east edge (Tanapat: "ตัว RLC ของ U26 ควรที่จะอยู่ใกล้มันแล้วจัด
ให้เป็นระเบียบ ช่วยทำหน่อย"). usage: <KiCad python> relayout_2026-11-25_u26_rlc.py BOARD.kicad_pcb (project files beside it)

The microSD-socket option's parts (all not fitted; with the memory module fitted they stay empty) at x 131.91 with the pitch
R54 and R3 already had (2.14 mm), top to bottom: C42 1 uF, C71 0.1 uF (the nearer one to the module's pads), R54, R3,
R58. R54 and R3 stay where they were with their copper; C42 and C71 come from 8 mm below U26 (under R64), R58 from the west
side among U17's parts. Below U26 is U4's pad row and above it the cell cut-out, so the east edge, between U26's courtyard
and the rule area cn1-cable (no footprints from x 132.6), is the one free strip; C71/C42 stand about 8 mm from the VDD
pad as before (GEN-01's 2 mm cannot be met outside the socket's body). Their old +3.3V leads and vias go (7 tracks,
2 vias); new leads to the In2 plane by tools/power_rails/rails_route.py, each a straight track from the pad centre to its
0.5/0.3 via (C42 north, C71 north-west, R58 east in cn1-cable, where vias may stand); R61.2, whose lead ran over R58's,
gets its own via at the spot R58's had. Labels by pcb_silk (0.5 mm, 0.15 mm stroke): C71, R54, R3, R58 in one line east
of the column, C42 above its part (the cut-out's edge is beside it). The data (nm) is in relayout_2026-11-25_u26_rlc.json.
Checks: DRC 115 -> 115, no new item; parity 0; unconnected 283 (GND and SD_DAT1/2 of these parts are not routed yet);
bend check no new finding; no rail unconnected.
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
grp = next(g for g in b.Groups() if g.GetName() == "power-rails")
for k in d["add"]:
    if k[0] == "V":
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); v.SetWidth(k[4]); v.SetDrill(k[5])
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetIsFree(True); o = v
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(True); b.Add(o); grp.AddItem(o)
for f_ in d["footprints"]:
    f = b.FindFootprintByReference(f_["ref"])
    f.SetOrientationDegrees(f_["rot"]); f.SetPosition(pcbnew.VECTOR2I(f_["x"], f_["y"]))
    t = f.Reference(); s = f_["text"]
    t.SetTextAngleDegrees(s["angle"]); t.SetPosition(pcbnew.VECTOR2I(s["x"], s["y"])); t.SetVisible(s["visible"])
    t.SetTextHeight(s["h"]); t.SetTextWidth(s["w"]); t.SetTextThickness(s["th"])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added, %d parts placed" % (len(d["remove"]), len(d["add"]), len(d["footprints"])))

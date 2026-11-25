"""Re-layout C, 2026-11-24: U5's SW and GND vias as TI's layout example has them (SLUSEG4C 11.1 items 2 to 5, Fig 11-2/11-3).
usage: <KiCad python> s8_ti.py BOARD.kicad_pcb

TI returns SW from the inductor through an inner layer to "the SW pin with multiple vias" under the IC (a 2 x 4 array of small
vias), and every capacitor ground to "IC GND pin through multiple vias under the IC". The package's free middle (0.8 x 1.8 mm,
the same in TI's land pattern, p87) takes one column of vias at JLC's 0.2 mm hole spacing, three 0.5/0.3 since the last change.
Added here, in the long pads themselves (filled and capped, as the C30 via-in-pad already is):
  - three 0.3/0.15 on pin 16 (SW), x 152.05 / 152.45 / 152.85, where the current enters;
  - two 0.3/0.15 on pin 15 (GND), offset half a pitch, into the GND planes (the one under the IC went in the last change).
In2 under the east pins becomes SW (PMID's way north moves 0.66 mm east, 80 mA), so those vias reach the island.
Not followed: CBTST and a redundant SW pour on the bottom (Fig 11-4): the S12 (U16) sits under the charger on that side.
"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
grp = next(g for g in b.Groups() if g.GetName() == "charger-power")
for net, pts in (("/SW", ((152.05, 117.965), (152.45, 117.965), (152.85, 117.965))), ("GND", ((152.25, 118.365), (152.65, 118.365)))):
    for x, y in pts:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(nm(x), nm(y))); v.SetWidth(nm(0.3)); v.SetDrill(nm(0.15))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net)); v.SetIsFree(False); v.SetLocked(True)
        b.Add(v); grp.AddItem(v)
# the pads' own copper along their length (so the vias in them join the copper the solver and DRC see the same way)
for net, y in (("/SW", 117.965), ("GND", 118.365)):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(nm(151.9), nm(y))); t.SetEnd(pcbnew.VECTOR2I(nm(152.85), nm(y))); t.SetWidth(nm(0.2))
    t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); t.SetLocked(True)
    b.Add(t); grp.AddItem(t)
# In2 under pin 16 was PMID (its way north, 80 mA): PMID now goes up x 152.46 to 153.05 (west of C2's SW via) and over to
# the east piece above y 117.45; the SW island takes y 117.6 to 118.8 out to x 153.05, under pin 16's vias
def reshape(net, pts):
    z = next(z for z in b.Zones() if z.GetNetname() == net and z.GetLayer() == pcbnew.In2_Cu and z.GetParentGroup()
             and z.GetParentGroup().GetName() == "charger-power")
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts:
        o.Append(nm(x), nm(y))
reshape("PMID", [(144.07, 114.26), (153.05, 114.26), (153.05, 117.0), (155.34, 117.0), (155.34, 118.76), (153.96, 118.76),
                 (153.96, 117.45), (152.46, 117.45), (152.46, 114.96), (144.07, 114.96)])       # west of C2's SW via, then east
reshape("/SW", [(150.325, 116.923), (152.415, 116.923), (152.415, 117.6), (153.05, 117.6), (153.05, 118.8), (152.415, 118.8),
                (152.415, 120.773), (153.075, 120.773), (153.075, 123.073), (150.925, 123.073), (150.925, 119.773), (150.325, 119.173)])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")

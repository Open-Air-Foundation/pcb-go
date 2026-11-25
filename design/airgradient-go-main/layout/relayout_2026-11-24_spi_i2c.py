"""Re-layout C, 2026-11-24: the SPI and I2C buses (Tanapat: "ลาก SPI กับ I2c bus เลย"). Group 'spi-i2c', locked.
usage: <KiCad python> relayout_2026-11-24_spi_i2c.py BOARD.kicad_pcb    (the board's .kicad_pro and .kicad_dru beside it)

Nets: SDA, SCL; SCLK, MISO, MOSI, NAND CS (U4 to R63-R67, U26, R3); ePaper SCLK, MOSI, CS, D/C, BUSY, RES (to FPC1).
The copper is replayed from relayout_2026-11-24_spi_i2c.json (481 tracks, 68 vias). How it was made, with the tools in
tools/spi_i2c_router/ (scratch step34 of the session):
  1. copy_try.py + prune.py: these nets' F.Cu, In3 and B.Cu copper of the routed board ccd19ab5 copied, except at the
     parts that moved since (R63-R67, U5, U17, U23); every piece DRC finds clashing with today's copper dropped, then
     every chain that reaches no pad. In2 pieces left out: In2 carries the power pours now.
  2. obst_dump.py + route.py: a grid router (0.05 mm, F.Cu / In3 / B.Cu, 45-degree turns only, 0.4/0.2 vias) joins the
     islands left. Obstacles: other copper at the net-class clearance, hole clearance (NPTH too), the outlines of power
     pours on the routing layers (a signal never cuts a pour), In2's power pours for vias, no In3 under In2's switch
     node, nothing under L2 on In3/B.Cu, no B.Cu track and no via under either battery clip plate (R-V3-42).
     apply_paths2.py lands every end square on its pad, via or track centre.
  3. The ePaper lines: the copied F.Cu bundle up the left strip is cut at y 76 and the lines go down on In3 (prepB.py),
     because at the strip's foot the cell's peg, U17 and the In2 CELL- return leave no way for six lines on F.Cu; order
     CS, RES, SCLK, D/C, then MOSI and BUSY with the whole board open (they go round the right side on In3/B.Cu).
  4. cleanup.py (dangling tails), dejog.py (jogs under 0.2 mm), tidy_grp.py (pcb_tidy on this group only: necks back to
     the 0.2 mm class width, corners cut to 45 degrees, T's split), fix7.py (seven spots by hand). pcb_tidy also split
     five tracks of other nets at the T's that ended on them (GND at C23 and U19, U19-VIN1, VBUS on In2): copper
     unchanged; replayed below as 'split'.
Left open: U5's SDA and SCL (pins 12, 13). The channel between U5's south pins and L1 has one F.Cu lane out (CE needs it
to R4) and In2's switch-node island under it; they wait for a decision with CE and CHG_INT.
Checks on the installed board: DRC 114 -> 114, no new item, parity 0, unconnected 417 -> 373; RT-01/RT-02 bend check of
these nets 0 corners, 0 acute or mid-track junctions; nothing else moved.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
data = json.loads((Path(__file__).with_suffix(".json")).read_text())
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
mm = lambda v: v / 1e6
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
NETS = {t["net"] for t in data["tracks"]}
assert not any(t.GetNetname() in NETS for t in b.GetTracks()), "already applied: these nets have copper"
grp = pcbnew.PCB_GROUP(b)
grp.SetName("spi-i2c")
b.Add(grp)
for t in data["tracks"]:
    k = pcbnew.PCB_TRACK(b)
    k.SetStart(V(*t["a"])); k.SetEnd(V(*t["b"])); k.SetWidth(nm(t["w"])); k.SetLayer(b.GetLayerID(t["layer"]))
    k.SetNet(b.FindNet(t["net"])); k.SetLocked(True); b.Add(k); grp.AddItem(k)
for v in data["vias"]:
    k = pcbnew.PCB_VIA(b)
    k.SetPosition(V(*v["at"])); k.SetWidth(nm(v["size"])); k.SetDrill(nm(v["drill"])); k.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    k.SetNet(b.FindNet(v["net"])); k.SetIsFree(True); k.SetLocked(True); b.Add(k); grp.AddItem(k)
for net, layer, a, c, q in data["split"]:
    lid = b.GetLayerID(layer)
    t = next(t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and t.GetLayer() == lid
             and {(round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)), (round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3))}
             == {tuple(a), tuple(c)})
    a_is_start = (round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)) == tuple(a)
    f = t.GetEnd() if a_is_start else t.GetStart()
    far = pcbnew.VECTOR2I(f.x, f.y)                     # a copy: the getter's vector follows the track
    (t.SetEnd if a_is_start else t.SetStart)(V(*q))
    u = pcbnew.PCB_TRACK(b); u.SetStart(V(*q)); u.SetEnd(far); u.SetWidth(t.GetWidth()); u.SetLayer(lid); u.SetNet(t.GetNet())
    u.SetLocked(t.IsLocked()); b.Add(u)
    g = t.GetParentGroup()
    if g:
        g.AddItem(u)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d tracks, %d vias, %d tracks split" % (len(data["tracks"]), len(data["vias"]), len(data["split"])))

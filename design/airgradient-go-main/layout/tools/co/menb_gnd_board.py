"""Board side of the MENB-to-GND ECO (2026-11-26, eco/sch_eco_2026-11-26_menb_gnd.py; Tanapat: "เลือก (ก)").
usage: KPY menb_gnd_board.py BOARD.kicad_pcb   (run before pcb_import, while the net /CO_MENB still exists)
- R70's footprint goes (pcb_import never deletes).
- CO_MENB's copper goes: the In3 run, the via at (144.6, 104.6) and R70.1's F.Cu stub.
- The via in U22.2's centre stays as a GND via (0.3/0.15), so MENB reaches the GND planes (In1, In4) right at the pin.
- R70.2's VDD_BAK via at (146.61, 104.9) stays: it links VDD_BAK's In2 diagonal to the B.Cu line."""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
nm = lambda v: int(round(v * 1e6))
f = b.FindFootprintByReference("R70")
assert f is not None, "R70 not on the board"
b.Remove(f)
gone = [t for t in b.GetTracks() if t.GetNetname() == "/CO_MENB"]
assert len(gone) == 6, ("CO_MENB pieces", len(gone))      # 2 vias, 2 In3 pieces, 2 F.Cu pieces
for t in gone:
    b.Remove(t)
v = pcbnew.PCB_VIA(b)
v.SetPosition(pcbnew.VECTOR2I(nm(149.11), nm(102.5))); v.SetWidth(nm(0.3)); v.SetDrill(nm(0.15))
v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.GetNetsByName()["GND"]); v.SetIsFree(True); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("R70 out, CO_MENB copper out (%d pieces), GND via in U22.2" % len(gone))

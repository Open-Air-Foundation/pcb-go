"""Re-layout C, 2026-11-25: two spots of +3.3V tidied (Tanapat, on a screenshot of R61 and the row C24/R31/R33/R37:
"แก้ไขตรงนี้ด้วย"). usage: <KiCad python> relayout_2026-11-25_rail_tidy.py BOARD.kicad_pcb

1. R61.2's lead to its via (112.012, 104.19): it had kept a 0.1 mm stub from R58's old lead (relayout_2026-11-25_u26_rlc.py)
   and a jog before the via; now one 45-degree leg from the pad centre and a straight drop into the via.
2. The loop over R33 and R37: copied from the routed board ccd19ab5 with a via at (112.65, 105.71) that prune_rails.py
   dropped (it clashed), so the rest ran up from R33.2, across and down into R37.2 beside the straight link the four
   pads 2 already share. The seven pieces of the loop go. tools: scratch step40/loops.py finds no other loop in the
   group 'power-rails'.
"""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
grp = next(g for g in b.Groups() if g.GetName() == "power-rails")
GONE = [((111.118, 102.293), (111.362, 102.49)), ((111.362, 102.49), (112.112, 103.24)), ((112.112, 103.24), (112.212, 103.24)),
        ((112.112, 103.24), (112.012, 103.34)), ((112.012, 103.34), (112.012, 104.19)),
        ((112.232, 105.97), (112.232, 106.49)), ((112.492, 105.71), (112.232, 105.97)), ((112.652, 105.71), (112.492, 105.71)),
        ((112.652, 105.71), (112.842, 105.71)), ((112.842, 105.71), (113.117, 105.71)), ((113.117, 105.71), (113.162, 105.755)),
        ((113.162, 105.755), (113.162, 106.49))]
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "+3.3V" and t.GetLayer() == pcbnew.F_Cu]
for a, c in GONE:
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not found (already applied?)", a, c)
    tr.remove(hit[0])
    b.Delete(hit[0])
for a, c in (((111.118, 102.293), (112.012, 103.187)), ((112.012, 103.187), (112.012, 104.19))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(nm(a[0]), nm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(nm(c[0]), nm(c[1])))
    t.SetWidth(nm(0.3)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("+3.3V")); t.SetLocked(True); b.Add(t); grp.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d pieces out, R61.2's lead in two" % len(GONE))

"""Remove the two GND pieces lying wholly inside U22 pad 15 (DNP), joined to nothing outside it."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
p = [q for q in b.FindFootprintByReference("U22").Pads() if q.GetNumber() == "15"][0]
poly = p.GetEffectivePolygon(pcbnew.F_Cu)
kill = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == "GND" and t.GetLayer() == pcbnew.F_Cu
        and poly.Contains(t.GetStart()) and poly.Contains(t.GetEnd())]
pts = {(t.GetStart().x, t.GetStart().y) for t in kill} | {(t.GetEnd().x, t.GetEnd().y) for t in kill}
for t in b.GetTracks():                        # nothing else may end on them
    if t in kill or t.Type() == pcbnew.PCB_VIA_T: continue
    if t.GetNetname() == "GND" and t.GetLayer() == pcbnew.F_Cu:
        for e in (t.GetStart(), t.GetEnd()):
            assert (e.x, e.y) not in pts, "joined"
for v in b.GetTracks():
    if v.Type() == pcbnew.PCB_VIA_T and (v.GetPosition().x, v.GetPosition().y) in pts:
        raise SystemExit("via on it")
print([(t.GetStart().x / 1e6, t.GetStart().y / 1e6, t.GetEnd().x / 1e6, t.GetEnd().y / 1e6) for t in kill])
for t in kill: b.Delete(t)
pcbnew.SaveBoard(sys.argv[1], b)

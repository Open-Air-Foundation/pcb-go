"""REGN's branch to R10.1 (PMID_GD pull-up, micro-amps) ran on B.Cu along y 115.65 from a via above U5.2 to a via at
(145.9, 115.645): it walls in the north pins 3 and 4. The branch and both vias go (the pin-2 lead and the run to C8 meet
end to end on F.Cu at (151.785, 115.45)); the router lays REGN to R10.1 again with the other nets. usage: KPY regn_free.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6)); n = 0
for t in list(b.GetTracks()):
    if t.GetNetname() != "/REGN": continue
    if t.GetClass() == "PCB_VIA":
        b.Delete(t); n += 1; continue
    pts = [(t.GetStart().x / 1e6, t.GetStart().y / 1e6), (t.GetEnd().x / 1e6, t.GetEnd().y / 1e6)]
    if t.GetLayer() == pcbnew.B_Cu or all(x < 146.5 for x, y in pts):
        b.Delete(t); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print("REGN branch pieces removed:", n)

"""Blocked best path (house rule): the three NAND SPI lines run best straight down from U26's pads 3, 5, 7 through the
module's open notch to R66, R64, R67, and NAND CS's F.Cu diagonal from U26.2 to its via (122.372, 108.43) crosses all
three. That diagonal goes (the via and CS's B.Cu run to U4.19 stay); the router lays CS again after the SPI lines.
usage: KPY cs_free.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
GONE = [((125.551, 103.551), (124.962, 104.14)), ((124.962, 104.14), (124.962, 104.19)), ((124.962, 104.19), (121.962, 107.19)),
        ((121.962, 107.19), (121.762, 107.19)), ((121.762, 107.19), (121.462, 107.49)), ((121.462, 107.49), (121.462, 107.84)),
        ((121.462, 107.84), (121.862, 108.24)), ((121.862, 108.24), (122.182, 108.24)), ((122.182, 108.24), (122.372, 108.43))]
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/NAND CS" and t.GetLayer() == pcbnew.F_Cu]
for a, c in GONE:
    hit = [t for t in tr if {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not on the board (already applied?)", a, c)
    tr.remove(hit[0]); b.Delete(hit[0])
pcbnew.SaveBoard(path, b); print("NAND CS diagonal out: %d pieces" % len(GONE))

"""The four enclosure holes lose their copper: plated pads of 2.6 mm with no net become plain holes of 1.82 mm.

They stand at (102.712, 126.88) and (102.712, 132.38) on the west side, inside U4's antenna keepout, and at
(161.212, 126.88) and (161.212, 132.38) on the east side. Each was a through-hole pad with a 2.6 mm ring on all six
copper layers and no net. Now: NPTH, pad size equal to the hole, as BT1's two peg holes already are.
usage: KPY relayout_2026-12-02e_enclosure_holes.py BOARD   (written in place, project files beside it)"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
HOLES = [(102.712, 126.88), (102.712, 132.38), (161.212, 126.88), (161.212, 132.38)]
done = []
for f in b.GetFootprints():
    for p in f.Pads():
        at = (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
        if any(abs(at[0] - x) < 0.002 and abs(at[1] - y) < 0.002 for x, y in HOLES):
            assert p.GetNetname() == "" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetDrillSizeX() == nm(1.82), (at, p.GetNetname())
            p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            p.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(nm(1.82), nm(1.82)))
            done.append(at)
assert len(done) == 4, done
pcbnew.SaveBoard(path, b)
b = pcbnew.LoadBoard(path)      # fill on a board loaded afresh, so the zones see the changed pads
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
for f in b.GetFootprints():
    for p in f.Pads():
        at = (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
        if any(abs(at[0] - x) < 0.002 and abs(at[1] - y) < 0.002 for x, y in HOLES):
            print("hole (%.3f, %.3f): %s, pad %.2f mm, drill %.2f mm" % (at[0], at[1], "NPTH" if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else "plated",
                                                                    p.GetSizeX() / 1e6, p.GetDrillSizeX() / 1e6))

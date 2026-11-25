"""Scratch: courtyard and pad offsets of parts in every side/rotation, from KiCad itself. usage: <KiCad python> shapes.py BOARD out.json REF..."""
import json, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
out = {}
for ref in sys.argv[3:]:
    f = b.FindFootprintByReference(ref)
    pos0, rot0, flip0 = f.GetPosition(), f.GetOrientationDegrees(), f.IsFlipped()
    cfg = []
    for side in ("F", "B"):
        if (side == "B") != f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        for deg in (0, 90, 180, 270):
            f.SetOrientationDegrees(deg)
            f.BuildCourtyardCaches()
            p = f.GetPosition()
            cy = f.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd)
            polys = []
            for i in range(cy.OutlineCount()):
                o = cy.Outline(i)
                polys.append([[(o.CPoint(k).x - p.x) / 1e6, (o.CPoint(k).y - p.y) / 1e6] for k in range(o.PointCount())])
            if not polys:                  # no courtyard (a net tie): its box, as the planners count it
                bb = f.GetBoundingBox(False)
                l, t, r, btm = (bb.GetLeft() - p.x) / 1e6, (bb.GetTop() - p.y) / 1e6, (bb.GetRight() - p.x) / 1e6, (bb.GetBottom() - p.y) / 1e6
                polys = [[[l, t], [r, t], [r, btm], [l, btm]]]
            pads = {q.GetNumber(): [(q.GetPosition().x - p.x) / 1e6, (q.GetPosition().y - p.y) / 1e6] for q in f.Pads()}
            cfg.append({"side": side, "rot": deg, "court": polys, "pads": pads})
    out[ref] = cfg
json.dump(out, open(sys.argv[2], "w"))
print("shapes for", list(out))

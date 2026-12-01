"""Place footprints so named pads land on target centres: usage place.py BOARD PLACE.json
PLACE.json: {"REF": {"side": "B"|"F", "pads": {"1": [x, y], ...}}}. Tries the four quarter turns, keeps the best,
fails if any pad is more than 0.002 mm off. The reference text goes to the fab layer of that side (no room on silk)."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); spec = json.load(open(sys.argv[2]))
MM = pcbnew.FromMM; mm = lambda v: v / 1e6
for ref, s in spec.items():
    fp = b.FindFootprintByReference(ref)
    want_b = s["side"] == "B"
    if fp.IsFlipped() != want_b:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    best = None
    for ang in (0, 90, 180, 270):
        fp.SetOrientationDegrees(ang); fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        pads = {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in fp.Pads()}
        tg = s["pads"]
        cx = sum(tg[k][0] - pads[k][0] for k in tg) / len(tg); cy = sum(tg[k][1] - pads[k][1] for k in tg) / len(tg)
        err = max(abs(pads[k][0] + cx - tg[k][0]) + abs(pads[k][1] + cy - tg[k][1]) for k in tg)
        if best is None or err < best[0]:
            best = (err, ang, cx, cy)
    err, ang, cx, cy = best
    fp.SetOrientationDegrees(ang); fp.SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cy)))
    assert err < 0.002, (ref, err)
    fab = pcbnew.B_Fab if want_b else pcbnew.F_Fab
    fp.Reference().SetLayer(fab); fp.Reference().SetPosition(fp.GetPosition())
    print(f"{ref}: side {s['side']} rot {ang} at ({cx:.4f},{cy:.4f})",
          {p.GetNumber(): (round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)) for p in fp.Pads()})
pcbnew.SaveBoard(sys.argv[1], b)

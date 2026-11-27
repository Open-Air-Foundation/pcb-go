"""Track pieces that leave a pad off the 45-degree grid: the end inside the pad moves, still inside the pad, onto the grid
direction nearest the piece's own; the other end stays. Pieces whose new geometry DRC flags are put back.
usage: KPY pad_exits.py BOARD [--dry]      (writes BOARD; project files beside it)"""
import sys, math, json, subprocess, collections
import pcbnew
path = sys.argv[1]; DRY = "--dry" in sys.argv
K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
TOL = 0.5                                   # degrees off the grid that count
def off_grid(a, c):
    ang = math.degrees(math.atan2(c.y - a.y, c.x - a.x)) % 45
    return min(ang, 45 - ang)
def plan(b):
    pads = [p for p in b.GetPads()]
    out = []
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetLength() < 20000: continue
        a, c = t.GetStart(), t.GetEnd()
        if off_grid(a, c) < TOL: continue
        n, L = t.GetNetname(), t.GetLayer()
        for P, E, which in ((a, c, "start"), (c, a, "end")):
            pad = next((p for p in pads if p.GetNetname() == n and p.IsOnLayer(L) and p.HitTest(P)), None)
            if pad is None: continue
            poly = pcbnew.SHAPE_POLY_SET(); pad.TransformShapeToPolygon(poly, L, -30000, 2000, pcbnew.ERROR_INSIDE)   # 0.03 mm inside the edge
            if poly.OutlineCount() == 0: continue
            ex, ey = E.x, E.y; px, py = P.x, P.y; cx, cy = pad.GetPosition().x, pad.GetPosition().y
            a0 = math.atan2(py - ey, px - ex)
            best = None
            for k in range(8):
                th = k * math.pi / 4; ux, uy = math.cos(th), math.sin(th)
                dth = abs((th - a0 + math.pi) % (2 * math.pi) - math.pi)
                if dth > math.radians(46): continue
                tproj = (cx - ex) * ux + (cy - ey) * uy           # closest point to the pad centre on the ray
                cands = [tproj] + [tproj + s * d for d in (20000, 50000, 100000, 200000, 400000) for s in (1, -1)]
                for tt in cands:
                    if tt <= 20000: continue
                    S = pcbnew.VECTOR2I(int(round(ex + tt * ux)), int(round(ey + tt * uy)))
                    if poly.Contains(S):
                        score = dth * 10 + math.hypot(S.x - cx, S.y - cy) / 1e6
                        if best is None or score < best[0]: best = (score, S)
                        break
            if best:
                out.append((t, which, P, best[1], "%s.%s" % (pad.GetParentFootprint().GetReference(), pad.GetNumber())))
            break
    return out
b = pcbnew.LoadBoard(path)
todo = plan(b)
print("off-grid pieces at a pad with a fix: %d" % len(todo))
if DRY:
    for t, w, P, S, tag in todo[:20]: print("  ", tag, t.GetNetname(), round(t.GetLength() / 1e6, 2))
    sys.exit()
orig = {}
for t, which, P, S, tag in todo:
    u = t.m_Uuid.AsString(); orig[u] = (t.GetStart(), t.GetEnd(), tag)
    (t.SetStart if which == "start" else t.SetEnd)(S)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
BAD = {"shorting_items", "tracks_crossing", "clearance", "hole_clearance", "copper_edge_clearance", "items_not_allowed", "track_dangling", "solder_mask_bridge"}
reverted = []
for rnd in range(5):
    subprocess.run([K, "pcb", "drc", "--format", "json", "--severity-all", "-o", path + ".drc.json", path], capture_output=True)
    d = json.load(open(path + ".drc.json"))
    hit = set(i["uuid"] for v in d["violations"] if v["type"] in BAD for i in v["items"] if i["uuid"] in orig)
    if not hit: break
    b = pcbnew.LoadBoard(path)
    for t in b.GetTracks():
        u = t.m_Uuid.AsString()
        if u in hit:
            s, e, tag = orig.pop(u); t.SetStart(s); t.SetEnd(e); reverted.append(tag + " " + t.GetNetname())
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
print("fixed %d, put back %d: %s" % (len(orig), len(reverted), "; ".join(reverted)))

"""Router path -> hand.py plan. usage: path2plan.py path.json NET W start(x,y) end(x,y,approach: 'diag') out.json"""
import sys, json
pts = json.load(open(sys.argv[1]))["pts"]; net = sys.argv[2]; w = float(sys.argv[3])
sx, sy = map(float, sys.argv[4].split(',')); ex, ey = map(float, sys.argv[5].split(','))
pts[0] = [sx, sy, pts[0][2]]
# end: last point is grid-snapped; rebuild the final diagonal into the exact pad centre
(px, py, pl), (qx, qy, ql) = pts[-2], pts[-1]
dx, dy = qx - px, qy - py
if abs(abs(dx) - abs(dy)) < 1e-6 and dx != 0:      # last piece diagonal: keep its direction, end exactly at (ex, ey)
    sxn, syn = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    # previous piece is vertical or horizontal: slide the diagonal's start along it
    ax, ay, al = pts[-3]
    if abs(ax - px) < 1e-6:      # vertical before
        pts[-2] = [px, ey - syn * abs(ex - px), pl]
    else:                         # horizontal before
        pts[-2] = [ex - sxn * abs(ey - py), py, pl]
    pts[-1] = [ex, ey, ql]
tracks, vias, cur = [], [], [pts[0]]
for a, b in zip(pts, pts[1:]):
    if a[2] != b[2]:
        if len(cur) > 1: tracks.append({"net": net, "layer": {"B": "B.Cu", "F": "F.Cu", "3": "In3.Cu"}[cur[0][2]], "w": w, "pts": [p[:2] for p in cur]})
        vias.append({"net": net, "at": [b[0], b[1]], "d": 0.3, "drill": 0.15}); cur = [b]
    else:
        cur.append(b)
if len(cur) > 1: tracks.append({"net": net, "layer": {"B": "B.Cu", "F": "F.Cu", "3": "In3.Cu"}[cur[0][2]], "w": w, "pts": [p[:2] for p in cur]})
json.dump({"remove": [], "tracks": tracks, "vias": vias}, open(sys.argv[6], "w"), indent=1)
for t in tracks: print(t["layer"], t["pts"])
print("vias", [v["at"] for v in vias])

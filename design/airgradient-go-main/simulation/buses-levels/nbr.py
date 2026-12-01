"""Routed neighbours of a net (2026-12-01): for each segment of the victim, every other-net track on the same layer within
10 degrees and 1.0 mm centre to centre, with the parallel run. The pairs feed xtalk_fd.py (its PAIRS list).

usage: python3 nbr.py BOARD_JSON NET [NET ...]     (board.json from dump.py)
"""
import json, math, sys
from collections import defaultdict
d = json.load(open(sys.argv[1]))
VICT = sys.argv[2:] or ['/S12_EN']
def seglen(t): return math.hypot(t['b'][0]-t['a'][0], t['b'][1]-t['a'][1])
def par_overlap(v, a):
    # returns (overlap length, centre distance) when a and v are within 10 deg; else None
    vx, vy = v['b'][0]-v['a'][0], v['b'][1]-v['a'][1]; Lv = math.hypot(vx, vy)
    ax, ay = a['b'][0]-a['a'][0], a['b'][1]-a['a'][1]; La = math.hypot(ax, ay)
    if Lv < 1e-6 or La < 1e-6: return None
    ux, uy = vx/Lv, vy/Lv
    if abs(ux*ay/La - uy*ax/La) > math.sin(math.radians(10)): return None
    # project a's ends on v's axis
    def proj(p): return ((p[0]-v['a'][0])*ux + (p[1]-v['a'][1])*uy, -(p[0]-v['a'][0])*uy + (p[1]-v['a'][1])*ux)
    s1, d1 = proj(a['a']); s2, d2 = proj(a['b'])
    lo, hi = max(0, min(s1, s2)), min(Lv, max(s1, s2))
    if hi - lo <= 0.05: return None
    return hi - lo, abs((d1 + d2) / 2)
for vic in VICT:
    vt = [t for t in d['tracks'] if t['net'] == vic]
    print("== %s: %d segments, %.1f mm" % (vic, len(vt), sum(map(seglen, vt))))
    per = defaultdict(lambda: [0.0, 9.9])
    for t in vt:
        print("  %s w %.3f %s -> %s  %.2f mm" % (t['layer'], t['w'], t['a'], t['b'], seglen(t)))
    for t in vt:
        for a in d['tracks']:
            if a['net'] == vic or a['layer'] != t['layer']: continue
            r = par_overlap(t, a)
            if r and r[1] < 1.0:
                k = (a['net'], t['layer'], round(r[1], 3), a['w'])
                per[k][0] += r[0]
    for (net, lay, dist, w), (L, _) in sorted(per.items(), key=lambda x: x[0][2]):
        print("    nbr %-28s %s c-c %.3f mm (aggr w %.3f) parallel %.2f mm" % (net, lay, dist, w, L))
    vv = [v for v in d['vias'] if v['net'] == vic]
    print("  vias:", [(v['at'], v['size'], v['drill']) for v in vv])

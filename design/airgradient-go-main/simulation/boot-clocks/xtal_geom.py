"""Collect the copper near Y1 from a board.json dump (dump.py format), per layer and net, and write it as polygons.

Run with KiCad's Python (it has shapely). usage: KPY xtal_geom.py board.json x0,y0,x1,y1 out.json
"""
import json, sys
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
board = json.load(open(sys.argv[1]))
WIN = box(*[float(x) for x in sys.argv[2].split(',')]) if len(sys.argv) > 2 else box(119.5, 116.5, 128.0, 126.5)
def poly(o, holes=()):
    try:
        return Polygon(o, holes).buffer(0)
    except Exception:
        return Polygon()
cu = {}  # (layer, net) -> list of geoms
def add(l, n, g):
    if g.is_empty or not g.intersects(WIN): return
    cu.setdefault((l, n), []).append(g.intersection(WIN))
for f in board['fps']:
    for p in f['pads']:
        g = poly(p['poly']) if p['poly'] else box(*p['box'])
        for l in p['layers']:
            add(l, p['net'], g)
for t in board['tracks']:
    g = LineString([t['a'], t['b']]).buffer(t['w'] / 2) if t['a'] != t['b'] else Point(t['a']).buffer(t['w'] / 2)
    add(t['layer'], t['net'], g)
for v in board['vias']:
    for l in 'F1234B':
        add(l, v['net'], Point(v['at']).buffer(v['size'] / 2))
for z in board['zones']:
    if z['rule']: continue
    for l, polys in z.get('fill', {}).items():
        for pp in polys:
            add(l, z['net'], poly(pp['o'], pp['h']))
out = {}
for (l, n), gs in sorted(cu.items()):
    u = unary_union(gs)
    out.setdefault(l, {})[n] = u
if __name__ == '__main__':
    for l in out:
        for n, u in out[l].items():
            print(l, n, round(u.area, 3))

def to_json(u):
    gs = [u] if u.geom_type == 'Polygon' else list(getattr(u, 'geoms', []))
    res = []
    for g in gs:
        if g.geom_type != 'Polygon' or g.is_empty: continue
        res.append({'o': [list(c) for c in g.exterior.coords], 'h': [[list(c) for c in i.coords] for i in g.interiors]})
    return res
if len(sys.argv) > 3:
    json.dump({'window': list(WIN.bounds), 'layers': {l: {n: to_json(u) for n, u in d.items()} for l, d in out.items()}}, open(sys.argv[3], 'w'))

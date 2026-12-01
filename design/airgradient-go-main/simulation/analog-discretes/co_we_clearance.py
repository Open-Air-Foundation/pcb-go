"""Copper next to the CO sensor's working-electrode side (U22 WE, R69, U11 S) on the 3.1 board: nearest copper of
every other net, per layer. Surface leakage into WE reads as sensor current, so afe_sim.py turns these gaps into ppm.

usage: KiCad's python3 co_we_clearance.py IN/board.json co_we_clearance.json
(needs shapely, which KiCad's Python has; board.json from the dump script of the power-path check)
"""
import json
import sys

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

WE_NETS = ("Net-(U22-WE)", "/CO/CO_S")
OUTER = ("F", "B")


def shapes(board, layer):
    """(net, geometry) for every piece of copper on one layer."""
    out = []
    for t in board["tracks"]:
        if t["layer"] == layer:
            out.append((t["net"], LineString([t["a"], t["b"]]).buffer(t["w"] / 2)))
    for v in board["vias"]:
        out.append((v["net"], Point(v["at"]).buffer(v["size"] / 2)))
    for f in board["fps"]:
        for p in f["pads"]:
            if layer in p["layers"] or "*" in p["layers"]:
                poly = p.get("poly")
                if poly and len(poly) >= 3:
                    g = Polygon(poly)
                else:
                    x0, y0, x1, y1 = p["box"]
                    g = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
                out.append((p["net"], g.buffer(0)))
    for z in board["zones"]:
        if z.get("rule"):
            continue
        for piece in z.get("fill", {}).get(layer, []):
            g = Polygon(piece["o"], piece.get("h", []))
            out.append((z["net"], g.buffer(0)))
    return out


def main():
    board = json.load(open(sys.argv[1]))
    res = {}
    for layer in ("F", "1", "2", "3", "4", "B"):   # board.json names the inner layers 1 to 4
        sh = shapes(board, layer)
        we = [g for n, g in sh if n in WE_NETS]
        if not we:
            continue
        weu = unary_union(we)
        near = {}
        for n, g in sh:
            if n in WE_NETS or not n:
                continue
            d = weu.distance(g)
            if d < 1.0 and (n not in near or d < near[n]):
                near[n] = round(d, 3)
        res[layer] = dict(sorted(near.items(), key=lambda kv: kv[1]))
    json.dump({"we_nets": WE_NETS, "outer_layers": OUTER, "nearest_mm_within_1mm": res}, open(sys.argv[2], "w"), indent=1)
    for layer, near in res.items():
        print(layer, near)


if __name__ == "__main__":
    main()

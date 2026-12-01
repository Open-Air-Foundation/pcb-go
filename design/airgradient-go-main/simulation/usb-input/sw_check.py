"""The charger's switch node, U5 pin 16 to the coil L1: its copper against the charger's layout rules.

usage: python3 sw_check.py board.json RESULT.json > sw_node.txt     (board.json: a dump of dump.py beside this file)

Ported from the check of 2026-11-23 (board v3-reroute 3.0) to revision 3.1 (35a7ebf, board 8c3e6696). What changed
in the port: the solver pp_copper.py is a copy beside this file, and the load constants below are written out here
instead of being imported from the power-path run (same values, same sources). The RESULT.json keeps no current
density maps (they made it several MB); sw_node.txt has every number.

Limits, all from outside this layout:
  TI SLUSEG4C (BQ25628), section 11.1, page 76
    item 5  the coil's SW terminal "must be via'd down with multiple via's to a second internal layer with a wide
            trace that returns to the SW pin with multiple vias", so that the added resistance "is negligible
            compared to the inductor's dc resistance"
    item 8  "Ensure that the I2C SDA and SCL lines are routed away from the SW node." It gives no distance.
  pcb-layout-rules PWR-52  1 A a via, never fewer than two
  pcb-layout-rules PWR-20  SW copper no larger than the current needs
The coil is a Sumida 252012CDMCDDS-1R0MC: 35 mOhm typical, 42 mOhm at most (Sumida's table for the 252012CDMC
series; the part's datasheet is not in the project's documents folder).
The coil current is the one of the power-path check: 2 A of charge plus the system's share at SYS 3.6 V.
  I_CHG 2.0 A (R-V3-16, R-V3-50); V_33 3.31 V (R-V3-13); ETA 0.90 (round low figure of the power-path check);
  V_SYS_CHG 3.6 V (SYS while a low cell charges); I_33 0.811 A: the peak +3.3V loads of the power-path check
  (U4 5 GHz TX 0.426 A, module datasheet v1.4 Table 6-5; LEDs 4 x 22.1 mA, R-V3-23; buzzer 0.132 A; display,
  NAND, LED driver and small loads 0.183 A, assumed there; switched rail 0.050 A).
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pp_copper import NetCopper

I_CHG = 2.0
V_33 = 3.31
ETA = 0.90
V_SYS_CHG = 3.6
I_33 = 0.426 + 4 * 0.0221 + 0.010 + 0.132 + 2 * 0.015 + 0.030 + 0.040 + 4 * 0.001 + (0.0072 + 0.001 + 0.001 + 0.020 + 0.021)

SW = "/SW"
I2C = ("/SDA", "/SCL")
LINES = I2C + ("/CHG_INT",)
ISLAND_LAYER = "2"                      # the inner layer that carries SW from the chip to the coil
COIL_DCR = 0.035                        # ohm, typical
CELL = 0.05                             # mm, the solver's grid: the island's necks are 0.25 to 0.6 mm wide
STEP = 0.02                             # mm between the points a track is measured at
Point = tuple[float, float]


def inside(p: Point, poly: list) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def seg_dist(p: Point, a: Point, b: Point) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def poly_dist(p: Point, poly: list) -> float:
    if inside(p, poly):
        return 0.0
    return min(seg_dist(p, a, b) for a, b in zip(poly, poly[1:] + poly[:1]))


def along(a: Point, b: Point) -> list[Point]:
    n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / STEP))
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]


def area(poly: list) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]))) / 2


def outline(zone: dict) -> list:
    o = zone["outline"]
    return o[0] if isinstance(o[0][0], list) else o


def sw_copper(board: dict, layer: str) -> list:
    """SW copper of one layer as functions point -> distance to its edge."""
    shapes = []
    for z in board["zones"]:
        if z["net"] == SW and not z["rule"]:
            shapes += [lambda p, poly=part["o"]: poly_dist(p, poly) for part in z["fill"].get(layer, [])]
    for f in board["fps"]:
        shapes += [lambda p, poly=pad["poly"]: poly_dist(p, poly) for pad in f["pads"] if pad["net"] == SW and layer in pad["layers"]]
    shapes += [lambda p, t=t: max(0.0, seg_dist(p, t["a"], t["b"]) - t["w"] / 2)
               for t in board["tracks"] if t["net"] == SW and t["layer"] == layer]
    shapes += [lambda p, v=v: max(0.0, math.hypot(p[0] - v["at"][0], p[1] - v["at"][1]) - v["size"] / 2)
               for v in board["vias"] if v["net"] == SW]
    return shapes


def clearance(board: dict, net: str) -> tuple[float, str, Point]:
    """Smallest gap between the routed copper of a net (tracks and vias, not the chip's pads) and SW copper of the
    same layer; a via is copper on every layer."""
    best = (math.inf, "", (0.0, 0.0))
    for layer in ("F", "1", "2", "3", "4", "B"):
        shapes = sw_copper(board, layer)
        if not shapes:
            continue
        items = [(p, t["w"] / 2) for t in board["tracks"] if t["net"] == net and t["layer"] == layer for p in along(t["a"], t["b"])]
        items += [(tuple(v["at"]), v["size"] / 2) for v in board["vias"] if v["net"] == net]
        for p, half in items:
            gap = min(s(p) for s in shapes) - half
            if gap < best[0]:
                best = (gap, layer, p)
    return best


def over_island(board: dict, net: str, island: list) -> float:
    """Length of a net's tracks, on any layer, that lie over or under the island's outline."""
    total = 0.0
    for t in board["tracks"]:
        if t["net"] == net:
            pts = along(t["a"], t["b"])
            total += math.hypot(t["b"][0] - t["a"][0], t["b"][1] - t["a"][1]) * sum(inside(p, island) for p in pts) / len(pts)
    return total


def main() -> int:
    board = json.load(open(sys.argv[1]))
    fp = {f["ref"]: f for f in board["fps"]}
    island_zone = next(z for z in board["zones"] if z["net"] == SW and z["layers"] == [ISLAND_LAYER])
    island = outline(island_zone)
    i_coil = I_CHG + V_33 * I_33 / (ETA * V_SYS_CHG)

    res = NetCopper(board, SW, CELL).solve([("U5", [("U5", "16")], -i_coil), ("L1", [("L1", "1")], i_coil)])
    ohms = res["drop"]["L1"] / i_coil
    in_box = lambda v, ref: fp[ref]["box"][0] <= v["x"] <= fp[ref]["box"][2] and fp[ref]["box"][1] <= v["y"] <= fp[ref]["box"][3]
    ends = {ref: [v for v in res["vias"] if in_box(v, ref) and v["amps"] > 0.01] for ref in ("U5", "L1")}
    by_layer = {layer: float(m["heat"].sum()) for layer, m in res["maps"].items()}
    via_watts = sum(v["watts"] for v in res["vias"])

    strangers = [v for v in board["vias"] if v["net"] != SW and inside(tuple(v["at"]), island)]
    crossing = sorted({t["net"] for t in board["tracks"] if t["net"] != SW and t["layer"] == ISLAND_LAYER
                       and any(inside(p, island) for p in along(t["a"], t["b"]))})
    fill = sum(area(part["o"]) for part in island_zone["fill"].get(ISLAND_LAYER, []))
    gaps = {net: clearance(board, net) for net in LINES}
    over = {net: over_island(board, net, island) for net in LINES}

    print(f"SW node, U5 pin 16 to L1 pad 1, coil current {i_coil:.2f} A, copper at 20 C")
    print(f"  resistance {ohms * 1e3:.2f} mOhm = {ohms / COIL_DCR * 100:.0f} % of the coil's {COIL_DCR * 1e3:.0f} mOhm; "
          f"{res['drop']['L1'] * 1e3:.1f} mV, {res['watts'] * 1e3:.1f} mW")
    print("  loss by part: " + ", ".join(f"{'In' + k if k.isdigit() else k + '.Cu'} fill {w * 1e3:.1f} mW" for k, w in by_layer.items())
          + f", vias {via_watts * 1e3:.1f} mW, tracks {(res['watts'] - sum(by_layer.values()) - via_watts) * 1e3:.1f} mW")
    for ref, vias in ends.items():
        print(f"  vias at {ref}: {len(vias)}: " + ", ".join(f"({v['x']:.2f}, {v['y']:.2f}) drill {v['drill']} {v['amps']:.2f} A" for v in vias))
    print(f"  In{ISLAND_LAYER} island: outline {area(island):.1f} mm2, copper {fill:.1f} mm2 "
          f"({fill / area(island) * 100:.0f} % of the outline); vias of other nets inside the outline: "
          + (", ".join(f"{v['net']} ({v['at'][0]:.2f}, {v['at'][1]:.2f})" for v in strangers) or "none")
          + "; tracks of other nets across it on that layer: " + (", ".join(crossing) or "none"))
    for net in LINES:
        gap, layer, at = gaps[net]
        print(f"  {net[1:]:8s} routed copper to SW copper of its layer: {gap:.2f} mm at ({at[0]:.2f}, {at[1]:.2f}) on "
              f"{'In' + layer if layer.isdigit() else layer + '.Cu'}; over or under the island: {over[net]:.1f} mm of track")

    worst_via = {ref: max((v["amps"] for v in vias), default=0.0) for ref, vias in ends.items()}
    rows = [
        ("SW-01", "resistance against the coil's (item 5: negligible)", f"{ohms / COIL_DCR * 100:.0f} %", "report"),
        ("SW-02", "vias at the SW pin (item 5: multiple; PWR-52: 1 A a via)",
         f"{len(ends['U5'])} vias, {worst_via['U5']:.2f} A in one", "PASS" if len(ends["U5"]) >= 2 and worst_via["U5"] <= 1.0 else "FAIL"),
        ("SW-03", "vias at the coil (item 5: multiple; PWR-52: 1 A a via)",
         f"{len(ends['L1'])} vias, {worst_via['L1']:.2f} A in one", "PASS" if len(ends["L1"]) >= 2 and worst_via["L1"] <= 1.0 else "FAIL"),
        ("SW-04", "vias and tracks of other signals in the island (item 5: a wide trace)",
         f"{sum(v['net'] != 'GND' for v in strangers)} vias, {len(crossing)} tracks", "PASS" if not crossing and all(v["net"] == "GND" for v in strangers) else "FAIL"),
        ("SW-05", "SDA and SCL away from the SW node (item 8)",
         ", ".join(f"{net[1:]} {gaps[net][0]:.2f} mm, {over[net]:.1f} mm over or under" for net in I2C), "report"),
    ]
    print()
    for row in rows:
        print("  {:6s} {:68s} {:42s} {}".format(*row))
    json.dump(dict(amps=i_coil, ohms=ohms, watts=res["watts"], by_layer=by_layer, via_watts=via_watts,
                   vias=[dict(x=v["x"], y=v["y"], drill=v["drill"], amps=v["amps"]) for v in res["vias"]],
                   island=island, strangers=[[v["net"], *v["at"]] for v in strangers], crossing=crossing,
                   gaps={net: [gaps[net][0], gaps[net][1], *gaps[net][2]] for net in LINES}, over=over),
              open(sys.argv[2], "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

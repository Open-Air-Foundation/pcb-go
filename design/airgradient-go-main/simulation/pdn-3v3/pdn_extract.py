"""Copper of the +3.3V distribution between U8 and its loads, for the transient and impedance benches.

usage: python3 pdn_extract.py board.json pdn_extract.json [out.json]

Each figure is a two-terminal DC resistance solved on the routed copper by pp_copper.NetCopper (fills, tracks and via
barrels of the six layers of JLC06081H-2116). out.json (pp_run.py) gives the battery-side nets already solved there.
Inductance of a plane run is estimated, not solved: the plane-pair formula L = mu0 h / pi * ln(d / r) for two ports of
radius r a distance d apart on +3.3V (In2) over GND (In1), h the dielectric between them (0.130 mm in pp_copper.DEPTH).
Each figure says which terminals it joins.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from pp_copper import DEPTH, THICK, NetCopper

MU0 = 4e-7 * math.pi
H_IN1_IN2 = (DEPTH["2"] - DEPTH["1"] - THICK["1"]) * 1e-3      # m, In1 (GND) to In2 (+3.3V)


def two(board: dict, net: str, a: list[tuple[str, str]], b: list[tuple[str, str]], cell: float = 0.05) -> float:
    """Resistance between terminal a (all its pads one node) and terminal b, ohms."""
    r = NetCopper(board, net, cell).solve([("a", a, -1.0), ("b", b, 1.0)])
    return r["drop"]["b"]


def pads(board: dict, ref: str, net: str) -> list[tuple[str, str]]:
    return [(ref, p["n"]) for f in board["fps"] if f["ref"] == ref for p in f["pads"] if p["net"] == net and p["layers"]]


def where(board: dict, ref: str, n: str) -> tuple[float, float]:
    for f in board["fps"]:
        if f["ref"] == ref:
            for p in f["pads"]:
                if p["n"] == n:
                    return tuple(p["at"])
    raise KeyError((ref, n))


def plane_l(d_mm: float, r_mm: float = 0.15, n_a: int = 1, n_b: int = 1) -> float:
    """Loop inductance of a plane pair between two ports d apart, each n vias of radius r in parallel, henry."""
    r_eff_a = r_mm * n_a ** 0.5
    r_eff_b = r_mm * n_b ** 0.5
    return MU0 * H_IN1_IN2 / (2 * math.pi) * math.log(d_mm ** 2 / (r_eff_a * r_eff_b))


def main() -> int:
    board = json.loads(Path(sys.argv[1]).read_text())
    res: dict[str, dict] = {}

    def put(key: str, value: float, what: str, unit: str = "ohm") -> None:
        res[key] = dict(value=value, unit=unit, what=what)
        print(f"{key:24s} {value * (1e3 if unit == 'ohm' else 1e9):8.2f} {'mOhm' if unit == 'ohm' else 'nH'}  {what}")

    u8o = [("U8", "6")]
    put("R_33_u8_u4", two(board, "+3.3V", u8o, [("U4", "3")]), "+3.3V U8.6 to U4.3")
    put("R_33_u8_c36", two(board, "+3.3V", u8o, [("C36", "2")]), "+3.3V U8.6 to C36.2")
    put("R_33_u8_c37", two(board, "+3.3V", u8o, [("C37", "2")]), "+3.3V U8.6 to C37.2")
    put("R_33_u8_c59", two(board, "+3.3V", u8o, [("C59", "2")]), "+3.3V U8.6 to C59.2")
    put("R_33_u4_c21", two(board, "+3.3V", [("U4", "3")], [("C21", "2")]), "+3.3V U4.3 to C21.2")
    put("R_33_u4_c17", two(board, "+3.3V", [("U4", "3")], [("C17", "2")]), "+3.3V U4.3 to C17.2")
    put("R_33_u8_u25", two(board, "+3.3V", u8o, [("U25", "4")]), "+3.3V U8.6 to U25.4 (load switch input)")
    put("R_33_u8_u6", two(board, "+3.3V", u8o, [("U6", "1")]), "+3.3V U8.6 to U6.1 (buzzer)")
    put("R_sw_u25_jp4", two(board, "VDD_SW", [("U25", "2"), ("U25", "3")], [("JP4", "1")]), "VDD_SW U25.2+3 to JP4.1")
    put("R_s12_jp4_u16", two(board, "VDD_S12", [("JP4", "2")], [("U16", "2")]), "VDD_S12 JP4.2 to U16.2")
    put("R_s12_u16_c50", two(board, "VDD_S12", [("U16", "2")], [("C50", "2")]), "VDD_S12 U16.2 to C50.2")
    u8g = pads(board, "U8", "GND")
    put("R_gnd_u4_u8", two(board, "GND", pads(board, "U4", "GND"), u8g, 0.1), "GND U4 ground pads to U8 ground pins")
    put("R_gnd_u16_u8", two(board, "GND", pads(board, "U16", "GND"), u8g, 0.1), "GND U16 ground pads to U8 ground pins")
    put("R_gnd_c36_u8", two(board, "GND", [("C36", "1")], u8g, 0.1), "GND C36.1 to U8 ground pins")
    put("R_gnd_c38_u8", two(board, "GND", [("C38", "1")], u8g, 0.1), "GND C38.1 to U8 ground pins")
    put("R_gnd_u8_nt1", two(board, "GND", u8g, [("NT1", "2")] if ("NT1", "2") in pads(board, "NT1", "GND") else pads(board, "NT1", "GND"), 0.1),
        "GND U8 ground pins to NT1 (the net tie to the cell's BAT-)")
    put("R_in_r32_u8", two(board, "Net-(U8-EN)", [("R32", "2")], [("U8", "10")]), "U8 VIN: R32.2 to U8.10")
    put("R_in_u8_c38", two(board, "Net-(U8-EN)", [("U8", "10")], [("C38", "2")]), "U8 VIN: U8.10 to C38.2")
    put("R_or_u19_r32", two(board, "Net-(C28-Pad2)", [("U19", "2"), ("U19", "7")], [("R32", "1")]), "U19 VOUT to R32.1")
    put("R_sys_u5_u19", two(board, "SYS", [("U5", "9")], [("U19", "6")]), "SYS U5.9 to U19.6 (battery mode path)")

    # plane inductance between U8 and U4 on In2/In1: +3.3V vias within 1.5 mm of each end count as that end's port
    vias = [v for v in board["vias"] if v["net"] == "+3.3V"]
    u8, u4 = where(board, "U8", "6"), where(board, "U4", "3")
    n8 = sum(math.dist(v["at"], u8) < 4.0 for v in vias)
    n4 = sum(math.dist(v["at"], u4) < 4.0 for v in vias)
    put("L_plane_u8_u4", plane_l(math.dist(u8, u4), 0.15, max(n8, 1), max(n4, 1)),
        f"+3.3V In2 over GND In1, U8 to U4, {math.dist(u8, u4):.1f} mm, {n8} / {n4} vias within 4 mm", unit="H")
    u25 = where(board, "U25", "4")
    n25 = sum(math.dist(v["at"], u25) < 4.0 for v in vias)
    put("L_plane_u8_u25", plane_l(math.dist(u8, u25), 0.15, max(n8, 1), max(n25, 1)),
        f"+3.3V In2 over GND In1, U8 to U25, {math.dist(u8, u25):.1f} mm, {n8} / {n25} vias within 4 mm", unit="H")

    if len(sys.argv) > 3:      # battery-side nets as pp_run.py solved them (largest drop / current entering)
        out = json.loads(Path(sys.argv[3]).read_text())
        for r in out["results"]:
            if r["case"] == "CHARGE" and r["net"] in ("Pack+", "/BAT+_RS", "/BAT+", "/BT1-", "/CELL-", "/BAT-"):
                put("R_" + r["net"].strip("/").replace("+", "p").replace("-", "m"), r["ohms"], f"pp_run.py: {r['label']}")
    Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

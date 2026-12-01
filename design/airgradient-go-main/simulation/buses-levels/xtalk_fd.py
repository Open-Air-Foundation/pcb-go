"""Mutual capacitance between a high-impedance victim and its routed neighbours, GO main 3.1 board 842d8600 (2026-12-01).

Victims: /S12_EN (held only by R44 100K while U17 P7 is an input, the state after any reset), Net-(D9-A) (the GNSS
RXD1 node, held only by R79 51K while U0TXD is high) and /MCU_TX (held by R74 + the ESP32 driver).
Aggressors and the parallel run of each pair come from the board (nbr.py output of 2026-12-01, listed in PAIRS below):
for each victim segment, every other-net track on the same layer within 10 degrees and 1.0 mm centre to centre.

Method: 2-D finite-difference Laplace solve of the cross-section with both conductors (xsec_fd.py's stack-up, grid and
energy method), at er 4.6 (the high end; the coupled fraction barely moves with er). Maxwell energies with the aggressor
at 1 V and the victim at 0 V (W10), the reverse (W01) and both at 1 V (W11) give
    Cm = (W10 + W01 - W11) / 2,   C_victim_to_ground = W01 - Cm.
The coupled capacitance of a pair is Cm per mm times the parallel length on the board. Where the closest approach is a
via pad or a pad (Net-(Q5-D) next to Net-(D9-A)), the run is an envelope: 3 mm at the closest centre distance, times 2
for 3-D fringing at pads and vias (assumed), which over-states the real sub-millimetre overlap.

Writes Cm_* (F) into the 'values' of buses-levels.json and prints a report.  usage: python3 xtalk_fd.py > xtalk_fd.txt
"""
import json
from pathlib import Path

import numpy as np

import xsec_fd as X

HERE = Path(__file__).resolve().parent
ER = 4.6

# (victim, aggressor, layer case, victim w, aggressor w, centre distance mm, parallel length mm)
PAIRS = [
    ("S12_EN", "U0TXD", "outer", 0.15, 0.20, 0.46, 8.36),
    ("S12_EN", "MOSI", "outer", 0.15, 0.20, 0.49, 2.65),
    ("S12_EN", "MOSI", "outer", 0.15, 0.20, 0.84, 7.20),
    ("S12_EN", "EXP_INT", "outer", 0.15, 0.20, 0.50, 0.40),
    ("S12_EN", "EXP_INT", "outer", 0.15, 0.20, 0.51, 0.88),
    ("S12_EN", "EXP_INT", "outer", 0.15, 0.20, 0.61, 0.34),
    ("S12_EN", "EXP_INT", "outer", 0.15, 0.20, 0.67, 0.28),
    # envelope for the ePaper boost switch node next to the RXD1 node (see the docstring): 3 mm x 2
    ("D9A", "BOOST", "outer", 0.15, 0.25, 0.72, 6.0),
    # /MCU_RX (now driven by U27) beside /MCU_TX, every pair nbr.py lists
    ("MCU_TX", "MCU_RX", "outer", 0.15, 0.15, 0.25, 8.26),
    ("MCU_TX", "MCU_RX", "outer", 0.15, 0.15, 0.283, 2.62),
    ("MCU_TX", "MCU_RX", "outer", 0.15, 0.15, 0.35, 0.71),
    ("MCU_TX", "MCU_RX", "outer", 0.20, 0.20, 0.354, 0.62),
    ("MCU_TX", "MCU_RX", "outer", 0.15, 0.15, 0.55, 1.40),
    ("MCU_TX", "MCU_RX", "outer", 0.20, 0.20, 0.707, 0.28),
    ("MCU_TX", "MCU_RX", "outer", 0.20, 0.20, 0.75, 8.90),
    ("MCU_TX", "MCU_RX", "outer", 0.12, 0.12, 0.23, 3.72),
    ("MCU_TX", "MCU_RX", "outer", 0.12, 0.12, 0.25, 5.82),
    ("MCU_TX", "MCU_RX", "outer", 0.12, 0.12, 0.35, 4.86),
    ("MCU_TX", "MCU_RX", "outer", 0.12, 0.12, 0.354, 0.35),
    ("MCU_TX", "MCU_RX", "outer", 0.12, 0.12, 0.41, 0.27),
    ("MCU_TX", "MCU_RX", "outer", 0.20, 0.20, 0.636, 3.46),
    ("MCU_TX", "MCU_RX", "In2", 0.20, 0.20, 0.566, 1.20),
]


def solve(case, wv, wa, cc):
    stack, ty, t = X.case(case, ER)
    stack = dict(stack, dx=0.005, width=max(3.0, cc + 2.4))
    xs, ys, er, fixed = X.build(stack, ty, t, 0.0001, None, 1.0)      # stack only: the zero-width trace is removed below
    trow = (ys >= ty - 1e-9) & (ys <= ty + t + 1e-9)
    fixed[np.ix_(trow, np.ones(len(xs), bool))] = np.nan
    # inner layer (In2): no coplanar pour, which can only over-state the coupling
    cv = np.abs(xs + cc / 2) <= wv / 2 + 1e-9
    ca = np.abs(xs - cc / 2) <= wa / 2 + 1e-9

    def energy(vv, va):
        f = fixed.copy()
        f[np.ix_(trow, cv)] = vv
        f[np.ix_(trow, ca)] = va
        return X.laplace(er, f)

    w10, w01, w11 = energy(0.0, 1.0), energy(1.0, 0.0), energy(1.0, 1.0)
    cm = (w10 + w01 - w11) / 2
    return cm, w01 - cm                                              # F/m


def main():
    aj = HERE / "buses-levels.json"
    doc = json.load(open(aj))
    tot = {}
    cache = {}
    print("GO main 3.1 board 842d8600: coupled capacitance to high-impedance victims (2-D FD solve, er %.1f)" % ER)
    print("%-7s %-8s %-5s %5s %5s %6s %6s  %8s %8s  %8s" % ("victim", "aggr", "layer", "wv", "wa", "c-c", "L mm",
                                                         "Cm pF/mm", "Cg pF/mm", "Cm pF"))
    for v, a, lay, wv, wa, cc, L in PAIRS:
        k = (lay, wv, wa, cc)
        if k not in cache:
            cache[k] = solve(lay, wv, wa, cc)
        cm, cg = cache[k]
        c = cm * 1e-3 * L
        tot[(v, a)] = tot.get((v, a), 0.0) + c
        print("%-7s %-8s %-5s %5.3f %5.3f %6.3f %6.2f  %8.4f %8.4f  %8.4f" % (v, a, lay, wv, wa, cc, L, cm * 1e9, cg * 1e9, c * 1e12))
    print()
    for (v, a), c in sorted(tot.items()):
        name = "Cm_%s_%s" % (v, a)
        doc["values"][name] = "%.4gp" % (c * 1e12)
        print("%-22s %.4g pF" % (name, c * 1e12))
    json.dump(doc, open(aj, "w"), indent=1, ensure_ascii=False)
    print("written into buses-levels.json values:", ", ".join("Cm_%s_%s" % k for k in sorted(tot)))


if __name__ == "__main__":
    main()

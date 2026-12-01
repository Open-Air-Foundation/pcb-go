"""Fit U8's output to TPS63802 SLVSEU9D Figure 10-21 (p25) and check the Lr, Rd that pdn-3v3.json carries.

usage: python3 pdn_fit.py            (writes pdn_fit.txt)

The figure: VI 2.5 V, VO 3.3 V, MODE low (U8's MODE pin is on GND), 100 mA to 1 A in 1 us, one 22 uF 0603 6.3 V
(GRM188R60J226MEA0, ESR 10 mOhm by Table 10-3 p19) at the output; cursors 3.31413 V and 3.17472 V: a 139.41 mV dip.
Two shapes of output impedance are fitted, each to the dip only:
  A  Rr + Lr in series (the 2026-11-06 fit of droop_3v3.py): rings, as the scope trace does not;
  B  Rr + (Lr || Rd), Rd = sqrt(Lr / C) / (2 x 0.7): damped to 0.7 on the figure's capacitor, as the trace looks.
Each is fitted twice: to the figure's 139.41 mV, and to 139.41 mV x k_vin, the dip expected at U8's input on this board
(about 1.9 V during a burst at the cut-off, pdn_tx.cir): Figure 10-22 gives 106.35 mV at VI 3.3 V, so the dip grows
about 41 mV per volt as VI falls; the line through the two figures reaches x 1.18 at 1.9 V. That extrapolation is an
assumption (k_vin): the datasheet shows no load step below VI 2.5 V.
"""
from __future__ import annotations

import math
from pathlib import Path

import pdn_ng

DIP_FIG = 0.13941
ZETA = 0.7


def dip(lr: float, rd: float) -> float:
    return pdn_ng.run("pdn_fit.cir", edit={".param FIT_LR={Lr}": f".param FIT_LR={lr!r}", ".param FIT_RD={Rd}": f".param FIT_RD={rd!r}"})["dip_fit"]


def fit(target: float, damped: bool, c_eff: float) -> tuple[float, float]:
    lo, hi = 1e-9, 5e-6
    for _ in range(40):
        lr = math.sqrt(lo * hi)
        rd = math.sqrt(lr / c_eff) / (2 * ZETA) if damped else 1e6
        if dip(lr, rd) > target:
            hi = lr
        else:
            lo = lr
    return lr, rd


def main() -> int:
    v = pdn_ng.values()
    c_eff = v["C_fit"] * v["k_fit"]
    lines = [f"Figure 10-21 capacitor: {v['C_fit'] * 1e6:.0f} uF x k_fit {v['k_fit']} = {c_eff * 1e6:.1f} uF, ESR {v['ESR_fit'] * 1e3:.0f} mOhm; Rr {v['Rr'] * 1e3:.0f} mOhm"]
    best = {}
    for name, damped in (("A series Rr+Lr", False), ("B Rr+(Lr||Rd)", True)):
        for label, target in (("figure", DIP_FIG), ("x k_vin", DIP_FIG * v["k_vin"])):
            lr, rd = fit(target, damped, c_eff)
            best[(name[0], label)] = (lr, rd)
            lines.append(f"model {name:16s} {label:8s} dip {target * 1e3:6.1f} mV: Lr {lr * 1e9:7.1f} nH, Rd {rd:.4g} ohm"
                         f" (check: {dip(lr, rd) * 1e3:.1f} mV)")
    lr, rd = v["Lr"], v["Rd"]
    match = [k for k, (a, b) in best.items() if abs(a / lr - 1) < 0.01 and abs(b / rd - 1) < 0.01]
    lines.append(f"pdn-3v3.json carries Lr {lr * 1e9:.1f} nH, Rd {rd:.4g} ohm: " + (f"model {match[0][0]}, {match[0][1]}" if match else "MATCHES NO FIT"))
    text = "\n".join(lines)
    print(text)
    (Path(__file__).parent / "pdn_fit.txt").write_text(text + "\n")
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())

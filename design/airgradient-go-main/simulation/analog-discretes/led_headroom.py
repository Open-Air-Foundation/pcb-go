"""LED1-LED4 (TJ-S1608SW6TDSLCCYRGB-A5) on U20 (LP5036) outputs: actual LED current at each anode voltage.

Anodes on +3.3V (netlist: LEDn.1), cathodes on U20 OUT0-OUT8 and OUT15-OUT17. Full scale K_IREF x V_IREF / R49 =
105 x 0.7 V / 10K = 7.35 mA (LP5036 SLVSEH1B Eq. 1 p18; R-V3-23).
Models, each from a document page:
- LP5036 output: I = I_set x (1 - exp(-3 VOUT / VSAT)), so the current is 5 % down at VOUT = VSAT, as SLVSEH1B p8
  defines VSAT (typ 0.25 V, max 0.35 V, at 20 mA, Max_Current_Option 0). Fig 7 (p10, VCC 3.3 V) shows the 50 uA and
  100 uA IREF curves (5.25 and 10.5 mA) flat from about 0.25 V: the typical knee at 7.35 mA is no higher.
- LED forward voltage: the typical I-V curves of the Tongjia specification (red p4, green p5, blue p6), read off the
  figures (points below). Bins: the typical curve shifted so that Vf at 20 mA sits at the table's min or max (p3:
  R 1.8-2.4 V, G and B 2.8-3.4 V). The typical Vf at 20 mA read off the curves is 2.00 V (R) and 3.10 V (G, B).
- Anode: +3.3V at 3.21 / 3.308 / 3.41 V (R-V3-13: worst low, nominal, worst high), 3.16 V during a Wi-Fi TX burst
  (R-V3-13, at U4), minus 4.8 mV of copper (DC solver on IN/board.json, +3.3V U8 to every load at 0.81 A).
Not modelled: Vf's temperature coefficient (not in the specification); a line with +70 mV (cold, about -10 C at an
assumed -2 mV/K) shows its direction.
usage: python3 led_headroom.py   (writes led_headroom.txt and led_headroom.png)
"""
import math
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
I_SET = 105 * 0.7 / 10e3
CU = 0.0048
# typical I-V points read off the curves: (mA, V)
IV = {"R": [(1, 1.58), (2, 1.63), (5, 1.75), (7.35, 1.80), (10, 1.86), (20, 2.00), (30, 2.07), (40, 2.11)],
      "G": [(1, 2.90), (2, 2.93), (5, 3.00), (7.35, 3.015), (10, 3.035), (20, 3.10), (30, 3.12), (40, 3.14)]}
IV["B"] = IV["G"]                                   # p6 shows the same curve as p5
BIN = {"R": (1.8, 2.00, 2.4), "G": (2.8, 3.10, 3.4), "B": (2.8, 3.10, 3.4)}   # min / typical (curve) / max at 20 mA


def vf(col, i_ma, shift):
    pts = IV[col]
    x = np.log([p[0] for p in pts])
    y = [p[1] for p in pts]
    return float(np.interp(math.log(max(i_ma, 1e-3)), x, y, left=y[0] - 0.05 * (x[0] - math.log(max(i_ma, 1e-3))))) + shift


def current(col, v_anode, shift, vsat):
    lo, hi = 0.0, I_SET
    for _ in range(60):                             # bisection on I
        mid = (lo + hi) / 2
        vout = v_anode - vf(col, mid * 1e3, shift)
        i_drv = I_SET * (1 - math.exp(-3 * vout / vsat)) if vout > 0 else 0.0
        lo, hi = (mid, hi) if i_drv > mid else (lo, mid)
    return lo


def main():
    anodes = {"3.16 V (TX burst)": 3.16 - CU, "3.21 V (worst low)": 3.21 - CU, "3.308 V (nominal)": 3.308 - CU,
              "3.41 V (worst high)": 3.41 - CU}
    lines = [f"Full scale I_set = {I_SET * 1e3:.2f} mA. Current reached, % of I_set (VSAT typ 0.25 V / max 0.35 V):"]
    head = f"{'anode':22s}" + "".join(f"{c + ' ' + b:>16s}" for c in "RGB" for b in ("min", "typ", "max"))
    lines.append(head)
    res = {}
    for name, va in anodes.items():
        row = f"{name:22s}"
        for c in "RGB":
            for k, b in enumerate(("min", "typ", "max")):
                shift = BIN[c][k] - BIN[c][1]
                a = current(c, va, shift, 0.25) / I_SET * 100
                z = current(c, va, shift, 0.35) / I_SET * 100
                res[(name, c, b)] = (a, z)
                row += f"{a:8.0f} /{z:4.0f} %"
        lines.append(row)
    lines.append("Headroom VOUT = anode - Vf at 7.35 mA (typical curve shifted to the bin), against VSAT max 0.35 V (p8):")
    for name, va in anodes.items():
        parts = []
        for c in "RGB":
            for k, b in enumerate(("typ", "max")):
                shift = BIN[c][k + 1] - BIN[c][1]
                parts.append(f"{c} {b} {va - vf(c, I_SET * 1e3, shift):+.3f} V")
        lines.append(f"  {name:22s} " + ", ".join(parts))
    cold = 0.070
    lines.append("Cold (+70 mV on Vf, assumed): typical G/B at 3.21 V reaches "
                 f"{current('G', 3.21 - CU, cold, 0.25) / I_SET * 100:.0f} % (VSAT typ) / "
                 f"{current('G', 3.21 - CU, cold, 0.35) / I_SET * 100:.0f} % (VSAT max)")
    # what anode the max bin needs for 95 % of I_set with the worst driver
    for c in "GB":
        need = BIN[c][2] - BIN[c][1] + vf(c, I_SET * 1e3 * 0.95, 0) + 0.35
        lines.append(f"{c} max bin needs an anode of {need:.2f} V for 95 % of I_set with VSAT 0.35 V "
                     f"({BIN[c][2] - BIN[c][1] + vf(c, I_SET * 1e3 * 0.95, 0) + 0.25:.2f} V with 0.25 V)")
    (HERE / "led_headroom.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    va = np.linspace(2.9, 3.6, 141)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), dpi=110, constrained_layout=True)
    for c, col, a in (("G", "#2e8b57", ax[0]), ("R", "#c0392b", ax[1])):
        for k, b, ls in ((0, "min", ":"), (1, "typ", "-"), (2, "max", "--")):
            shift = BIN[c][k] - BIN[c][1]
            a.plot(va, [current(c, v, shift, 0.25) * 1e3 for v in va], ls, color=col, lw=1.4, label=f"{b} Vf bin, VSAT typ")
            a.plot(va, [current(c, v, shift, 0.35) * 1e3 for v in va], ls, color="#555", lw=0.9, label=f"{b} Vf bin, VSAT max")
        a.axvspan(3.21, 3.41, color="#1f6fb4", alpha=0.08, label="+3.3V 3.21-3.41 V (R-V3-13)")
        a.axvline(3.16, color="#e08e0b", lw=0.9, ls="-.", label="3.16 V, TX burst")
        a.set_xlabel("LED anode (+3.3V), V")
        a.set_ylabel("LED current, mA")
        a.set_ylim(0, 8)
        a.grid(alpha=0.3)
        a.legend(fontsize=7)
    ax[0].set_title("Green (blue is the same curve), full scale 7.35 mA", fontsize=9.5)
    ax[1].set_title("Red, full scale 7.35 mA", fontsize=9.5)
    fig.savefig(HERE / "led_headroom.png")


if __name__ == "__main__":
    main()

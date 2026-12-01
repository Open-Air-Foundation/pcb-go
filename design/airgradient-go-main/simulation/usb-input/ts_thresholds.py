"""Charger TS network: the cell temperature at each of the BQ25628's thermistor thresholds, with tolerances.

usage: python3 ts_thresholds.py > ts_thresholds.txt

Circuit (netlist of 35a7ebf): U5 TS_BIAS (pin 5) - R18 5.23k - TS (pin 6); TS - R19 30.1k - GND; TS - NTC1 - GND.
The ratio V(TS)/V(TS_BIAS) = (R19 || Rntc) / (R18 + R19 || Rntc). The charger compares that ratio with fixed
percentages of the TS bias reference, so REGN's value cancels.

Sources (all limits from outside the design):
  NTC1 NCP15XH103F03RC: R25 10 kOhm +-1 %, B25/50 3380 K +-1 % (Murata NCP catalogue, p10, table row
      NCP15XH103F03RC); R(T) centre values from the "NCPxxXH103" column of the R-T table (p17).
  BQ25628 SLUSEG4C, section 7.5, p11 to p13: comparator thresholds in % of the TS pin bias reference, min/typ/max.
      Defaults: TS_TH1_TH2_TH3 = 001b (TH1 0 C, TH2 10 C, TH3 15 C), TS_TH4_TH5_TH6 = 001b (TH4 35 C, TH5 45 C,
      TH6 60 C): REG0x1B, p54 to p55. Zone actions at reset: TS_ISET_COOL = 01b (20 %), TS_ISET_WARM = 11b
      (ICHG unchanged), TS_VSET_WARM = 01b (VREG - 200 mV): REG0x1A p54, REG0x1B p55; TS_ISET_PREWARM and
      TS_ISET_PRECOOL = 11b (unchanged): REG0x1C p55 to p56.
  Cell Cowon INR18490NP spec A0, p4 item 4.14: charging 0 to 45 C.
Resistors R18, R19: 1 % (their part numbers FOJAN FRC0402F5231TS and UNI-ROYAL 0402WGF3012TCE, R-V3-27).
"""
import itertools
import math

# Murata NCP catalogue p17, column NCPxxXH103 (10 kOhm, B 3380 K): temperature C -> kOhm
RT = {-40: 195.652, -35: 148.171, -30: 113.347, -25: 87.559, -20: 68.237, -15: 53.650, -10: 42.506, -5: 33.892,
      0: 27.219, 5: 22.021, 10: 17.926, 15: 14.674, 20: 12.081, 25: 10.000, 30: 8.315, 35: 6.948, 40: 5.834,
      45: 4.917, 50: 4.161, 55: 3.535, 60: 3.014, 65: 2.586, 70: 2.228, 75: 1.925, 80: 1.669}
B = 3380.0
TOL_R25, TOL_B = 0.01, 0.01          # catalogue p10
R18, R19, TOL_R = 5.23, 30.1, 0.01   # kOhm
# (name, edge, typ %, min %, max %, page, what the charger does past it)
THRESH = [
    ("TH1 COLD   0 C", "rising",  73.3, 72.8, 73.8, "p11", "charge suspended above this ratio (colder)"),
    ("TH1 COLDZ  2.5 C", "falling", 72.2, 71.7, 72.7, "p11", "TS_COOL settings resume below"),
    ("TH2 COOL  10 C", "rising",  68.4, 67.9, 68.9, "p12", "TS_COOL (ICHG 20 %) above"),
    ("TH3 PRECOOL 15 C", "rising", 65.5, 65.0, 66.0, "p12", "TS_PRECOOL (unchanged at reset) above"),
    ("TH4 PREWARM 35 C", "falling", 52.0, 51.5, 52.5, "p12", "TS_PREWARM (unchanged at reset) below"),
    ("TH5 WARM  45 C", "falling", 44.8, 44.3, 45.3, "p13", "TS_WARM below: VREG-200 mV, ICHG unchanged at reset"),
    ("TH5 WARM  40 C (setting 000b)", "falling", 48.4, 47.9, 48.9, "p13", "TS_WARM below, if TS_TH4_TH5_TH6 = 000b"),
    ("TH6 HOT   60 C", "falling", 34.4, 33.9, 34.9, "p13", "charge suspended below this ratio (hotter)"),
]


def r_ntc(t_c: float, k_r: float = 1.0, k_b: float = 0.0) -> float:
    """kOhm at t_c: log-interpolated centre value, scaled by R25 tolerance k_r and B shifted by k_b (fraction)."""
    lo = max(t for t in RT if t <= t_c)
    hi = min(t for t in RT if t >= t_c)
    if lo == hi:
        base = RT[lo]
    else:
        f = (t_c - lo) / (hi - lo)
        base = math.exp(math.log(RT[lo]) * (1 - f) + math.log(RT[hi]) * f)
    shift = math.exp(B * k_b * (1 / (t_c + 273.15) - 1 / 298.15))
    return base * k_r * shift


def ratio(t_c: float, r18: float, r19: float, k_r: float, k_b: float) -> float:
    rn = r_ntc(t_c, k_r, k_b)
    par = r19 * rn / (r19 + rn)
    return par / (r18 + par)


def temp_at(target: float, r18: float, r19: float, k_r: float, k_b: float) -> float:
    """Temperature where the ratio equals target (the ratio falls monotonically with temperature)."""
    lo, hi = -40.0, 80.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if ratio(mid, r18, r19, k_r, k_b) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main() -> None:
    corners = list(itertools.product((R18 * (1 - TOL_R), R18 * (1 + TOL_R)), (R19 * (1 - TOL_R), R19 * (1 + TOL_R)),
                                     (1 - TOL_R25, 1 + TOL_R25), (-TOL_B, TOL_B)))
    print("BQ25628 TS thresholds with R18 5.23k, R19 30.1k, NTC1 NCP15XH103F03RC (35a7ebf)")
    print("ratio = V(TS)/V(TS_BIAS); temperatures in C; corners: R18, R19 1 %, NTC R25 1 %, B 1 %, threshold min..max\n")
    print(f"{'threshold':32s} {'edge':8s} {'typ %':>6s} {'T at typ, nominal parts':>24s} {'T range, all corners':>22s}  action")
    for name, edge, typ, tmin, tmax, page, action in THRESH:
        t_nom = temp_at(typ / 100, R18, R19, 1.0, 0.0)
        ts = [temp_at(th / 100, *c) for th in (tmin, tmax) for c in corners]
        print(f"{name:32s} {edge:8s} {typ:6.1f} {t_nom:24.2f} {min(ts):10.2f} .. {max(ts):8.2f}  {action} ({page})")
    print()
    for t in (0, 45, 60):
        rs = [ratio(t, *c) for c in corners]
        print(f"ratio at {t:3d} C: nominal {ratio(t, R18, R19, 1.0, 0.0) * 100:.2f} %, corners {min(rs) * 100:.2f} .. {max(rs) * 100:.2f} %")
    print()
    print("NTC values for the assertion file (catalogue centre value; tolerance = R25 1 % + B 1 % shift at T):")
    for t in (0, 45):
        b_shift = abs(math.exp(B * TOL_B * (1 / (t + 273.15) - 1 / 298.15)) - 1)
        print(f"  RNTC_{t}C = {RT[t]:.3f}k, tolerance {100 * (TOL_R25 + b_shift):.2f} %")
    i_bias = 5.2 / (R18 * (1 - TOL_R))
    print(f"\nTS_BIAS current with the thermistor shorted: REGN 5.2 V max (p14) / R18 min = {i_bias:.2f} mA "
          f"(ITS_BIAS_FAULT min 2.5 mA, p14)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Sweep the assumed values of the GNSS-only switch-off benches (board 842d8600, 2026-12-01).

No datasheet in documents/ gives D9's reverse leakage, U27's Ioff, the TAU1113's own VDD current when unpowered
or after its power-down command, or any current from AVDD_BAK into VDD; U25's off-state leakage is given only at
VIN 5 V and 8 V. This script moves each of them, one at a time from the nominal set of load-switch.json, and
prints for each variant:
  - steady state with the rail off (lsw_bf_g.cir): VDD_GPS, U18 RXD1, extra +3.3V current;
  - switch-off by the datasheet's sequence, worst-case capacitors (lsw_off_g_pd.cir): time from EN_SW low until
    VDD_GPS and RXD1 are below 0.3 V (Tuya PDF p23 5.2.2);
  - switch-off while tracking (lsw_off_g.cir): the same two times.
Then, for each leakage alone, the largest value that keeps both VDD_GPS and RXD1 under 0.3 V for good
(the others at their nominal values), and the largest total current into VDD_GPS with every other leakage zero.

Run from this folder after `assert_check.py load-switch.json` has written load-switch.values.inc:
    python3 gps_off_sweep.py > gps_off_sweep.txt
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VALUES = os.path.join(HERE, "load-switch.values.inc")
TX_LINE = ".param R_txh={R_tx_drv} R_txl=1e12"

LEAKS = ["I_u25_off_hot", "I_d9_r", "I_u27_off", "I_bak_vdd"]
VARIANTS = [
    ("nominal (U25 2 uA, D9 1 uA, U27 1 uA, AVDD_BAK 0, module 1 MOhm)", {}, None),
    ("U25 0.05 uA (p5 typ, 25 C, 5 V)", {"I_u25_off_hot": 5e-8}, None),
    ("U25 0.4 uA", {"I_u25_off_hot": 4e-7}, None),
    ("U25 5 uA (p5 typ at 8 V, 85 C)", {"I_u25_off_hot": 5e-6}, None),
    ("D9 0.1 uA", {"I_d9_r": 1e-7}, None),
    ("D9 3 uA", {"I_d9_r": 3e-6}, None),
    ("D9 10 uA", {"I_d9_r": 1e-5}, None),
    ("U27 0.1 uA", {"I_u27_off": 1e-7}, None),
    ("U27 3 uA", {"I_u27_off": 3e-6}, None),
    ("AVDD_BAK -> VDD 1 uA", {"I_bak_vdd": 1e-6}, None),
    ("AVDD_BAK -> VDD 15 uA (whole backup current, p21)", {"I_bak_vdd": 1.5e-5}, None),
    ("module unpowered 100 kOhm", {"R_leak_gps": 1e5}, None),
    ("module unpowered open", {"R_leak_gps": 1e12}, None),
    ("module capacitance 0", {"C_gnss_int": 1e-12}, None),
    ("module capacitance 4.7 uF", {"C_gnss_int": 4.7e-6}, None),
    ("GNSS stops at 1.5 V", {"V_gnss_off": 1.5}, None),
    ("GNSS stops at 1.95 V", {"V_gnss_off": 1.95}, None),
    ("all leakages at 25 C (U25 0.05, D9 0.1, U27 0.1 uA)", {"I_u25_off_hot": 5e-8, "I_d9_r": 1e-7, "I_u27_off": 1e-7}, None),
    ("U0TXD low", {}, ".param R_txh=1e12 R_txl={R_tx_drv}"),
    ("U0TXD input, 45 kOhm pull-up", {}, ".param R_txh={R_wpu} R_txl=1e12"),
    ("U0TXD input, 45 kOhm pull-down", {}, ".param R_txh=1e12 R_txl={R_wpu}"),
    ("U0TXD input, no pull", {}, ".param R_txh=1e12 R_txl=1e12"),
    ("U0RXD pull-up off (no U27 Ioff current)", {"R_wpu": 1e12}, None),
    ("design option: R80 10K (rail on: 0.33 mA)", {"R80_dis": 1e4}, None),
]


def run(bench, overrides, tx_line=None):
    with tempfile.TemporaryDirectory() as t:
        for f in os.listdir(HERE):
            if f.endswith((".cir", ".inc", ".lib")):
                shutil.copy(os.path.join(HERE, f), t)
        lines = []
        for ln in open(VALUES):
            m = re.match(r"\.param (\w+)=", ln)
            if m and m.group(1) in overrides:
                ln = f".param {m.group(1)}={overrides[m.group(1)]!r}\n"
            lines.append(ln)
        open(os.path.join(t, "load-switch.values.inc"), "w").writelines(lines)
        if tx_line:
            p = os.path.join(t, bench)
            text = open(p).read().replace(TX_LINE, tx_line)
            open(p, "w").write(text)
        out = subprocess.run(["ngspice", "-b", bench], cwd=t, capture_output=True, text=True, timeout=600).stdout
    return {m.group(1).lower(): float(m.group(2)) for m in re.finditer(r"^(\w+)\s*=\s*([-\d.eE+]+)", out, re.M)}


def fmt_t(x, floor, before=None):
    if before is not None and before < 0.3:
        return "below 0.3 V already"
    if x is not None and not math.isnan(x):
        return f"{x:.2f} s"
    return "> 6 s" if floor < 0.3 else "never"


def floor_ok(ov):
    r = run("lsw_bf_g.cir", ov)
    return max(r.get("v_gps_floor", 9), r.get("v_rxd1_floor", 9))


def largest(name, base):
    """Largest value of one leakage (others as in base) that keeps VDD_GPS and RXD1 under 0.3 V for good."""
    lo, hi = 0.0, 1e-4
    for _ in range(18):
        mid = (lo + hi) / 2
        if floor_ok({**base, name: mid}) <= 0.3:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    if not os.path.exists(VALUES):
        sys.exit("run assert_check.py load-switch.json first (it writes load-switch.values.inc)")
    print("## Rail off: steady state, and the time from EN_SW low until VDD_GPS and RXD1 are below 0.3 V")
    print("Datasheet sequence = power-down command first, module current 0, C65 +20 %, C90/C91 +10 %. "
          "Tracking = switched off while drawing 21 mA, stops at V_gnss_off. 'never' = it settles above 0.3 V; 'below 0.3 V already' = the line was below 0.3 V while the rail was on.")
    print()
    print("| variant | VDD_GPS settles at | RXD1 settles at | extra +3.3V current | datasheet sequence: VDD_GPS < 0.3 V | RXD1 < 0.3 V | tracking: VDD_GPS < 0.3 V | RXD1 < 0.3 V |")
    print("|---|---|---|---|---|---|---|---|")
    for label, ov, tx in VARIANTS:
        s = run("lsw_bf_g.cir", ov, tx)
        p = run("lsw_off_g_pd.cir", ov, tx)
        k = run("lsw_off_g.cir", ov, tx)
        vg, vr = s.get("v_gps_floor", 9), s.get("v_rxd1_floor", 9)
        print(f"| {label} | {s.get('v_gps_floor', float('nan')) * 1e3:.0f} mV | {s.get('v_rxd1_floor', float('nan')) * 1e3:.0f} mV | "
              f"{s.get('ibf_g', float('nan')) * 1e6:.1f} uA | {fmt_t(p.get('t_0v3_pd'), vg)} | {fmt_t(p.get('t_rxd1_0v3_pd'), vr, p.get('v_rxd1_at_off_pd'))} | "
              f"{fmt_t(k.get('t_0v3_trk'), vg)} | {fmt_t(k.get('t_rxd1_0v3_trk'), vr, k.get('v_rxd1_at_off_trk'))} |")
    print()
    print("## Largest leakage that still lets VDD_GPS and RXD1 settle under 0.3 V (bisection on lsw_bf_g.cir)")
    print("| leakage | others at nominal | every other leakage zero |")
    print("|---|---|---|")
    zero = {n: 1e-15 for n in LEAKS}
    for name in LEAKS:
        a = largest(name, {})
        b = largest(name, {k: v for k, v in zero.items() if k != name})
        print(f"| {name} | {a * 1e6:.2f} uA | {b * 1e6:.2f} uA |")


if __name__ == "__main__":
    main()

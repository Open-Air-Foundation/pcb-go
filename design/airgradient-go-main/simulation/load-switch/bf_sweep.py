#!/usr/bin/env python3
"""Sweep the assumed values of the back-feed benches (VDD_SW off) and tabulate where the rail floats.

The behaviour of unpowered parts below their operating voltage is not in any datasheet, so the benches
lsw_bf_a_awake.cir / lsw_bf_a_sleep.cir run at assumed values. This script moves each assumed value over a
plausible range, one at a time from the nominal set, plus two combinations, and prints:
V_SW average/min/max, extra +3.3V current, current through R74 (U0TXD into the GNSS), the SDA high level,
and the SHT4x pin-above-supply voltage.

Run from this folder after `assert_check.py load-switch.json` has written load-switch.values.inc:
    python3 bf_sweep.py > bf_sweep.txt
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VALUES = os.path.join(HERE, "load-switch.values.inc")

VARIANTS = [
    ("nominal", {}),
    ("R_leak_sw 3k", {"R_leak_sw": 3e3}),
    ("R_leak_sw 30k", {"R_leak_sw": 30e3}),
    ("R_leak_sw 300k", {"R_leak_sw": 300e3}),
    ("R_leak_sw 10M", {"R_leak_sw": 10e6}),
    ("IS_esd 1e-15", {"IS_esd": 1e-15}),
    ("IS_esd 1e-12", {"IS_esd": 1e-12}),
    ("V_gnss_off 1.5", {"V_gnss_off": 1.5}),
    ("V_gnss_off 1.95", {"V_gnss_off": 1.95}),
    ("GNSS never starts", {"I_gnss": 1e-9}),
    ("GNSS never starts, S12 34uA from 2.0V", {"I_gnss": 1e-9, "V_s12_bf_on": 2.0}),
    ("S12 draws 20 mA from 1.5 V", {"I_s12_bf": 0.02, "V_s12_bf_on": 1.5}),
    ("I_u25_off 14uA (85 C estimate)", {"I_u25_off": 14e-6}),
    ("R_leak 30k, IS 1e-12", {"R_leak_sw": 30e3, "IS_esd": 1e-12}),
]
MEAS = ["vsw_avg", "vsw_min", "vsw_max", "ibf", "itx", "sda_min", "vpin_sht", "t_1v0", "v_10s", "v_60s", "v_floor"]
IDLE = [
    ("nominal (R_leak 1M, U25 off 0.4 uA)", {}),
    ("R_leak_sw 100k", {"R_leak_sw": 100e3}),
    ("R_leak_sw 10M", {"R_leak_sw": 10e6}),
    ("U25 off 0.05 uA (datasheet typ, R1 10k)", {"I_u25_off": 5e-8}),
    ("U25 off 14 uA (85 C estimate)", {"I_u25_off": 14e-6}),
]


def run(bench, overrides):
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
        out = subprocess.run(["ngspice", "-b", bench], cwd=t, capture_output=True, text=True, timeout=600).stdout
    res = {}
    for name in MEAS:
        m = re.search(rf"^{name}(_\w+)?\s*=\s*([-\d.eE+]+)", out, re.M)
        res[name] = float(m.group(2)) if m else float("nan")
    return res


def main():
    if not os.path.exists(VALUES):
        sys.exit("run assert_check.py load-switch.json first (it writes load-switch.values.inc)")
    for scen in ("awake", "sleep"):
        print(f"## case a, {scen}: {'U0TXD high (R74 feeds the GNSS)' if scen == 'awake' else 'U0TXD released'}; I2C idle high")
        print("| variant | V_SW avg | V_SW min | V_SW max | extra I from +3.3V | I via R74 | SDA min | SHT4x pin - VDD |")
        print("|---|---|---|---|---|---|---|---|")
        for label, ov in VARIANTS:
            r = run(f"lsw_bf_a_{scen}.cir", ov)
            print(f"| {label} | {r['vsw_avg']:.2f} V | {r['vsw_min']:.2f} V | {r['vsw_max']:.2f} V | "
                  f"{r['ibf'] * 1e6:.0f} uA | {r['itx'] * 1e6:.0f} uA | {r['sda_min']:.2f} V | {r['vpin_sht']:.2f} V |")
        print()
    print("## case a, rail off with every line held low (no back-feed): lsw_off_idle.cir")
    print("| variant | time to 1.0 V | V at 10 s | V at 60 s | floor (120 s) |")
    print("|---|---|---|---|---|")
    for label, ov in IDLE:
        r = run("lsw_off_idle.cir", ov)
        print(f"| {label} | {r['t_1v0']:.1f} s | {r['v_10s']:.2f} V | {r['v_60s']:.2f} V | {r['v_floor']:.3f} V |")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Sweep the two unpublished figures of the reversed-cell benches (BAT-13 to BAT-18).

IS_sub: saturation current of the ICs' substrate diodes (not published), 1e-15 to 1e-12 A.
I_leak_Q: off-state leakage of a CSD83325L half, 1 uA (SLPS494C p3 maximum at 9.6 V) down to 10 nA
(an assumed typical value). Writes reverse_sweep.txt.

usage: python3 reverse_sweep.py [--ngspice PATH]
"""
import argparse
import itertools
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import insert_sweep as S

HERE = Path(__file__).resolve().parent


def run(bench, vals, ngspice):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "battery.values.inc").write_text("".join(f".param {k}={v!r}\n" for k, v in vals.items()))
        for f in ("csd83325l.lib", "board_bat.inc", "reverse_parts.inc", bench):
            shutil.copy(HERE / f, tmp)
        out = subprocess.run([ngspice, "-b", bench], cwd=tmp, capture_output=True, text=True, timeout=120)
    return {k.lower(): float(v) for k, v in S.MEAS.findall(out.stdout + out.stderr)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ngspice", default=shutil.which("ngspice") or "ngspice")
    args = ap.parse_args()
    base = S.base_values()
    lines = ["reverse_sweep.py: reversed cell (4.25 V), DC operating point", "",
             f"{'IS_sub':>8} {'I_leak_Q':>9} | {'U3 pin min':>10} {'I into U3':>10} {'Pack+/SYS min':>13} "
             f"{'Q6 VGS':>7} {'Q6 VS1S2':>8} | {'USB: U3 pin min':>15} {'Q3 VGS':>7}"]
    for isub, ilk in itertools.product((1e-15, 1e-14, 1e-13, 1e-12), (1e-6, 1e-8)):
        vals = dict(base, IS_sub=isub, I_leak_Q=ilk)
        a = run("reverse_cell.cir", vals, args.ngspice)
        b = run("reverse_cell_usb.cir", vals, args.ngspice)
        lines.append(f"{isub:8.0e} {ilk:9.0e} | {a.get('rev_u3_min', float('nan')):10.3f} "
                     f"{a.get('rev_i_u3', float('nan')) * 1e6:8.3f}uA {a.get('rev_pack_min', float('nan')):13.3f} "
                     f"{a.get('rev_vgs6_min', float('nan')):7.2f} {a.get('rev_vss6_max', float('nan')):8.2f} | "
                     f"{b.get('rev_u3_min_usb', float('nan')):15.3f} {b.get('rev_vgs3_min_usb', float('nan')):7.2f}")
    (HERE / "reverse_sweep.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

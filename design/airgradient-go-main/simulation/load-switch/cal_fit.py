#!/usr/bin/env python3
"""Fit the Q2 parameters of tps27081a.lib to TPS27081A SLVSBE9E Table 2 (p11) and show the rise time of the GO values.

Table 2, R1 = 10 kOhm, R2 = 1 kOhm, C1 = 1 uF, CLOAD = 10 uF: 3.68 ms at VIN 1.2 V, 1.89 ms at 3.3 V,
1.44 ms at 5 V (10 % to 90 %). Q2 is fitted to the 1.2 V and 5 V entries; the 3.3 V entry is held out and
checked by lsw_calib.cir. Then it prints tRISE for R76 100K / R77 10K / C89 0.1 uF at VIN 3.31 V for three
ON/OFF levels, and the sensitivity to the assumed Q1 capacitances.

Run from this folder: python3 cal_fit.py   (needs ngspice and scipy)
"""
import math
import os
import re
import subprocess
import tempfile

from scipy.optimize import least_squares

TABLE2 = {1.2: 3.68e-3, 3.3: 1.89e-3, 5.0: 1.44e-3}


def rise(vin, r1, r2, c1, vt2, kp2, von=None, cgs=500e-12, cgd=100e-12):
    von = vin if von is None else von
    deck = f"""* Table 2 circuit
.model PQ1 PMOS LEVEL=1 VTO=-0.486 KP=9.03 LAMBDA=0.01 IS=1e-18
.model NQ2 NMOS LEVEL=1 VTO={vt2} KP={kp2} LAMBDA=0.02 IS=1e-18
V1 vin 0 {vin}
Von on 0 PWL(0 0 10u 0 11u {von})
M1 out g vin vin PQ1
Cgs vin g {cgs}
Cgd out g {cgd}
M2 g on r2 r2 NQ2
R1 vin g {r1}
R2 r2 0 {r2}
C1 g out {c1}
CL out 0 10u
RL out 0 1meg
.tran 2u 20m 0 2u
.meas tran tr TRIG v(out) VAL={0.1 * vin} RISE=1 TARG v(out) VAL={0.9 * vin} RISE=1
.end
"""
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "c.cir")
        open(f, "w").write(deck)
        out = subprocess.run(["ngspice", "-b", f], capture_output=True, text=True).stdout
    m = re.search(r"^tr\s*=\s*([-\d.eE+]+)", out, re.M)
    return float(m.group(1)) if m else None


def main():
    def resid(p):
        vt2, k = p[0], 10 ** p[1]
        out = []
        for v in (1.2, 5.0):
            r = rise(v, 10e3, 1e3, 1e-6, vt2, k)
            out.append(math.log(r / TABLE2[v]) if r else 5.0)
        return out

    s = least_squares(resid, [0.3, math.log10(2e-3)], diff_step=[0.01, 0.01], bounds=([0.0, -4], [0.9, -1]))
    vt2, kp2 = s.x[0], 10 ** s.x[1]
    print(f"Q2 fit: VTO {vt2:.4f} V, KP {kp2:.4g} A/V^2 (fitted to 1.2 V and 5 V)")
    for v, t in TABLE2.items():
        r = rise(v, 10e3, 1e3, 1e-6, vt2, kp2)
        print(f"  Table 2 VIN {v} V: model {r * 1e3:.3f} ms, datasheet {t * 1e3:.2f} ms ({(r / t - 1) * 100:+.1f} %)")
    print("GO values (R76 100K, R77 10K, C89 0.1 uF, VIN 3.31 V, CLOAD 10 uF):")
    for von in (3.31, 2.31, 1.6):
        print(f"  ON/OFF {von} V: tRISE {rise(3.31, 100e3, 10e3, 0.1e-6, vt2, kp2, von=von) * 1e3:.3f} ms")
    print("Bracket with a level-1 Q2 of threshold 1.0 V fitted to the 3.3 V entry alone:")
    lo, hi = 1e-5, 1.0
    for _ in range(30):
        k = math.sqrt(lo * hi)
        t = rise(3.3, 10e3, 1e3, 1e-6, 1.0, k)
        lo, hi = (k, hi) if (t is None or t > 1.89e-3) else (lo, k)
    print(f"  KP {k:.4g}: 5 V {rise(5.0, 10e3, 1e3, 1e-6, 1.0, k) * 1e3:.3f} ms (datasheet 1.44); "
          f"GO at ON/OFF 3.31 V {rise(3.31, 100e3, 10e3, 0.1e-6, 1.0, k) * 1e3:.3f} ms, "
          f"at 2.31 V {rise(3.31, 100e3, 10e3, 0.1e-6, 1.0, k, von=2.31) * 1e3:.3f} ms")
    print("Sensitivity to the assumed Q1 capacitances (GO values, ON/OFF 3.31 V):")
    for cgs, cgd in ((100e-12, 30e-12), (500e-12, 100e-12), (1.5e-9, 400e-12)):
        print(f"  Cgs {cgs * 1e12:.0f} pF, Cgd {cgd * 1e12:.0f} pF: "
              f"{rise(3.31, 100e3, 10e3, 0.1e-6, vt2, kp2, cgs=cgs, cgd=cgd) * 1e3:.3f} ms")


if __name__ == "__main__":
    main()

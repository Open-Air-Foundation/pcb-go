#!/usr/bin/env python3
"""Fit the behavioral TPS63802 (U8) used by the turn-on benches: a source behind 5 mOhm and an inductance.

Basis: TPS63802 SLVSEU9D Figure 10-21 (p25): VI 2.5 V, VO 3.3 V, MODE low (as on GO: U8 MODE = GND),
IO 100 mA -> 1 A in 1 us, cursor dV = -139.41 mV. The figure's output capacitance is taken as one 22 uF
working at 12 uF effective (assumed, as in the 2026-11-06 power-path model). The loop inductance L_u8
is the one value fitted. The model has no control loop: after the step it recovers through L and R only,
so it shows the first droop, not the loop's slower recovery (that is the pdn-3v3 agent's model).

Run from this folder: python3 fit_u8.py   (prints L_u8; the value goes into load-switch.json)
"""
import math, os, subprocess, tempfile
import numpy as np

def droop(L, step=0.9, base=0.1, c=12e-6, esr=0.003, esl=0.5e-9):
    deck = f"""* fit
Vr r 0 3.308
Rr r x 0.005
Lr x u8 {L}
C1 u8 c1 {c}
R1 c1 e1 {esr}
L1 e1 0 {esl}
Il u8 0 PWL(0 {base} 20u {base} 21u {base + step} 200u {base + step})
.control
tran 5n 200u 0 5n
meas tran v0 FIND v(u8) AT=19u
meas tran vmin MIN v(u8)
print v0-vmin
.endc
.end
"""
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "c.cir"); open(f, "w").write(deck)
        out = subprocess.run(["ngspice", "-b", f], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.strip().startswith("v0-vmin"):
            return float(line.split("=")[1])
    raise RuntimeError(out[-500:])

lo, hi = 1e-9, 3e-6
for _ in range(40):
    L = math.sqrt(lo * hi)
    if droop(L) > 0.13941:
        hi = L
    else:
        lo = L
print(f"L_u8 = {L:.4g} H gives {droop(L) * 1e3:.2f} mV for the 0.9 A step of Figure 10-21 (datasheet 139.41 mV)")

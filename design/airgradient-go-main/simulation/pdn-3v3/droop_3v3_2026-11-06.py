"""Load step on +3.1V. The regulator behind its output caps is fitted to TPS63802 Figure 10-21 (0.9 A step, 1 x 22 uF, -139 mV)."""
import math, os, subprocess, tempfile
import numpy as np
def sim(step, parts, L_eq, tr=1e-6, base=0.1):
    lines = ["* droop", "Vr r 0 3.308", f"Rr r x 0.005", f"Lr x u8 {L_eq}"]
    n = 0
    for node, c, esr, esl in parts:
        n += 1
        lines += [f"C{n} {node} c{n} {c}", f"R{n} c{n} e{n} {esr}", f"L{n} e{n} 0 {esl}"]
    lines += ["Rp u8 u4a 0.0076", "Lp u4a u4 5n", "Rs u8 s12a 0.006", "Ls s12a s12 3n"]
    lines += [f"Il u4 0 PWL(0 {base} 20u {base} {20e-6 + tr} {base + step} 200u {base + step})"]
    with tempfile.TemporaryDirectory() as t:
        d = os.path.join(t, "o"); f = os.path.join(t, "c")
        open(f, "w").write("\n".join(lines + [".control", "tran 5n 200u 0 5n", f"wrdata {d} v(u8) v(u4) v(s12)", ".endc", ".end"]))
        subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, timeout=120)
        a = np.loadtxt(d)
    i0 = a[:, 0] < 19e-6
    return a[i0, 1][-1] - a[:, 1].min(), a[i0, 3][-1] - a[:, 3].min(), a[i0, 5][-1] - a[:, 5].min()
# fit
ds = [("u8", 12e-6, 0.003, 0.5e-9)]
lo, hi = 1e-8, 3e-6
for _ in range(30):
    L = math.sqrt(lo * hi)
    if sim(0.9, ds, L)[0] > 0.139:
        hi = L
    else:
        lo = L
print(f"fitted loop L {L * 1e9:.0f} nH gives {sim(0.9, ds, L)[0] * 1e3:.0f} mV for the datasheet step")
ours = [("u8", 18e-6, 0.003, 0.6e-9), ("u8", 18e-6, 0.003, 0.6e-9), ("u4", 4.5e-6, 0.005, 0.4e-9), ("u4", 0.1e-6, 0.03, 0.4e-9), ("u4", 0.2e-6, 0.03, 0.4e-9), ("s12", 1e-6, 0.01, 0.4e-9), ("s12", 1e-6, 0.01, 0.4e-9)]
for step in (0.316, 0.4, 0.426):
    a = sim(step, ours, L)
    print(f"step {step * 1e3:.0f} mA: dip at U8 {a[0] * 1e3:.1f}, U4 {a[1] * 1e3:.1f}, S12 {a[2] * 1e3:.1f} mV")
more = ours + [("u8", 18e-6, 0.003, 0.6e-9)]
print("one more 22 uF at U8, 426 mA:", [round(x * 1e3, 1) for x in sim(0.426, more, L)])

print("Budget, V. FB +-1 %, R22 and R24 +-1 % assumed; line + load 0.4 %; copper from the DC solve; IFB 100 nA max")
a = sim(0.426, ours, L)
for name, r1, r2 in (("475k/91k old", 475, 91), ("511k/91k new", 511, 91)):
    vn = 0.5 * (1 + r1 / r2)
    lo = 0.495 * (1 + r1 * 0.99 / (r2 * 1.01))
    hi = 0.505 * (1 + r1 * 1.01 / (r2 * 0.99))
    k = r1 / r2 / (1 + r1 / r2)
    rss = math.sqrt(0.01 ** 2 + 2 * (0.01 * k) ** 2)
    for label, v0 in (("nominal", vn), ("RSS", vn * (1 - rss)), ("worst", lo)):
        v = v0 * (1 - 0.004) if label != "nominal" else v0 * (1 - 0.004)
        print(f"  {name} {label:8s} Vout {v:.3f}: U4 at TX {v - 0.004 - 0.002 - a[1]:.3f} (min 3.0, margin {1e3*(v - 0.006 - a[1] - 3.0):.0f} mV); S12 steady {v - 0.005:.3f} ({1e3*(v - 0.005 - 3.05):.0f}), TX {v - 0.005 - a[2]:.3f} ({1e3*(v - 0.005 - a[2] - 3.05):.0f})")
    print(f"  {name} nominal {vn:.4f}; divider-only {lo:.3f}..{hi:.3f}; highest with line/load {hi * 1.004:.3f}, with IFB {hi * 1.004 + 100e-9 * r1 * 1e3:.3f}")

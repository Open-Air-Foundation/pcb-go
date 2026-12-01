"""Buzzer U6 / Q4 / D6: buzzer.cir over the corners of what is not on file or not fixed.

Swept: L_coil (HYG-8503A gives no inductance: 50 uH to 1 mH, assumed), R_coil 13/16/19 ohm (HYG-8503A p2, 16 +-3),
BF_Q4 85/160/300 (no SS8050 datasheet on file: assumed spread of the usual hFE classes), +3.3V 3.21/3.308/3.41 V
(R-V3-13), IO8 high level 1.0 x VDD (driven, R_io 16.5 ohm) or 0.8 x VDD (ESP32-C5-MINI-1 v1.4 Table 6-3 p32 floor).
Writes buzzer_sweep.json, buzzer_sweep.txt and buzzer_sweep.png beside this file.
usage: python3 buzzer_sweep.py   (run assert_check.py once first, so analog-discretes.values.inc exists)
"""
import itertools
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
BENCH = (HERE / "buzzer.cir").read_text()
BASE = (HERE / "analog-discretes.values.inc").read_text()
MEAS = re.compile(r"^\s*([a-z_0-9]+)\s*=\s*([-+0-9.eE]+)", re.M)


def run(over: dict, wave: bool = False, tmp: Path = None):
    inc = BASE + "".join(f".param {k}={v!r}\n" for k, v in over.items())
    (tmp / "analog-discretes.values.inc").write_text(inc)
    bench = BENCH
    if wave:
        bench = bench.replace(".end", ".control\nrun\nwrdata wave.txt i(Vsense) v(coll) i(Vd6s) i(Vqc)\n.endc\n.end")
    (tmp / "b.cir").write_text(bench)
    out = subprocess.run(["ngspice", "-b", "b.cir"], cwd=tmp, capture_output=True, text=True).stdout
    m = {k: float(v) for k, v in MEAS.findall(out)}
    if wave:
        m["wave"] = np.loadtxt(tmp / "wave.txt")
    return m


def main():
    grid = dict(L_coil=[50e-6, 200e-6, 1e-3], R_coil=[13.0, 16.0, 19.0], BF_Q4=[85.0, 160.0, 300.0],
                V33=[3.21, 3.308, 3.41], VOH_frac=[1.0, 0.8])
    rows = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for combo in itertools.product(*grid.values()):
            over = dict(zip(grid, combo))
            m = run(over, tmp=tmp)
            rows.append({**over, **{k: m.get(k) for k in ("i_pk", "i_avg", "i_rms", "vce_pk", "vce_on", "ic_end",
                                                           "ib_on", "vcoil_pp", "beta_forced", "p_q4", "id6_pk", "id6_avg", "p_d6", "icoil_rms")}})
        nom = run(dict(L_coil=200e-6, R_coil=16.0, BF_Q4=160.0, V33=3.308, VOH_frac=1.0), wave=True, tmp=tmp)
        bad = run(dict(L_coil=200e-6, R_coil=13.0, BF_Q4=85.0, V33=3.21, VOH_frac=0.8), wave=True, tmp=tmp)
        fixes = {r: run(dict(L_coil=200e-6, R_coil=13.0, BF_Q4=85.0, V33=3.21, VOH_frac=0.8, R23=r), tmp=tmp)
                 for r in (470.0, 330.0, 220.0)}
    (HERE / "buzzer_sweep.json").write_text(json.dumps(dict(grid=grid, rows=rows), indent=1))

    def ext(key, f):
        r = f(rows, key=lambda r: r[key])
        return r[key], {k: r[k] for k in grid}

    lines = [f"buzzer.cir over {len(rows)} corners (grid: {json.dumps(grid)})"]
    for key, unit, scale in (("i_pk", "mA", 1e3), ("i_avg", "mA", 1e3), ("i_rms", "mA", 1e3), ("vce_pk", "V", 1),
                             ("vce_on", "V", 1), ("vcoil_pp", "V", 1), ("beta_forced", "", 1), ("p_q4", "mW", 1e3),
                             ("id6_pk", "mA", 1e3), ("id6_avg", "mA", 1e3), ("p_d6", "mW", 1e3), ("icoil_rms", "mA", 1e3), ("ib_on", "mA", 1e3)):
        lo, clo = ext(key, min)
        hi, chi = ext(key, max)
        lines.append(f"  {key:12s} {lo * scale:8.3f} .. {hi * scale:8.3f} {unit:3s}  min at {clo}  max at {chi}")
    sat = [r for r in rows if r["vce_on"] is not None and r["vce_on"] > 0.4]
    lines.append(f"corners where Q4 is out of saturation (VCE > 0.4 V at the end of the on half): {len(sat)} of {len(rows)}")
    for r in sorted(sat, key=lambda r: -r["vce_on"])[:12]:
        lines.append("   " + ", ".join(f"{k}={r[k]:g}" for k in grid) + f": VCE {r['vce_on']:.2f} V, coil {r['vcoil_pp']:.2f} V, "
                     f"Ic {r['ic_end'] * 1e3:.0f} mA, Q4 {r['p_q4'] * 1e3:.0f} mW")
    under2 = [r for r in rows if r["vcoil_pp"] < 2.0]
    lines.append(f"corners with the coil under the buzzer's 2 Vp-p operating minimum (HYG-8503A p2): {len(under2)}")
    lines.append("by BF_Q4 (all other corners): lowest coil voltage / highest VCE(on) / highest Q4 mW")
    for bf in grid["BF_Q4"]:
        rs = [r for r in rows if r["BF_Q4"] == bf]
        lines.append(f"   BF {bf:5.0f}: {min(r['vcoil_pp'] for r in rs):.2f} V / {max(r['vce_on'] for r in rs):.2f} V / "
                     f"{max(r['p_q4'] for r in rs) * 1e3:.0f} mW")
    lines.append("nominal (L 200u, R 16, BF 160, 3.308 V, VOH 1.0): " + ", ".join(
        f"{k} {nom[k]:.4g}" for k in ("i_pk", "i_avg", "i_rms", "vce_pk", "vce_on", "vcoil_pp", "p_q4")))
    lines.append("bad corner (L 200u, R 13, BF 85, 3.21 V, VOH 0.8): " + ", ".join(
        f"{k} {bad[k]:.4g}" for k in ("i_pk", "i_avg", "i_rms", "vce_pk", "vce_on", "vcoil_pp", "p_q4")))
    for r, m in fixes.items():
        lines.append(f"bad corner with R23 {r:.0f} ohm: VCE(on) {m['vce_on']:.3f} V, coil {m['vcoil_pp']:.2f} V, "
                     f"IB {m['ib_on'] * 1e3:.2f} mA, forced beta {m['beta_forced']:.0f}, rail peak {m['i_pk'] * 1e3:.0f} mA, Q4 {m['p_q4'] * 1e3:.0f} mW")
    (HERE / "buzzer_sweep.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4), dpi=110, constrained_layout=True)
    T = 1 / 2700
    for m, lab, col in ((nom, "nominal", "#1f6fb4"), (bad, "BF 85, 13 ohm, 3.21 V, VOH 0.8 VDD", "#c0392b")):
        w = m["wave"]
        t = (w[:, 0] - 1e-3) / T
        k = (t > 6) & (t < 9)
        ax[0].plot(t[k], w[k, 1] * 1e3, color=col, lw=1.2, label=lab)
        ax[1].plot(t[k], w[k, 3], color=col, lw=1.2, label=lab)
        ax[2].plot(t[k], w[k, 5] * 1e3, color=col, lw=1.2, label=lab)
    ax[0].set_title("Current drawn from +3.3V by the buzzer branch", fontsize=9.5)
    ax[0].set_ylabel("mA")
    ax[1].set_title("Q4 collector (the kick at turn-off is clamped by D6)", fontsize=9.5)
    ax[1].set_ylabel("V")
    ax[2].set_title("D6 current (coil current after Q4 turns off)", fontsize=9.5)
    ax[2].set_ylabel("mA")
    for a in ax:
        a.set_xlabel("periods of 2.7 kHz")
        a.grid(alpha=0.3)
        a.legend(fontsize=8)
    fig.suptitle("U6 / Q4 / D6, L_coil 200 uH (assumed)", fontsize=10)
    fig.savefig(HERE / "buzzer_sweep.png")


if __name__ == "__main__":
    main()

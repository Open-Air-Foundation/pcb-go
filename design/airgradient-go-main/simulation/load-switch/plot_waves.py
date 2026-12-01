#!/usr/bin/env python3
"""Plot the turn-on (cases a and b), the turn-off and the back-feed (case a, awake and asleep) waveforms.

Runs copies of the benches with a `wrdata` added, in a temporary folder, and writes lsw_waves.png here.
Run from this folder after assert_check.py has written load-switch.values.inc:  python3 plot_waves.py
"""
import os
import shutil
import subprocess
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def run(bench, vectors):
    with tempfile.TemporaryDirectory() as t:
        for f in os.listdir(HERE):
            if f.endswith((".cir", ".inc", ".lib")):
                shutil.copy(os.path.join(HERE, f), t)
        text = open(os.path.join(t, bench)).read()
        text = text.replace("\n.end\n", f"\n.control\nrun\nwrdata out.dat {' '.join(vectors)}\n.endc\n.end\n")
        open(os.path.join(t, "w.cir"), "w").write(text)
        subprocess.run(["ngspice", "-b", "w.cir"], cwd=t, capture_output=True, text=True, timeout=600)
        a = np.loadtxt(os.path.join(t, "out.dat"))
    return a[:, 0], [a[:, 2 * i + 1] for i in range(len(vectors))]


def main():
    fig, ax = plt.subplots(2, 2, figsize=(11, 7.5))
    for case, style in (("a", "-"), ("b", "--")):
        t, (en, sw, i25, u4) = run(f"lsw_on_{case}.cir", ["v(en)", "v(sw)", "i(Vsense25)", "v(u4)"])
        k = (t > 0.5e-3) & (t < 5e-3)
        ax[0, 0].plot(t[k] * 1e3, sw[k], style, label=f"VDD_SW, case {case}")
        ax[0, 0].plot(t[k] * 1e3, i25[k] * 20, style, label=f"I(U25) x20 A, case {case}")
        if case == "a":
            ax[0, 0].plot(t[k] * 1e3, en[k], ":", label="EN_SW")
        ax[0, 1].plot(t[k] * 1e3, (u4[k] - u4[k][0]) * 1e3, style, label=f"+3.3V at U4, change, case {case}")
    ax[0, 0].set(xlabel="ms", ylabel="V", title="Switch-on (EN_SW released at 1 ms)")
    ax[0, 0].legend(fontsize=7)
    ax[0, 0].grid(alpha=0.3)
    ax[0, 1].set(xlabel="ms", ylabel="mV", title="+3.3V at U4 during switch-on (U8 model, no loop)")
    ax[0, 1].legend(fontsize=7)
    ax[0, 1].grid(alpha=0.3)
    t, (en, sw, i25) = run("lsw_off_a.cir", ["v(en)", "v(sw)", "i(Vsense25)"])
    k = t > 15e-3
    ax[1, 0].plot(t[k] * 1e3, sw[k], label="VDD_SW")
    ax[1, 0].plot(t[k] * 1e3, en[k], ":", label="EN_SW")
    ax[1, 0].plot(t[k] * 1e3, i25[k] * 10, label="I(U25) x10 A")
    ax[1, 0].set(xlabel="ms", ylabel="V", title="Switch-off, case a, SHT4x heater 100 mA (P6 low at 20 ms)")
    ax[1, 0].legend(fontsize=7)
    ax[1, 0].grid(alpha=0.3)
    for scen, style in (("awake", "-"), ("sleep", "--")):
        t, (far, sda) = run(f"lsw_bf_a_{scen}.cir", ["v(far)", "v(sda)"])
        k = (t > 1.9) & (t < 1.95)
        ax[1, 1].plot((t[k] - 1.9) * 1e3, far[k], style, label=f"VDD_SW off, {scen}")
        ax[1, 1].plot((t[k] - 1.9) * 1e3, sda[k], style, label=f"SDA idle, {scen}")
    ax[1, 1].axhline(0.75 * 3.308, color="k", lw=0.8, ls=":", label="U4 VIH 0.75 x VDD")
    ax[1, 1].axhline(0.2, color="r", lw=0.8, ls=":", label="S12 SDV 0.2 V")
    ax[1, 1].set(xlabel="ms (window at 1.9 s)", ylabel="V", ylim=(0, 3.4),
                 title="Rail off, case a: back-fed rail and I2C high level")
    ax[1, 1].legend(fontsize=7)
    ax[1, 1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "lsw_waves.png"), dpi=90)


if __name__ == "__main__":
    main()

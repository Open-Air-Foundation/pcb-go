#!/usr/bin/env python3
"""Plot the GNSS-only switched rail (board 842d8600): switch-on, +3.3V at U4, and the two switch-off cases.

Runs copies of lsw_on_g.cir, lsw_off_g.cir and lsw_off_g_pd.cir with a `wrdata` added, in a temporary folder, and
writes lsw_gps_waves.png here. Run from this folder after assert_check.py has written load-switch.values.inc:
    python3 plot_gps.py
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


def t_off_fw():
    for ln in open(os.path.join(HERE, "load-switch.values.inc")):
        if ln.startswith(".param t_off_fw="):
            return float(ln.split("=")[1])
    return float("nan")


def main():
    toff = t_off_fw()
    fig, ax = plt.subplots(2, 2, figsize=(11, 7.5))
    t, (en, sw, gps, i25, u4) = run("lsw_on_g.cir", ["v(en)", "v(sw)", "v(gps)", "i(Vsense25)", "v(u4)"])
    k = (t > 0.5e-3) & (t < 5e-3)
    ax[0, 0].plot(t[k] * 1e3, en[k], ":", label="EN_SW")
    ax[0, 0].plot(t[k] * 1e3, sw[k], label="VDD_SW")
    ax[0, 0].plot(t[k] * 1e3, gps[k], "--", label="VDD_GPS")
    ax[0, 0].plot(t[k] * 1e3, i25[k] * 20, label="I(U25) x20 A")
    ax[0, 0].set(xlabel="ms", ylabel="V", title="Switch-on, GNSS only (EN_SW released at 1 ms)")
    ax[0, 0].legend(fontsize=7)
    ax[0, 0].grid(alpha=0.3)
    ax[0, 1].plot(t[k] * 1e3, (u4[k] - u4[k][0]) * 1e3, label="+3.3V at U4, change")
    ax[0, 1].set(xlabel="ms", ylabel="mV", title="+3.3V at U4 during switch-on (U8 model, no loop)")
    ax[0, 1].legend(fontsize=7)
    ax[0, 1].grid(alpha=0.3)
    for col, bench, title in ((0, "lsw_off_g.cir", "Switch-off while tracking (P6 low at 20 ms)"),
                              (1, "lsw_off_g_pd.cir", "Switch-off after the power-down command, worst-case C")):
        t, (en, gps, rxd1) = run(bench, ["v(en)", "v(gps)", "v(rxd1)"])
        a = ax[1, col]
        a.plot(t, gps, label="VDD_GPS")
        a.plot(t, rxd1, "--", label="U18 RXD1")
        a.plot(t, en, ":", label="EN_SW")
        a.axhline(0.3, color="r", lw=0.8, ls=":", label="0.3 V (Tuya p23)")
        a.axvline(0.02 + toff, color="k", lw=0.8, ls="-.", label=f"t_off_fw {toff:g} s")
        a.set(xlabel="s", ylabel="V", ylim=(0, 3.5), title=title)
        a.legend(fontsize=7)
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "lsw_gps_waves.png"), dpi=90)


if __name__ == "__main__":
    main()

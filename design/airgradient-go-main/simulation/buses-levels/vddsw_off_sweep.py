"""Sweep of the I2C idle-high level with VDD_SW off against the load the unpowered parts put on the back-fed rail.
Circuit a of i2c_vddsw_off.cir (pull-ups, ESD clamps of the four switched I2C parts, U0TXD through R74, U25 leakage)
with R_SW_OFF from 100 ohm to 1 Mohm, U0TXD low and high. The rail load the board really has is for agent load-switch
and the bench; this shows where the bus stops working.

usage: python3 vddsw_off_sweep.py      (run assert_check.py first so buses-levels.values.inc exists; writes
vddsw_off_sweep.txt and vddsw_off_sweep.png)
"""
import re, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
NG = shutil.which("ngspice") or "/opt/homebrew/bin/ngspice"
bench = (HERE / "i2c_vddsw_off.cir").read_text()
inc = (HERE / "buses-levels.values.inc").read_text()


def run(rload, uart):
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "buses-levels.values.inc").write_text(inc + ".param R_SW_OFF=%g\n.param UART_HIGH=%d\n" % (rload, uart))
        (Path(td) / "b.cir").write_text(bench)
        out = subprocess.run([NG, "-b", "b.cir"], cwd=td, capture_output=True, text=True).stdout
    get = lambda n: float(re.search(r"^%s\s*=\s*([-+0-9.eE]+)" % n, out, re.M).group(1))
    return get("vhi_nostart"), get("vrail_nostart")


R = np.logspace(2, 6, 33)
rows = []
for uart in (0, 1):
    for r in R:
        vh, vr = run(r, uart)
        rows.append((uart, r, vh, vr, vr / r))
lines = ["I2C idle-high with VDD_SW off vs the back-fed rail's load (i2c_vddsw_off.cir circuit a)",
         "VIH: LIS2DH12 0.8 Vdd_IO = 2.65 V, ESP32 0.75 VDD = 2.48 V, TCA6408A/SPS30 0.7 VDD = 2.32 V (at 3.31 V);",
         "VIL: TCA6408A 0.99 V, ESP32 0.83 V, LIS2DH12 0.66 V, BQ25628 0.42 V",
         "%-6s %10s %9s %9s %11s" % ("U0TXD", "R_load", "bus high", "rail", "rail load")]
for uart, r, vh, vr, i in rows:
    lines.append("%-6s %8.0f ohm %7.3f V %7.3f V %8.1f uA" % ("high" if uart else "low", r, vh, vr, i * 1e6))
for uart in (0, 1):
    sub = [(r, vh, vr) for u, r, vh, vr, _ in rows if u == uart]
    for vih, name in ((2.65, "LIS2DH12 VIH"), (2.32, "0.7 VDD")):
        ok = [r for r, vh, vr in sub if vh >= vih]
        lines.append("U0TXD %s: bus high >= %.2f V (%s) needs R_load >= %s" % ("high" if uart else "low", vih, name,
                     ("%.0f ohm (rail draw <= %.0f uA)" % (min(ok), [vr for r, vh, vr in sub if r == min(ok)][0] / min(ok) * 1e6)) if ok else "more than 1 Mohm"))
(HERE / "vddsw_off_sweep.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines[-4:]))
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for uart, sty in ((0, "-"), (1, "--")):
        sub = [(r, vh, vr) for u, r, vh, vr, _ in rows if u == uart]
        ax.semilogx([s[0] for s in sub], [s[1] for s in sub], "k" + sty, label="bus high, U0TXD %s" % ("high" if uart else "low"))
        ax.semilogx([s[0] for s in sub], [s[2] for s in sub], "C0" + sty, label="VDD_SW (back-fed), U0TXD %s" % ("high" if uart else "low"))
    for v, t in ((2.65, "LIS2DH12 VIH"), (2.32, "0.7 VDD"), (0.99, "TCA6408A VIL"), (2.0, "TAU1113 VDD min")):
        ax.axhline(v, color="C3" if "VI" in t else "C2", lw=0.8, ls=":")
        ax.text(1.1e2, v + 0.04, t, fontsize=7)
    ax.set_xlabel("load of the unpowered VDD_SW parts (ohm)"); ax.set_ylabel("V")
    ax.set_title("I2C with VDD_SW off: idle-high level against the back-fed rail's load", fontsize=9)
    ax.legend(fontsize=7, loc="lower right"); ax.grid(True, which="both", lw=0.3)
    fig.tight_layout(); fig.savefig(HERE / "vddsw_off_sweep.png", dpi=110)
except ImportError:
    pass

"""Radiated estimate from the SPI lines' board loops on the 3.1 copper (port of spi-sim-2026-11-06/sim_emi.py).
  python3 emi.py paths.json si-fast.json OUTDIR          writes emi.txt and emi.png
Ott's differential-mode loop formula, E = 2.63e-14 f^2 A I / r (V/m, r = 3 m), summed over every ladder section with
all sections in phase and facing the same way (an upper bound for the board alone). Loop area of a section = its length
x the height to its reference plane (F/B 0.1164 mm, In3 0.13 mm). Square wave at steady state, values of si-fast.json
at case d (20 mA default, 1 ns). Not in it: the display's flex and cable common mode, which dominate a real scan; the
absolute level is +-10-20 dB, the comparison between lines and with the earlier board is the useful part.
Limit lines: FCC Part 15 Class B at 3 m (40 / 43.5 / 46 / 54 dBuV/m), a regulatory figure, not in documents/."""
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

import benches

P = json.load(open(sys.argv[1]))
A = json.load(open(sys.argv[2]))
OUT = sys.argv[3]
H = {"F": 0.1164 + 0.0175, "B": 0.1164 + 0.0175, "3": 0.13 + 0.0076}


class EmiCkt(benches.Ckt):
    def __init__(self, sfx):
        super().__init__(sfx)
        self.currents = []

    def ladder(self, a, pieces):
        n = a
        for p in pieces:
            if p["kind"] == "via":
                m = self.node()
                self.add(f"{self.el('L')} {n} {m} {{L_VIA}}")
                self.add(f"{self.el('C')} {m} 0 {{C_VIA}}")
                n = m
                continue
            td = p["L"] * p["tpd"] * 1e-3
            k = max(1, math.ceil(p["L"] / benches.DX - 1e-9))
            ls, cs = p["z"] * td / k, td / p["z"] / k * 1e3
            for _ in range(k):
                m = self.node()
                el = self.el("L")
                self.add(f"{el} {n} {m} {ls:.6f}n")
                self.add(f"{self.el('C')} {m} 0 {cs:.6f}p")
                self.currents.append((el, p["L"] / k * H[p["lay"]]))
                n = m
        return n


def spectrum(tree, per_ns, toggle):
    c = EmiCkt("_e")
    g, pad = c.node("g"), c.node("pad")
    per = per_ns * (2 if toggle else 1)
    c.add(f"Vg{g} {g} 0 PULSE(0 {{VDD}} 1n {{T_R_D}} {{T_R_D}} {{{per / 2}e-9-T_R_D}} {per}e-9)")
    c.add(f"{c.el('R')} {g} {pad} {{R_DRV_D}}")
    c.add(f"{c.el('C')} {pad} 0 {{CIN_U4}}")
    loads = {("FPC1", n): benches.ssd_load for n in ("13", "14")}
    loads.update({("U26", n): benches.w25_load for n in ("3", "5")})
    benches.build(c, P[tree], pad, loads, benches.RES)
    step = 0.02
    settle, nper = 2, 4
    tstop = (settle + nper) * per
    names = [x[0] for x in c.currents]
    with tempfile.TemporaryDirectory() as tmp:
        vals = []
        for k, v in A["values"].items():
            if isinstance(v, (int, float)):
                vals.append(f".param {k}={v}")
            else:
                m = re.match(r"^([0-9.eE+-]+)([pnumkKMR]?)", v)
                if m:
                    vals.append(f".param {k}={float(m.group(1)) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'K': 1e3, 'M': 1e6, 'R': 1, '': 1}[m.group(2)]}")
        open(os.path.join(tmp, "si-fast.values.inc"), "w").write("\n".join(vals) + "\n")
        dat = os.path.join(tmp, "o.dat")
        lines = [benches.HDR.format(title="emi"), *c.lines, ".options method=gear reltol=2e-3", ".control",
                 f"tran {step}n {tstop}n 0 {step}n", "linearize", "set wr_singlescale", "set width=100000",
                 f"wrdata {dat} " + " ".join(f"i({n})" for n in names), ".endc", ".end"]
        open(os.path.join(tmp, "e.cir"), "w").write("\n".join(lines))
        subprocess.run(["ngspice", "-b", "e.cir"], cwd=tmp, capture_output=True, text=True, timeout=900)
        a = np.loadtxt(dat)
    t = a[:, 0] * 1e9
    keep = t >= settle * per
    t, a = t[keep], a[keep, 1:]
    n = int(round(nper * per / step))
    tu = settle * per + np.arange(n) * step
    I = np.array([np.interp(tu, t, a[:, i]) for i in range(a.shape[1])])
    area = np.array([x[1] for x in c.currents]) * 1e-6
    X = np.fft.rfft(I, axis=1) * 2 / n
    f = np.fft.rfftfreq(n, step * 1e-9)
    M = np.abs((X * area[:, None]).sum(axis=0)) / math.sqrt(2)
    E = 2.63e-14 * f ** 2 * M / 3.0
    return f, 20 * np.log10(np.maximum(E, 1e-12) * 1e6)


LIM = lambda f: 40 if f < 88e6 else 43.5 if f < 216e6 else 46 if f < 960e6 else 54


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    spec = [("SCLK 10 MHz (NAND clock on the shared bus)", "SCLK", 100.0, False), ("MOSI 5 MHz toggle", "MOSI", 100.0, True)]
    txt = ["Radiated estimate at 3 m, worst harmonic 30-1000 MHz, case d (33 ohm, 1 ns), board loops only, all sections in phase:"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6), dpi=110)
    for ax, (title, tree, per, tog) in zip(axs, spec):
        f, d = spectrum(tree, per, tog)
        band = (f >= 30e6) & (f <= 1000e6)
        fb, db = f[band], d[band]
        lim = np.array([LIM(x) for x in fb])
        i = int(np.argmin(lim - db))
        txt.append(f"  {title}: least margin to FCC Class B 3 m {lim[i] - db[i]:.1f} dB at {fb[i] / 1e6:.0f} MHz ({db[i]:.1f} dBuV/m); "
                   f"highest {db.max():.1f} dBuV/m at {fb[np.argmax(db)] / 1e6:.0f} MHz")
        keep = db > -40
        ax.semilogx(fb[keep] / 1e6, db[keep], "o", ms=2.6, color="#2166ac", label="3.1 copper, R 33")
        fx = np.logspace(math.log10(30e6), 9, 300)
        ax.semilogx(fx / 1e6, [LIM(x) for x in fx], color="k", lw=1, label="FCC Class B 3 m")
        ax.set_xlim(30, 1000); ax.set_ylim(-30, 60); ax.set_title(title, fontsize=10); ax.set_xlabel("MHz", fontsize=8)
        ax.set_ylabel("dBuV/m at 3 m", fontsize=8); ax.grid(alpha=0.25); ax.legend(fontsize=8, loc="lower left"); ax.tick_params(labelsize=7)
    fig.suptitle("Board-loop estimate (Ott DM formula, +-10-20 dB); flex and cable common mode not included", fontsize=10)
    plt.tight_layout(pad=1.0)
    plt.savefig(os.path.join(OUT, "emi.png"), bbox_inches="tight")
    open(os.path.join(OUT, "emi.txt"), "w").write("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()

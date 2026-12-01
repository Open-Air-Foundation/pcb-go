"""Sweeps around the assertion benches: drive strength and edge, rail voltage, the display's flex and input, the old
lumped model. Every named value that is assumed is swept here over a plausible range.
  python3 sweep.py paths.json si-fast.json OUTDIR          writes sweep.txt, sweep.json and reflect.png
Uses benches.py to build the same networks as the assertion benches, with values overridden per run."""
import json
import os
import re
import subprocess
import sys
import tempfile

import benches

P = json.load(open(sys.argv[1]))
A = json.load(open(sys.argv[2]))
OUT = sys.argv[3]
SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6, "R": 1.0, "": 1.0}


def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r"^([0-9.eE+-]+)([pnumkKMR]?)", str(v).split()[0])
    return float(m.group(1)) * SI[m.group(2)]


BASE = {k: num(v) for k, v in A["values"].items() if not isinstance(v, str) or re.match(r"^[0-9.]", v)}
LOADS = {("FPC1", n): benches.ssd_load for n in ("11", "12", "13", "14")}
LOADS.update({("U26", n): benches.w25_load for n in ("2", "3", "5")})
LOADS.update({("R39", "2"): benches.pullup, ("R40", "2"): benches.pullup, ("R37", "1"): benches.pad_only, ("R3", "2"): benches.pad_only})
MEAS = re.compile(r"^\s*([a-z_0-9]+)\s*=\s*([-+0-9.eE]+)", re.M)


def ssd_lumped(c, n):
    """The 2026-11-06 model: C_SSD lumped at the FPC1 pad, clamps there, no flex (a T line of ~0 delay stalls ngspice)."""
    e = f"ssd{c.sfx}"
    c.add(f"{c.el('R')} {n} {e} 0.001")
    c.add(f"{c.el('C')} {e} 0 {{C_SSD}}")
    benches.clamp(c, e)
    return e


LOADS_LUMPED = {**LOADS, **{("FPC1", n): ssd_lumped for n in ("11", "12", "13", "14")}}


def run(tree, probes, over, cases="f", wave=False, loads=None):
    vals = dict(BASE, **over)
    lines = benches.single_edge(None, cases, tree, P, loads or LOADS, probes, f"sweep {tree} {over}")
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "si-fast.values.inc"), "w").write("\n".join(f".param {k}={v!r}" for k, v in vals.items()) + "\n")
        if wave:
            i = lines.index(".endc")
            names = [f"v(ssd_{c})" if ("FPC1", "11") in probes or ("FPC1", "12") in probes or ("FPC1", "13") in probes or ("FPC1", "14") in probes
                     else "" for c in cases]
            lines = lines[:i] + [f"wrdata {os.path.join(tmp, 'w.dat')} " + " ".join(n for n in names if n)] + lines[i:]
        open(os.path.join(tmp, "b.cir"), "w").write("\n".join(lines) + "\n")
        r = subprocess.run(["ngspice", "-b", "b.cir"], cwd=tmp, capture_output=True, text=True, timeout=600)
        res = {k: float(v) for k, v in MEAS.findall(r.stdout)}
        w = None
        if wave and os.path.exists(os.path.join(tmp, "w.dat")):
            import numpy as np
            w = np.loadtxt(os.path.join(tmp, "w.dat"))
    return (res, w) if wave else res


def pmap(jobs):
    """Run [(tree, probes, over, loads)] in parallel (ngspice does the work in subprocesses)."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=int(os.environ.get("SI_JOBS", "6"))) as ex:
        return list(ex.map(lambda j: run(j[0], j[1], j[2], loads=j[3] if len(j) > 3 else None), jobs))


def main():
    out = {}
    txt = []
    drive = [("40 mA (PAD_DRIVER 3)", 16.5, 0.5e-9), ("40 mA, 1 ns edge", 16.5, 1e-9), ("20 mA default", 33.0, 1e-9),
             ("20 mA, 2 ns edge", 33.0, 2e-9), ("20 mA, 0.5 ns edge", 33.0, 0.5e-9), ("10 mA (assumed 66 ohm)", 66.0, 2e-9),
             ("10 mA, 1 ns edge", 66.0, 1e-9), ("5 mA (assumed 132 ohm)", 132.0, 2e-9)]
    nets = [("EPD_CS", ("FPC1", "12"), "ssd", "ePaper CS at the SSD1680"), ("EPD_DC", ("FPC1", "11"), "ssd", "ePaper D/C at the SSD1680"),
            ("SCLK", ("FPC1", "13"), "ssd", "ePaper SCLK at the SSD1680 (R63 33R)"), ("MOSI", ("FPC1", "14"), "ssd", "ePaper MOSI at the SSD1680 (R65 33R)"),
            ("NAND_CS", ("U26", "2"), "w25", "NAND CS at the W25N /CS"), ("SCLK", ("U26", "5"), "w25", "NAND SCLK at the W25N (R64 33R)")]
    jobs = [(tree, {pad: lab}, {"R_DRV_F": rd, "T_R_F": tr}) for tree, pad, lab, _ in nets for _, rd, tr in drive]
    res = iter(pmap(jobs))
    txt.append("1. Drive strength and edge. Peak over VDD / lowest level at the receiver, V. Limits: SSD1680 +0.5 / -0.5 "
               "(Table 10-1 p40); W25N +0.4 / -0.6 (Rev C p60)")
    for tree, pad, lab, title in nets:
        txt.append(f"  {title}:")
        for name, rd, tr in drive:
            r = next(res)
            ov, un = r.get(f"ov_{lab}_f", float("nan")), r.get(f"un_{lab}_f", float("nan"))
            out.setdefault("drive", {}).setdefault(title, {})[name] = dict(ov=ov, un=un)
            txt.append(f"    {name:26s} {rd:6.1f} ohm {tr * 1e9:4.1f} ns   {ov:+.3f} / {un:+.3f}")
    # 2. rail voltage
    vs = (3.21, 3.31, 3.46)
    jobs = [("EPD_CS", {("FPC1", "12"): "ssd"}, {"VDD": v, "R_DRV_F": 33.0, "T_R_F": 1e-9}) for v in vs]
    jobs += [("NAND_CS", {("U26", "2"): "w25"}, {"VDD": v}) for v in vs]
    r = pmap(jobs)
    txt.append("\n2. Rail +3.3V at its ends (R-V3-13: 3.21-3.46 V); VDDIO and VCC are the same rail, so the limits move with it")
    for i, v in enumerate(vs):
        txt.append(f"  VDD {v:.2f}: ePaper CS at 20 mA {r[i]['ov_ssd_f']:+.3f} V over VDD; NAND CS at 40 mA {r[3 + i]['ov_w25_f']:+.3f} V")
        out.setdefault("vdd", {})[v] = dict(epd_cs_20mA=r[i]["ov_ssd_f"], nand_cs_40mA=r[3 + i]["ov_w25_f"])
    # 3. the display's flex and input (assumed values)
    grid = [(z0, L, cs) for z0 in (60.0, 100.0, 120.0) for L in (10.0, 30.0, 50.0) for cs in (3e-12, 5e-12, 10e-12)]
    r = pmap([("EPD_CS", {("FPC1", "12"): "ssd"}, {"R_DRV_F": 33.0, "T_R_F": 1e-9, "Z0_FPC": z0, "TD_FPC": L * 5.5e-12, "C_SSD": cs}) for z0, L, cs in grid])
    txt.append("\n3. Display flex tail (Z0, length at 5.5 ps/mm) and SSD1680 input C, all assumed: ePaper CS at 20 mA / 1 ns, peak over VDD at the pin")
    for (z0, L, cs), rr in zip(grid, r):
        out.setdefault("flex", []).append(dict(z0=z0, L=L, c=cs, ov=rr["ov_ssd_f"]))
    for z0 in (60.0, 100.0, 120.0):
        txt.append(f"  Z0 {z0:3.0f}: " + "; ".join(f"{d['L']:.0f} mm {d['c'] * 1e12:.0f} pF {d['ov']:+.2f}" for d in out["flex"] if d["z0"] == z0))
    ovs = [d["ov"] for d in out["flex"]]
    txt.append(f"  range over the grid: {min(ovs):+.2f} to {max(ovs):+.2f} V")
    # 4. the 2026-11 lumped model: 10 pF at the FPC1 pad, no flex
    jobs = []
    for name, rd, tr in drive[:6]:
        jobs += [("EPD_CS", {("FPC1", "12"): "ssd"}, {"R_DRV_F": rd, "T_R_F": tr, "C_SSD": 10e-12}, LOADS_LUMPED),
                 ("EPD_DC", {("FPC1", "11"): "ssd"}, {"R_DRV_F": rd, "T_R_F": tr, "C_SSD": 10e-12}, LOADS_LUMPED),
                 ("SCLK", {("FPC1", "13"): "ssd"}, {"R_DRV_F": rd, "T_R_F": tr, "C_SSD": 10e-12, "R63": 0.001}, LOADS_LUMPED),
                 ("SCLK", {("FPC1", "13"): "ssd"}, {"R_DRV_F": rd, "T_R_F": tr, "C_SSD": 10e-12}, LOADS_LUMPED)]
    r = iter(pmap(jobs))
    txt.append("\n4. The earlier lumped model (R-V3-12: 10 pF at FPC1, no flex), same 3.1 copper, peak over VDD at FPC1, V")
    for name, rd, tr in drive[:6]:
        a, b, c, d = next(r), next(r), next(r), next(r)
        txt.append(f"  {name:26s} CS {a['ov_ssd_f']:+.2f}  D/C {b['ov_ssd_f']:+.2f}  SCLK with R63 = 0 {c['ov_ssd_f']:+.2f}  SCLK with R63 33R {d['ov_ssd_f']:+.2f}")
        out.setdefault("lumped", {})[name] = dict(cs=a["ov_ssd_f"], dc=b["ov_ssd_f"], sclk_r0=c["ov_ssd_f"], sclk_r33=d["ov_ssd_f"])
    # 5. the timing bench at weaker SCLK/MOSI drive (if firmware lowered IO23/IO25 too)
    def run_lines(lines, over):
        vals = dict(BASE, **over)
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "si-fast.values.inc"), "w").write("\n".join(f".param {k}={v!r}" for k, v in vals.items()) + "\n")
            open(os.path.join(tmp, "b.cir"), "w").write("\n".join(lines) + "\n")
            p = subprocess.run(["ngspice", "-b", "b.cir"], cwd=tmp, capture_output=True, text=True, timeout=900)
            return {k: float(v) for k, v in MEAS.findall(p.stdout)}
    tl = benches.timing(P, LOADS)
    from concurrent.futures import ThreadPoolExecutor
    cases = [(33.0, 2e-9), (66.0, 2e-9), (132.0, 2e-9), (132.0, 4e-9)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        r = list(ex.map(lambda c: run_lines(tl, {"R_DRV_D": c[0], "T_R_S": c[1]}), cases))
    txt.append("\n5. Timing bench with SCLK and MOSI at weaker drive: W25N CLK 10-90 % (<= 5 ns, p63), SSD1680 tSCL min and tSIHLD at 4 MHz")
    for (rd, tr), rr in zip(cases, r):
        txt.append(f"  {rd:5.1f} ohm {tr * 1e9:.0f} ns: W25N 10-90 {rr.get('t1090_w25', float('nan')) * 1e9:.2f} ns, slew {rr.get('slew_w25', float('nan')) / 1e9:.2f} V/ns; "
                   f"tSCL min {rr.get('tscl_min', float('nan')) * 1e9:.1f} ns, tSIHLD {rr.get('tsihld', float('nan')) * 1e9:.1f} ns")
        out.setdefault("timing_drive", {})[f"{rd}/{tr}"] = rr
    json.dump(out, open(os.path.join(OUT, "sweep.json"), "w"), indent=1, default=str)
    open(os.path.join(OUT, "sweep.txt"), "w").write("\n".join(txt) + "\n")
    print("\n".join(txt), flush=True)
    plot()


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.8), dpi=110)
    cases = [("EPD_CS", ("FPC1", "12"), "ePaper CS at the SSD1680 (no series R)"), ("EPD_DC", ("FPC1", "11"), "ePaper D/C at the SSD1680 (no series R)"),
             ("SCLK", ("FPC1", "13"), "ePaper SCLK at the SSD1680 (R63 33R)")]
    for ax, (tree, pad, title) in zip(axs, cases):
        for (name, rd, tr), col in zip(((("40 mA", 16.5, 0.5e-9)), ("20 mA default", 33.0, 1e-9), ("10 mA", 66.0, 2e-9)), ("#d73027", "#fc8d59", "#2166ac")):
            r, w = run(tree, {pad: "ssd"}, {"R_DRV_F": rd, "T_R_F": tr}, wave=True)
            if w is not None:
                ax.plot(w[:, 0] * 1e9, w[:, 1], color=col, lw=1.3, label=f"{name}, {rd:g} ohm, {tr * 1e9:g} ns")
        v = BASE["VDD"]
        ax.axhline(v + 0.5, color="#d73027", lw=0.7, ls=":")
        ax.axhline(-0.5, color="#d73027", lw=0.7, ls=":")
        ax.axhline(0.8 * v, color="#888", lw=0.5, ls="--")
        ax.axhline(0.2 * v, color="#888", lw=0.5, ls="--")
        ax.set_xlim(0, 60); ax.set_ylim(-1.2, 4.6); ax.set_title(title, fontsize=10); ax.set_xlabel("ns", fontsize=8); ax.set_ylabel("V", fontsize=8)
        ax.tick_params(labelsize=7); ax.legend(fontsize=7, loc="center right")
    fig.suptitle("Edges at the SSD1680 pin, 3.1 copper + assumed flex (30 mm, 100 ohm) + 5 pF input with clamps. Dotted: VDDIO + 0.5 V and -0.5 V "
                 "(Table 10-1 p40); dashed: VIH / VIL", fontsize=9)
    plt.tight_layout(pad=1.0)
    plt.savefig(os.path.join(OUT, "reflect.png"), bbox_inches="tight")


if __name__ == "__main__":
    main()

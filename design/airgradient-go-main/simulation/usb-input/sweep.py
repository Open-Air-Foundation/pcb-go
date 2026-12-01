"""Sweep the assumed figures of the three benches and draw their waveforms.

usage: python3 sweep.py            (run from anywhere; needs ngspice on PATH or at /opt/homebrew/bin/ngspice,
                                    and usb-input.values.inc, which assert_check.py writes beside the benches)
writes: hotplug_sweep.txt, pmid_sweep.txt, hotplug.png, pmid_switchon.png beside this file

Each case copies a bench and the values include into a temporary folder, overrides some .param lines and runs
ngspice in batch mode. The assumed figures and their ranges are those named in usb-input.json ("assumed").
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
NGSPICE = shutil.which("ngspice") or "/opt/homebrew/bin/ngspice"
INC = "usb-input.values.inc"
MEAS = re.compile(r"^\s*([a-z_0-9]+)\s*=\s*([-+0-9.eE]+)", re.M)


def run(bench: str, over: dict | None = None, extra: str = "", probes: str = "") -> tuple[dict, np.ndarray | None]:
    """Run one bench with .param overrides; extra netlist lines go before .end; probes are saved with wrdata."""
    base = (HERE / INC).read_text()
    for k, v in (over or {}).items():
        base, n = re.subn(rf"^\.param {re.escape(k)}=.*$", f".param {k}={v}", base, flags=re.M)
        if n != 1:
            raise KeyError(k)
    text = (HERE / bench).read_text()
    if probes:
        extra += f"\n.control\nrun\nwrdata wave.txt {probes}\n.endc\n"
    text = text.replace("\n.end", "\n" + extra + "\n.end") if extra else text
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / INC).write_text(base)
        (t / bench).write_text(text)
        out = subprocess.run([NGSPICE, "-b", bench], cwd=t, capture_output=True, text=True, timeout=600)
        meas = {k: float(v) for k, v in MEAS.findall(out.stdout + out.stderr)}
        wave = np.loadtxt(t / "wave.txt") if probes and (t / "wave.txt").exists() else None
    return meas, wave


def fmt(meas: dict, keys: list[str], scale: dict) -> str:
    cells = []
    for k in keys:
        v = meas.get(k)
        cells.append(f"{v * scale.get(k, 1):9.3f}" if v is not None else f"{'—':>9s}")
    return " ".join(cells)


def hotplug() -> None:
    keys = ["v_vbus_pk", "v_pmid_pk", "v_5v_pk", "i_in_pk", "c_eq"]
    scale = {"c_eq": 1e6}
    lines = ["VBUS hot-plug (hotplug.cir), GO main 3.1 35a7ebf. Limits: VBUS and PMID 26 V (SLUSEG4C p7); +5V 5.5 V",
             "(SPS30 v2.0 Table 3 p3); c_eq = charge in 2 ms / V_src, 10 uF (USB 2.0 7.2.4.1). Assumed figures in usb-input.json.",
             "", f"{'case':58s} {'VBUS pk':>9s} {'PMID pk':>9s} {'+5V pk':>9s} {'I_in pk':>9s} {'c_eq uF':>9s}"]
    worst = None
    for v in (5.25, 5.5):
        for lc in ("0.5u", "1.0u", "1.5u"):
            for rc in ("0.05", "0.15", "0.4"):
                m, _ = run("hotplug.cir", {"V_src": v, "L_cable": lc, "R_cable": rc})
                lines.append(f"{f'V_src {v} V, L_cable {lc}H, R_cable {rc} ohm':58s} {fmt(m, keys, scale)}")
                if worst is None or m["v_vbus_pk"] > worst[1]["v_vbus_pk"]:
                    worst = ({"V_src": v, "L_cable": lc, "R_cable": rc}, m)
    w = worst[0]
    lines += ["", f"around the corner that rings most ({w}):"]
    cases = [
        ("F1 at 13 mOhm (R-V3-50 maximum)", {"R_F1": "13m"}),
        ("all DC-bias factors x 0.7", {"k_C12": 0.35, "k_C6": 0.315, "k_C30": 0.49, "k_C20": 0.385, "k_C47": 0.49}),
        ("all DC-bias factors x 1.3", {"k_C12": 0.65, "k_C6": 0.585, "k_C30": 0.91, "k_C20": 0.715, "k_C47": 0.91}),
        ("Q1 Cgs 0.5n Cgd 0.5n Vth -0.5 (gate coupled to drain)", {"CGS_Q1": "0.5n", "CGD_Q1": "0.5n", "VTO_Q1": -0.5}),
        ("Q1 Cgs 2n Cgd 0.1n Vth -1.2", {"CGS_Q1": "2n", "CGD_Q1": "0.1n", "VTO_Q1": -1.2}),
        ("Q1 Cgs 0.5n Cgd 1n Vth -0.5", {"CGS_Q1": "0.5n", "CGD_Q1": "1n", "VTO_Q1": -0.5}),
        ("SPS30 C_sps 1 uF", {"C_sps": "1u"}),
        ("SPS30 C_sps 22 uF", {"C_sps": "22u"}),
        ("contact closure 1 us", {"t_edge": "1u"}),
        ("fix trial: +22 nF Q1 gate-drain, R16 100K", {"__cfix": "22n", "R16": "100K"}),
        ("fix trial: +4.7 nF Q1 gate-drain, R16 100K", {"__cfix": "4.7n", "R16": "100K"}),
        ("fix trial: C20 4.7 uF", {"C20": "4.7u"}),
        ("fix trial: C20 4.7 uF, C_sps 1 uF", {"C20": "4.7u", "C_sps": "1u"}),
    ]
    for name, over in cases:
        over = dict(over)
        cfix = over.pop("__cfix", None)
        m, _ = run("hotplug.cir", {**w, **over}, extra=f"Cfix ng n5q {cfix}" if cfix else "")
        lines.append(f"{name:58s} {fmt(m, keys, scale)}")
    (HERE / "hotplug_sweep.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    m, wave = run("hotplug.cir", w, probes="v(vbus) v(pmid) v(p5v) i(Vin) v(ng)")
    m2, wave2 = run("hotplug.cir", {**w, "CGS_Q1": "0.5n", "CGD_Q1": "1n", "VTO_Q1": -0.5}, probes="v(vbus) v(pmid) v(p5v) i(Vin) v(ng)")
    fig, axs = plt.subplots(2, 1, figsize=(9, 7), dpi=110, sharex=True, constrained_layout=True)
    for wv, ls, tag in ((wave, "-", "Q1 nominal"), (wave2, "--", "Q1 Cgd 1 nF, Vth -0.5 V")):
        t = wv[:, 0] * 1e6
        axs[0].plot(t, wv[:, 1], ls, color="C0", label=f"VBUS at U5.18 ({tag})")
        axs[0].plot(t, wv[:, 3], ls, color="C1", label=f"PMID ({tag})")
        axs[0].plot(t, wv[:, 5], ls, color="C2", label=f"+5V at CN1 ({tag})")
        axs[1].plot(t, wv[:, 7], ls, color="C3", label=f"cable current ({tag})")
    axs[0].axhline(5.5, color="k", lw=0.6, ls=":")
    axs[0].text(2, 5.6, "SPS30 VDD abs max 5.5 V", fontsize=8)
    axs[0].set_ylabel("V"); axs[1].set_ylabel("A"); axs[1].set_xlabel("time after contact, us")
    axs[0].set_xlim(0, 150)
    axs[0].legend(fontsize=7, ncol=2); axs[1].legend(fontsize=7)
    axs[0].set_title(f"VBUS hot-plug, {w['V_src']} V source, cable {w['L_cable']}H / {w['R_cable']} ohm, F1 2 mOhm", fontsize=10)
    fig.savefig(HERE / "hotplug.png")


def pmid() -> None:
    lines = ["PMID switch-on: PMID_GD high, Q2 on, Q1 connects C20 + C47 + SPS30 (0 V) to PMID. GO main 3.1 35a7ebf.",
             "OTG (pmid_otg.cir): limit PMID >= 3.4 V (VOTG_UVP, SLUSEG4C p14). USB in (pmid_usb.cir): limits VBUS current",
             "<= 2.28 A (ILIM over 0.9 V, p23/p35) and VBUS >= 3.75 V (VPOORSRC max, p9). t_5v_ok: +5V reaches 4.5 V (us).", ""]
    keys = ["v_pmid_min", "i_q1_pk", "t_5v_ok"]
    scale = {"t_5v_ok": 1e6}
    lines.append(f"OTG boost  {'case':52s} {'PMID min':>9s} {'I_Q1 pk':>9s} {'t_5v_ok':>9s}")
    q1 = [("Q1 nominal (Cgs 1n, Cgd 0.25n, Vth -0.8)", {}),
          ("Q1 Cgd 0.1n", {"CGD_Q1": "0.1n"}), ("Q1 Cgd 1n", {"CGD_Q1": "1n"}),
          ("Q1 Cgs 2n Cgd 0.5n Vth -1.2", {"CGS_Q1": "2n", "CGD_Q1": "0.5n", "VTO_Q1": -1.2})]
    cases = [("boost crossover 20 kHz, " + n, o) for n, o in q1]
    cases += [("boost crossover 10 kHz", {"f_otg_loop": "10k"}), ("boost crossover 50 kHz", {"f_otg_loop": "50k"}),
              ("SPS30 C_sps 1 uF", {"C_sps": "1u"}), ("SPS30 C_sps 22 uF", {"C_sps": "22u"}),
              ("k_C6 x 1.3, k_C20 x 0.7 (most favourable)", {"k_C6": 0.585, "k_C20": 0.385}),
              ("fix trial: +22 nF gate-drain on Q1", {"__cfix": "22n"}),
              ("fix trial: +22 nF gate-drain on Q1, R16 100K", {"__cfix": "22n", "R16": "100K"}),
              ("fix trial: C20 4.7 uF", {"C20": "4.7u"}),
              ("fix trial: C20 4.7 uF, C_sps 1 uF", {"C20": "4.7u", "C_sps": "1u"}),
              ("fix trial: C20 not fitted (C47 only), C_sps 1 uF", {"C20": "1p", "C_sps": "1u"})]
    for name, over in cases:
        over = dict(over)
        cfix = over.pop("__cfix", None)
        extra = f"Cfix ng n5q {cfix} IC={{V_otg}}" if cfix else ""
        m, _ = run("pmid_otg.cir", over, extra=extra)
        lines.append(f"           {name:52s} {fmt(m, keys, scale)}")
    lines.append("")
    keys = ["i_vbus_pk", "v_vbus_min", "v_pmid_min", "i_q1_pk", "t_5v_ok"]
    lines.append(f"USB in     {'case':52s} {'I_VBUS pk':>9s} {'VBUS min':>9s} {'PMID min':>9s} {'I_Q1 pk':>9s} {'t_5v_ok':>9s}")
    cases = [("source 4.75 V, cable 1 uH / 0.1 ohm, buck 0.5 A, Q1 nominal", {})]
    cases += [(f"  source {v} V", {"V_usb_min": v}) for v in (5.0, 5.25)]
    cases += [(f"  cable {lc}H / {rc} ohm", {"L_cable_fwd": lc, "R_cable_fwd": rc}) for lc, rc in (("0.5u", "0.05"), ("1.5u", "0.3"))]
    cases += [(f"  buck {i} A", {"I_conv": i}) for i in (0, 2.27)]
    cases += [("  " + n, o) for n, o in q1[1:]]
    cases += [("  SPS30 C_sps 1 uF", {"C_sps": "1u"}),
              ("  fix trial: +22 nF gate-drain on Q1, R16 100K", {"__cfix": "22n", "R16": "100K"}),
              ("  fix trial: C20 4.7 uF", {"C20": "4.7u"}),
              ("  fix trial: C20 4.7 uF, C_sps 1 uF", {"C20": "4.7u", "C_sps": "1u"}),
              ("  fix trial: C20 not fitted (C47 only), C_sps 1 uF", {"C20": "1p", "C_sps": "1u"})]
    for name, over in cases:
        over = dict(over)
        cfix = over.pop("__cfix", None)
        extra = f"Cfix ng n5q {cfix}" if cfix else ""
        m, _ = run("pmid_usb.cir", over, extra=extra)
        lines.append(f"           {name:52s} {fmt(m, keys, {'t_5v_ok': 1e6})}")
    (HERE / "pmid_sweep.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    _, wo = run("pmid_otg.cir", probes="v(pmid) v(p5v) i(Vq1)")
    _, wf = run("pmid_otg.cir", {"R16": "100K"}, extra="Cfix ng n5q 22n IC={V_otg}", probes="v(pmid) v(p5v) i(Vq1)")
    _, wu = run("pmid_usb.cir", probes="v(vbus) v(p5v) i(Vin) i(Vq1)")
    fig, axs = plt.subplots(2, 2, figsize=(12, 7), dpi=110, constrained_layout=True)
    t = (wo[:, 0] - 100e-6) * 1e6
    axs[0, 0].plot(t, wo[:, 1], label="PMID, as built"); axs[0, 0].plot(t, wo[:, 3], label="+5V, as built")
    tf = (wf[:, 0] - 100e-6) * 1e6
    axs[0, 0].plot(tf, wf[:, 1], "--", label="PMID, trial +22 nF G-D, R16 100K"); axs[0, 0].plot(tf, wf[:, 3], "--", label="+5V, trial +22 nF G-D, R16 100K")
    axs[0, 0].axhline(3.4, color="k", lw=0.6, ls=":"); axs[0, 0].text(5, 3.5, "VOTG_UVP 3.4 V", fontsize=8)
    axs[0, 0].set_xlim(-50, 3500); axs[0, 0].set_ylabel("V"); axs[0, 0].legend(fontsize=7)
    axs[0, 0].set_title("battery, boost OTG: Q2 on at t = 0", fontsize=10)
    axs[1, 0].plot(t, wo[:, 5], label="Q1 current, as built"); axs[1, 0].plot(tf, wf[:, 5], "--", label="Q1 current, trial +22 nF G-D, R16 100K")
    axs[1, 0].set_xlim(-50, 3500); axs[1, 0].set_ylabel("A"); axs[1, 0].set_xlabel("us"); axs[1, 0].legend(fontsize=7)
    tu = (wu[:, 0] - 3e-3) * 1e6
    axs[0, 1].plot(tu, wu[:, 1], label="VBUS at U5.18"); axs[0, 1].plot(tu, wu[:, 3], label="+5V")
    axs[0, 1].axhline(3.75, color="k", lw=0.6, ls=":"); axs[0, 1].text(5, 3.85, "VPOORSRC max 3.75 V", fontsize=8)
    axs[0, 1].set_xlim(-20, 300); axs[0, 1].set_ylabel("V"); axs[0, 1].legend(fontsize=7)
    axs[0, 1].set_title("USB in (4.75 V, 1 uH / 0.1 ohm): Q2 on at t = 0", fontsize=10)
    axs[1, 1].plot(tu, wu[:, 5], label="cable (VBUS) current"); axs[1, 1].plot(tu, wu[:, 7], label="Q1 current")
    axs[1, 1].axhline(2.28, color="k", lw=0.6, ls=":"); axs[1, 1].text(150, 2.4, "ILIM 0.9 V: 2.28 A", fontsize=8)
    axs[1, 1].set_xlim(-20, 300); axs[1, 1].set_ylabel("A"); axs[1, 1].set_xlabel("us"); axs[1, 1].legend(fontsize=7)
    fig.savefig(HERE / "pmid_switchon.png")


if __name__ == "__main__":
    if not (HERE / INC).exists():
        sys.exit(f"{INC} missing: run assert_check.py on usb-input.json first")
    hotplug()
    pmid()

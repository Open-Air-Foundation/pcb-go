"""pdn_tx.cir and pdn_zu4.cir over the assumed values; the base case waveform as a figure.

usage: python3 pdn_sweep.py          (writes pdn_sweep.txt and pdn_tx.png)

Each row changes some values of pdn-3v3.json and nothing else. Rows that change k_vin or k_fit refit U8's output
(pdn_fit.py) first, in the model the row names. Limits as in pdn-3v3.json: U4 >= 3.0 V (MINI-1 Table 6-2), S12 >= 3.05 V
(PSP15871 p5), U8 VIN >= 1.3 V (SLVSEU9D p5), U19 <= 2.5 A (SLVSG04 p4), Pack+ (= VDD_BAK in dropout) >= 1.8 V
(TAU1113 p8), U8's output current over its Figure 10-2 capability <= 1, |Z| at U4 <= 0.70 ohm.
The U4 and S12 columns come from an ideal source behind U8's fitted impedance: they do not fall when Iout/cap passes 1.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import pdn_fit
import pdn_ng

HERE = Path(__file__).resolve().parent
TYPICAL = {"R_F2": 0.0075, "R_Q6": 0.0185, "R_Q3": 0.0245, "R_BATFET": 0.015, "R_U19": 0.040, "eta": 0.90}
CAPS_LO = {"k_22u_out": 0.45, "k_22u_0402": 0.25, "k_10u": 0.50, "k_4u7": 0.35, "k_1u": 0.75, "k_22u_in": 0.50}
CAPS_HI = {"k_22u_out": 0.70, "k_22u_0402": 0.50, "k_10u": 0.70, "k_4u7": 0.55, "k_1u": 0.90, "k_22u_in": 0.80, "C_tol": 1.0}
CASES = [
    ("base: assertion bench (model B fitted x k_vin, worst series, UVP low corner)", {}, None),
    ("model A (series Rr+Lr) fitted x k_vin", {}, ("A", None)),
    ("model B fitted to the figure alone (k_vin 1.0)", {"k_vin": 1.0}, ("B", None)),
    ("model B, k_vin 1.30 (dip grows faster below VI 2.5 V)", {"k_vin": 1.30}, ("B", None)),
    ("figure's capacitor at 13 uF (k_fit 0.6), refitted", {"k_fit": 0.6}, ("B", None)),
    ("capacitor bias factors low", CAPS_LO, None),
    ("capacitor bias factors high, no -20 %", CAPS_HI, None),
    ("cell resistance 0.10 ohm (end of discharge, assumed)", {"R_cell": 0.10}, None),
    ("cell resistance 0.15 ohm, cold (assumed)", {"R_cell": 0.15}, None),
    ("R32 shorted (0 ohm)", {"R32": 1e-4}, None),
    ("cell resistance 0.15 ohm, R32 shorted (0 ohm)", {"R_cell": 0.15, "R32": 1e-4}, None),
    ("hardware UVP at 2.340 V (OVP setting 4.275 V, SLUSBV9D Table 1)", {"V_UVP": 2.340}, None),
    ("firmware UV default 2.80 V, series worst, cell 0.15 ohm", {"V_UVP": 2.80, "tol_UVP": 0.0, "R_cell": 0.15}, None),
    ("cell lead inductance 200 nH", {"L_cell": 200e-9}, None),
    ("series parts typical, eta 0.90", TYPICAL, None),
    ("firmware UV default 2.80 V, series typical", {**TYPICAL, "V_UVP": 2.80, "tol_UVP": 0.0}, None),
    ("TX step from RX (110 mA, Table 6-5) instead of modem-sleep", {"I_U4_pre": 0.110}, None),
    ("buzzer off", {"I_buz": 0.0}, None),
    ("buzzer 0.198 A peak (analog-discretes nominal)", {"I_buz": 0.198}, None),
    ("buzzer 0.132 A peak (R-V3-13's budget)", {"I_buz": 0.132}, None),
    ("SPS30 off (charger OTG off below 2.7-2.9 V by default)", {"P_sps": 0.0}, None),
    ("plane and via inductance U8 to U4 5 nH, every ESL x 2", {"L_33_u8_u4": 5e-9, "ESL_0805": 2e-9, "ESL_0603": 1.6e-9, "ESL_0402": 1.2e-9}, None),
    ("everything adverse: caps low, R_cell 0.15, k_vin 1.30", {**CAPS_LO, "R_cell": 0.15, "k_vin": 1.30}, ("B", None)),
]


def refit(model: str, ov: dict) -> dict:
    vals = pdn_ng.values()
    vals.update(ov)
    c_eff = vals["C_fit"] * vals["k_fit"]
    target = pdn_fit.DIP_FIG * vals["k_vin"]
    old = pdn_ng.values
    pdn_ng.values = lambda path=None: {**old(), **ov}          # the fit bench sees k_fit of this row
    try:
        lr, rd = pdn_fit.fit(target, model == "B", c_eff)
    finally:
        pdn_ng.values = old
    return {"Lr": lr, "Rd": rd}


def main() -> int:
    lines = [f"{'case':78s} {'U4 min':>7s} {'S12 min':>7s} {'U4 dip':>6s} {'VIN min':>7s} {'Iin pk':>6s} {'Pack+':>6s} {'Iout/cap':>8s} {'|Z|pk':>6s} {'at':>7s}",
             f"{'(limits)':78s} {'>=3.00':>7s} {'>=3.05':>7s} {'mV':>6s} {'>=1.30':>7s} {'<=2.5':>6s} {'>=1.8':>6s} {'<=1':>8s} {'<=0.70':>6s} {'kHz':>7s}"]
    for name, ov, fit in CASES:
        ov = dict(ov)
        if fit:
            ov.update(refit(fit[0], ov))
        t = pdn_ng.run("pdn_tx.cir", ov)
        z = pdn_ng.run("pdn_zu4.cir", ov)
        lines.append(f"{name:78s} {t['v_u4_min']:7.3f} {t['v_s12_min']:7.3f} {t['dip_u4'] * 1e3:6.1f} {t['vin_min']:7.3f} "
                     f"{t['iin_max']:6.2f} {t['v_pack_min']:6.3f} {t['cap_ratio_max']:8.3f} {z['z_pk_u4']:6.3f} {z['f_pk_u4'] / 1e3:7.1f}")
        print(lines[-1])
    (HERE / "pdn_sweep.txt").write_text("\n".join(lines) + "\n")

    # base-case waveforms
    import subprocess, tempfile
    vals = pdn_ng.values()
    text = (HERE / "pdn_tx.cir").read_text().replace(".end\n", ".control\nrun\nwrdata wave.txt v(u4d) v(u16d) v(vin) i(Vsin) v(ct) v(u8o)\n.endc\n.end\n")
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "pdn-3v3.values.inc").write_text("\n".join(f".param {k}={v!r}" for k, v in vals.items()) + "\n")
        Path(tmp, "b.cir").write_text(text)
        subprocess.run([pdn_ng.NGSPICE, "-b", "b.cir"], cwd=tmp, capture_output=True, text=True, timeout=300)
        a = np.loadtxt(Path(tmp, "wave.txt"))
    t = a[:, 0] * 1e6
    keep = t > 60
    fig, ax = plt.subplots(3, 1, figsize=(8, 7.5), sharex=True)
    ax[0].plot(t[keep], a[keep, 1], label="U4 pad 3 to U4 GND")
    ax[0].plot(t[keep], a[keep, 3], label="U16 (S12) VBB to U16 GND")
    ax[0].plot(t[keep], a[keep, 11], ":", label="U8 VOUT")
    ax[0].axhline(3.0, color="r", lw=0.8)
    ax[0].axhline(3.05, color="m", lw=0.8)
    ax[0].set_ylabel("V")
    ax[0].legend(fontsize=8)
    ax[0].set_title("+3.3V: TX burst 27 -> 426 mA, S12 +20 mA, buzzer 0.25 A at 2.7 kHz from t = 100 us; cell at the UVP low corner", fontsize=9)
    ax[1].plot(t[keep], a[keep, 5], label="U8 VIN")
    ax[1].plot(t[keep], a[keep, 9], label="cell terminal")
    ax[1].axhline(1.3, color="r", lw=0.8)
    ax[1].set_ylabel("V")
    ax[1].legend(fontsize=8)
    ax[2].plot(t[keep], a[keep, 7], label="U8 input current (through U19, R32)")
    ax[2].set_ylabel("A")
    ax[2].set_xlabel("time (us)")
    ax[2].legend(fontsize=8)
    for x in ax:
        x.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(HERE / "pdn_tx.png", dpi=110)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

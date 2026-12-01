"""CO read-out (U11 ES1-CO-100-01, U22 LMP91002, U23 ADS1115), NOT FITTED on 3.1: every result is for when it is fitted.

Port of the 2026-11-10 afe_sim.py (v3-reroute, AFE on +3.3V) to revision 3.1: the block runs on VDD_BAK, U9 TPS7A0228
2.8 V +-1.5 % (R-V3-49; SBVS277C p1), with the zero divider R72/R73 and the AIN1 filter R71/C80 (R-V3-24), MENB tied to
GND (R-V3-54). Four parts:
1. Noise at VOUT, 0.1-10 Hz, from the LMP91002's input noise (3.4 uVpp, the figure the 2026-11-10 script took from
   SNIS163B; that datasheet is not on file, so the result is not a checked value), swept over the sensor's
   double-layer capacitance (not in the ES1 datasheet).
2. ngspice transient: a 10 ppm step, then a dip on Pack+ that U9 passes with its PSRR, read as AIN1 - AIN3 the way the
   ADS1115 reads it (MUX 010b, one conversion averages 125 ms at 8 SPS).
3. I2C: what the two parts add to SDA/SCL when fitted.
4. Leakage into the working electrode from the nearest copper (co_we_clearance.json, from the 3.1 board).
Writes afe_sim.json and afe_sim.png. usage: python3 afe_sim.py
"""
import json
import math
import subprocess
import tempfile
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
TRAPZ = getattr(np, "trapezoid", None) or np.trapz      # numpy 1.x and 2.x
VDD = 2.8                                       # VDD_BAK, U9 TPS7A0228 (R-V3-49)
RF, CF, RLOAD = 120e3, 0.1e-6, 10.0 + 100.0     # TIA 120k (R-V3-17), C77 0.1 uF, internal 10 ohm + R69 100R
S_TYP, S_MIN = 30e-9, 15e-9                     # A/ppm at 20 C, ES1 V1.4 PDF p2 (30 +- 15)
K_COLD = 7.7 / 17.5                             # ES1 V1.4 PDF p4 curve: 7.7 nA/ppm at -10 C against 17.5 at 20 C
LSB = 62.5e-6                                   # ADS1115 at +-2.048 V (R-V3-17)
R71, C80, R72, R73, C81 = 1e3, 1e-6, 120e3, 30e3, 47e-9
ZMIS = 0.017                                    # U22's 20 % zero against R72/R73: +-11 mV of 0.66 V (R-V3-24), as a ratio
out = {"label": "CO read-out not fitted on revision 3.1: all results are for when it is fitted"}

# 1. Noise: en between RE and WE appears across RLOAD + sensor; VOUT sees it times |1 + Zf/Zin|.
EN_PP = 3.4e-6                                  # 0.1-10 Hz (2026-11-10 afe_sim.py, SNIS163B: not on file)
f = np.logspace(-1, 1, 4000)
K = (EN_PP / 6.6) ** 2 / math.log(100)          # taken as all 1/f: en^2 = K/f
w = 2 * math.pi * f
zf = RF / (1 + 1j * w * RF * CF)
noise = []
for cdl in (10e-6, 100e-6, 1e-3, 10e-3):
    for rs in (10.0, 100.0):
        zin = RLOAD + rs + 1 / (1j * w * cdl)
        h = np.abs(1 + zf / zin)
        vrms = math.sqrt(TRAPZ(K / f * h ** 2, f))
        noise.append(dict(c_sensor_uF=cdl * 1e6, r_sensor=rs, gain_1Hz=float(np.interp(1, f, h)), vout_uVpp=vrms * 6.6e6,
                          ppm_pp_typ=vrms * 6.6 / RF / S_TYP, ppm_pp_min=vrms * 6.6 / RF / S_MIN,
                          ppm_pp_min_cold=vrms * 6.6 / RF / (S_MIN * K_COLD)))
johnson = math.sqrt(4 * 1.38e-23 * 300 * RF * 1.57 / (2 * math.pi * RF * CF))
out["noise"] = dict(sweep=noise, rf_johnson_uVrms=johnson * 1e6, adc_lsb_uV=LSB * 1e6,
                    adc_ppm_typ=LSB / RF / S_TYP, adc_ppm_min=LSB / RF / S_MIN, adc_ppm_min_cold=LSB / RF / (S_MIN * K_COLD))
print("1. VOUT noise 0.1-10 Hz from the LMP91002 (3.4 uVpp at the sensor; SNIS163B not on file), by sensor capacitance:")
for n in noise:
    print(f"  C {n['c_sensor_uF']:7.0f} uF, R {n['r_sensor']:4.0f} ohm: gain at 1 Hz {n['gain_1Hz']:6.0f}, VOUT {n['vout_uVpp']:7.0f} uVpp"
          f" = {n['ppm_pp_typ']:.2f} ppm pp at 30 nA/ppm, {n['ppm_pp_min']:.2f} at 15, {n['ppm_pp_min_cold']:.2f} at 15 and -10 C")
print(f"  RF Johnson {johnson * 1e6:.2f} uVrms; one LSB {LSB * 1e6:.1f} uV = {out['noise']['adc_ppm_typ']:.3f} ppm (typ),"
      f" {out['noise']['adc_ppm_min']:.3f} (min), {out['noise']['adc_ppm_min_cold']:.3f} (min, -10 C)")

# 2. ngspice: 10 ppm step at 20 ms; Pack+ dip for 2 ms at 200 ms, passed by U9 with PSRR_dB.
def transient(pack_dip, psrr_db):
    a = pack_dip * 10 ** (-psrr_db / 20)        # dip that reaches VDD_BAK
    deck = f"""* CO AFE behavioural, VDD_BAK from U9
Vdd vdd 0 PWL(0 {VDD} 200m {VDD} 200.02m {VDD - a} 202m {VDD - a} 202.05m {VDD})
* U22: internal zero 0.2 x VDD x (1 + ZMIS) (VREF tied to VDD), TIA as a single-pole amplifier, GBW 100 kHz (assumed)
Ezero zero 0 vdd 0 {0.2 * (1 + ZMIS)}
Eamp x 0 zero inv 1e5
Rp x y 1k
Cp y 0 159u
Eout vout 0 y 0 1
Rf vout inv {RF}
Cf vout inv {CF}
Rl inv we {RLOAD}
* sensor: WE-RE double layer 100 uF + 10 ohm, RE held at the zero by A1 (ideal)
Rs we s1 10
Cdl s1 re 100u
Vre re zero 0
Igas inv_src 0 PWL(0 0 20m 0 20.1m 300n)
Vsrc inv_src we 0
* AIN1 = VOUT through R71/C80; AIN3 = 0.2 x VDD through R72/R73 with C81 (R-V3-24)
R71 vout ain1 {R71}
C80 ain1 0 {C80}
R72 vdd ain3 {R72}
R73 ain3 0 {R73}
C81 ain3 0 {C81}
.tran 50u 400m
.control
run
wrdata {{OUT}} v(ain1) v(ain3) v(vdd) v(vout)
.endc
.end
"""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "a.cir").write_text(deck.replace("{OUT}", f"{tmp}/o.txt"))
        subprocess.run(["ngspice", "-b", f"{tmp}/a.cir"], check=True, capture_output=True)
        d = np.loadtxt(f"{tmp}/o.txt")
    t, ain1, ain3, vdd, vout = d[:, 0], d[:, 1], d[:, 3], d[:, 5], d[:, 7]
    return dict(pack_dip_mV=pack_dip * 1e3, psrr_dB=psrr_db, vdd_dip_mV=a * 1e3), (t, ain1, ain3, vdd, vout)


def effect(r, wv, base):
    """What the dip adds to AIN1 - AIN3: this run less the run without a dip, on this run's time grid."""
    t, ain1, ain3, vdd, vout = wv
    tb, a1b, a3b = base[0], base[1], base[2]
    diff = ain1 - ain3
    extra = diff - np.interp(t, tb, a1b - a3b)
    i0, i1 = np.searchsorted(t, 0.019), np.searchsorted(t, 0.19)
    step = diff[i1] - diff[i0]
    t90 = t[np.argmax(diff - diff[i0] >= 0.9 * step)] - 0.020
    k = (t >= 0.1995) & (t <= 0.215)
    kc = (t >= 0.199) & (t <= 0.324)            # one 8 SPS conversion (125 ms) containing the dip
    peak = float(np.max(np.abs(extra[k])))
    avg = float(TRAPZ(extra[kc], t[kc]) / 0.125)
    r.update(step_mV=step * 1e3, t90_ms=t90 * 1e3, diff_peak_uV=peak * 1e6, diff_avg_uV=avg * 1e6,
             avg_ppm_min=abs(avg) / RF / (S_MIN * K_COLD), peak_ppm_min=peak / RF / (S_MIN * K_COLD), zero_V=float(ain3[i0]), vout_V=float(vout[i0]))
    return r


_, base = transient(0.0, 55.0)
runs, wave = [], None
for dip in (0.02, 0.06, 0.15):                  # Pack+ dip during a Wi-Fi TX burst: ASSUMED range (cell + series parts)
    for psrr in (30.0, 55.0):                   # 55 dB at 1 kHz (SBVS277C p6, R-V3-49); 30 dB: ASSUMED for the burst edges
        r, wv = transient(dip, psrr)
        runs.append(effect(r, wv, base))
        if dip == 0.15 and psrr == 30.0:
            wave = wv
out["transient"] = runs
out["transient_worst_peak_uV"] = max(r["diff_peak_uV"] for r in runs)
out["transient_worst_avg_uV"] = max(abs(r["diff_avg_uV"]) for r in runs)
print("\n2. 10 ppm step and Pack+ dip (2 ms) through U9, read as AIN1 - AIN3:")
for r in runs:
    print(f"  Pack+ dip {r['pack_dip_mV']:4.0f} mV, PSRR {r['psrr_dB']:2.0f} dB -> VDD_BAK {r['vdd_dip_mV']:6.3f} mV; "
          f"AIN1-AIN3 peak {r['diff_peak_uV']:7.2f} uV ({r['peak_ppm_min']:.4f} ppm), over one conversion {r['diff_avg_uV']:7.3f} uV = {r['avg_ppm_min']:.4f} ppm (15 nA/ppm at -10 C)")
r0 = runs[0]
print(f"  step: 10 ppm (300 nA) moves AIN1-AIN3 {r0['step_mV']:.1f} mV, 90 % in {r0['t90_ms']:.0f} ms (sensor T90 < 30 s, ES1 V1.4 PDF p2);"
      f" zero {r0['zero_V']:.3f} V, VOUT {r0['vout_V']:.3f} V")

# worst-case output and range
i_max = 100 * 45e-9 * (25.0 / 17.5)             # 100 ppm, 45 nA/ppm, x hot (ES1 V1.4 PDF p2, p4)
v_out_max = 0.2 * VDD * 1.015 + i_max * RF
out["range"] = dict(i_max_uA=i_max * 1e6, vout_max_V=v_out_max, diff_max_V=i_max * RF)
print(f"  worst signal: {i_max * 1e6:.2f} uA -> AIN1-AIN3 {i_max * RF:.3f} V of +-2.048 V, VOUT {v_out_max:.3f} V (rail {VDD} V)")

# 3. I2C: R-V3-51 gives the fitted bus 98-154 pF with 4.7K; U22 and U23 add a pin each per line.
cbus = (98e-12, 154e-12)
i2c = {}
for cpin in (5e-12, 10e-12):                    # UM10204: 10 pF max per pin; 5 pF typical (the 2026-11-25 check)
    for c in cbus:
        ct = c + 2 * cpin
        i2c[f"{c * 1e12:.0f}+2x{cpin * 1e12:.0f}pF"] = dict(c_pF=ct * 1e12, tr_ns=0.8473 * 4.7e3 * 1.01 * ct * 1e9)
out["i2c"] = i2c
print("\n3. I2C with U22 and U23 fitted (R26/R30 4.7K +1 %):")
for k, v in i2c.items():
    print(f"  {k}: {v['c_pF']:.0f} pF, rise {v['tr_ns']:.0f} ns (1000 ns at 100 kHz, UM10204 Table 10); LMP91002 runs 10-100 kHz")

# 4. Leakage into WE
cl = json.loads((HERE / "co_we_clearance.json").read_text())
V_OF = {"VDD_BAK": VDD, "+3.3V": 3.31, "GND": 0.0, "/CO/CO_RE": 0.2 * VDD, "Net-(U22-C2)": 0.2 * VDD,
        "Net-(U22-C1)": 0.2 * VDD, "/CO/CO_VOUT": 0.2 * VDD, "/CO/CO_CE": 0.2 * VDD, "/ePaper MOSI": 3.31,
        "Net-(U3-REG25)": 2.5, "Net-(U3-TS)": 1.0, "VDD_SW": 3.31}
v_we = 0.2 * VDD
leak = []
for layer in cl["outer_layers"]:
    for net, gap in cl["nearest_mm_within_1mm"].get(layer, {}).items():
        if gap > 0.5:
            continue
        dv = abs(V_OF.get(net, 3.31) - v_we)
        for r in (1e9, 1e10, 1e11):             # surface resistance across the gap: ASSUMED (flux residue, humidity)
            leak.append(dict(layer=layer, net=net, gap_mm=gap, dv=dv, r_ohm=r, i_nA=dv / r * 1e9,
                             ppm_typ=dv / r / S_TYP, ppm_min=dv / r / (S_MIN * K_COLD)))
out["leak"] = leak
print("\n4. Surface leakage into WE (outer layers, copper within 0.5 mm):")
for x in leak:
    print(f"  {x['layer']} {x['net']:16s} {x['gap_mm']:.3f} mm, {x['dv']:.2f} V across {x['r_ohm']:.0e} ohm: "
          f"{x['i_nA']:.3f} nA = {x['ppm_typ']:.4f} ppm (30 nA/ppm), {x['ppm_min']:.4f} (15, -10 C)")
(HERE / "afe_sim.json").write_text(json.dumps(out, indent=1))

t, ain1, ain3, vdd, vout = wave
fig, ax = plt.subplots(1, 3, figsize=(16, 4.6), dpi=120, constrained_layout=True)
ax[0].plot(t * 1e3, (ain1 - ain3) * 1e3, color="#1f6fb4", lw=1.3, label="AIN1 - AIN3 (what U23 converts)")
ax[0].plot(t * 1e3, (vdd - VDD) * 1e3 * 10, color="#c0392b", lw=1, ls="--", label="VDD_BAK dip x10")
ax[0].set_xlabel("ms"); ax[0].set_ylabel("mV"); ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3)
ax[0].set_title("For when fitted: 10 ppm step at 20 ms; 150 mV Pack+ dip through U9 (30 dB) at 200 ms", fontsize=9)
for rs, ls in ((10.0, "-"), (100.0, "--")):
    xs = [n["c_sensor_uF"] for n in noise if n["r_sensor"] == rs]
    ax[1].loglog(xs, [n["ppm_pp_typ"] for n in noise if n["r_sensor"] == rs], ls, marker="o", color="#1f6fb4", label=f"30 nA/ppm, R {rs:.0f}")
    ax[1].loglog(xs, [n["ppm_pp_min_cold"] for n in noise if n["r_sensor"] == rs], ls, marker="s", color="#c0392b", label=f"15 nA/ppm at -10 C, R {rs:.0f}")
ax[1].axhline(0.1, color="#555", lw=0.8, ls=":"); ax[1].text(12, 0.108, "0.1 ppm (ES1 resolution, PDF p2)", fontsize=7.5)
ax[1].set_xlabel("sensor WE-RE capacitance, uF (not in the datasheet)"); ax[1].set_ylabel("ppm peak-to-peak, 0.1-10 Hz")
ax[1].legend(fontsize=7.5); ax[1].grid(alpha=0.3, which="both")
ax[1].set_title("For when fitted: reading noise from the LMP91002 (3.4 uVpp, not on file)", fontsize=9)
lk = [x for x in leak if x["r_ohm"] == 1e9]
ax[2].barh([f"{x['layer']} {x['net']} {x['gap_mm']:.2f} mm" for x in lk], [x["ppm_min"] for x in lk], color="#1f6fb4")
ax[2].axvline(0.1, color="#555", lw=0.8, ls=":")
ax[2].set_xlabel("ppm at 15 nA/ppm and -10 C, 1 Gohm across the gap"); ax[2].grid(alpha=0.3)
ax[2].set_title("For when fitted: surface leakage into WE", fontsize=9)
fig.savefig(HERE / "afe_sim.png")

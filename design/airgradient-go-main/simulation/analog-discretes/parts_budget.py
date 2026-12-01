"""Stress and temperature of every fitted part of the GO main board 3.1 (commit 35a7ebf, board 8c3e6696).

Ported from the 3.0 power-path and electrical checks (2026-11-24 / 2026-11-25): same operating points and formulas for
the power parts, copper loss from the DC solver run on the 3.1 board, and a junction table for every fitted IC and power
part: TJ = Ta + P x RthJA, at the ambient that applies to the operating point, with and without the board's own mean
rise.

Ambient (SPEC-SHEET.md section 11 gives no device range, only the narrowest part limits):
  45 C while charging (cell charging range 0-45 C), 50 C on battery (SGP41 -10..50 C), 60 C as a sensitivity (cell
  discharge -20..60 C, S12 -10..60 C, SPS30 absolute -10..60 C).
Limits from documents/ (file, page) unless marked LCSC (part description only, not on file) or REQ
(design/requirements.md). Assumed figures are named here and listed in summary.md.
usage: python3 parts_budget.py   (reads buzzer_sweep.json if present; writes parts_budget.txt and parts_budget.json)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TA_CHG, TA_BAT, TA_HOT = 45.0, 50.0, 60.0

# operating points (pp_run.py of the 2026-11-24 power-path check, run on IN/board.json of 8c3e6696, 2026-11-30)
V_BUS, I_ILIM, I_ILIM_MAX = 5.0, 2.27, 2.50     # R21 1.1K: 2.05 / 2.27 / 2.50 A (R-V3-16)
I_CHG, V_CELL_CV = 2.0, 4.1                     # 2 A charge (R-V3-16, R-V3-50), cell near the end of CC
P_SYS_AVG = 0.30                                # W, system average while charging (Wi-Fi idle + SPS30): ASSUMED
I_COIL = 2.83                                   # A, charger coil at the input limit, SYS 3.6 V (pp_run)
I33, V33, I_U8IN, V_U8IN = 0.811, 3.31, 1.13, 2.64  # BATTERY case at a 3.0 V cell (pp_run on 8c3e6696)
I_CELL_BAT = 1.28                               # A, cell in the BATTERY case (U8 + 5 V boost for the SPS30)
ETA_U8 = 0.90                                   # TPS63802 near 1 A: ASSUMED round low figure (power-path-2026-11-06)
COPPER_W = 0.178                                # W, copper loss while charging incl. GND (pp_run on 8c3e6696)
COPPER_W_BAT = 0.036                            # W, copper loss in the BATTERY case (same run)
CU_BAT_SIDE = 0.022                             # ohm, battery-side copper (same run; 0.026 on 3.0)
BOARD_CM2 = 36.8                                # board area (pp_heat)

out = {"ambient": {"charging": TA_CHG, "battery": TA_BAT, "hot": TA_HOT}}
L = []


def say(s):
    L.append(s)
    print(s)


# sustained input current while charging 2 A at 4.1 V, 92 % (BQ25628 SLUSEG4C Fig 7-1, 2 A, VBUS 5 V)
I_IN_SUST = (I_CHG * V_CELL_CV + P_SYS_AVG) / 0.92 / 4.9      # 4.9 V after the cable
say("USB input, sustained 2 A charge: %.2f A; peaks to the input limit %.2f A (max %.2f)" % (I_IN_SUST, I_ILIM, I_ILIM_MAX))

FUSE = "BSMD1206L-350"     # R-V3-50
HOLD = {"BSMD1206L-350": [(25, 3.50), (40, 2.92), (50, 2.65), (60, 2.45), (70, 2.10), (85, 1.75)]}  # BHFUSE BSMD1206L p3 (REQ R-V3-50); 85 C point ASSUMED linear
FUSE_R = {"BSMD1206L-350": (0.002, 0.013)}      # Rmin, R1max (same page)


def hold(t, part=FUSE):
    pts = HOLD[part]
    for (t0, i0), (t1, i1) in zip(pts, pts[1:]):
        if t <= t1:
            return i0 + (i1 - i0) * (t - t0) / (t1 - t0)
    raise ValueError(t)


# charger: total loss at the input limit from Fig 7-1 (92 % with a 15 mOhm coil), plus L1's extra DCR
L1_DCR, L1_IR, L1_ISAT = 0.042, 4.2, 5.4         # LCSC C492725 description: 1 uH 4.2 A 42 mOhm 5.4 A (not on file)
ripple = (V_BUS - 3.6) * 3.6 / V_BUS / (1e-6 * 1.5e6)        # BQ25628 1.5 MHz
i_rms2 = I_COIL ** 2 + ripple ** 2 / 12
p_total = V_BUS * I_ILIM * 0.08 + i_rms2 * (L1_DCR - 0.015)
p_l1 = i_rms2 * L1_DCR
p_u5 = p_total - p_l1
say("L1: rms %.2f A of %.1f (%.0f %%), peak %.2f A of Isat %.1f (%.0f %%), loss %.2f W  [LCSC limits]"
    % (i_rms2 ** 0.5, L1_IR, 100 * i_rms2 ** 0.5 / L1_IR, I_COIL + ripple / 2, L1_ISAT, 100 * (I_COIL + ripple / 2) / L1_ISAT, p_l1))

q_r = 0.0130 * 1.3                               # CSD83325L RS1S2(on) max 13.0 mOhm at 3.8 V (SLPS494C p3), x1.3 hot (ASSUMED)
f_lo, f_hi = FUSE_R[FUSE]
parts_charge = {
    "U5 charger": p_u5, "L1": p_l1,
    "F1": I_IN_SUST ** 2 * (f_lo + f_hi) / 2, "F2": I_CHG ** 2 * (f_lo + f_hi) / 2,
    "Q3": I_CHG ** 2 * q_r, "Q6": I_CHG ** 2 * q_r, "R8": I_CHG ** 2 * 0.005,
    "USB1 contacts": I_IN_SUST ** 2 * 0.020,      # 4 VBUS + 4 GND contacts, 40 mOhm max each (GT-USB-7010ASV drawing)
    "copper": COPPER_W, "system (loads + U8)": P_SYS_AVG * 1.1,
}
total = sum(parts_charge.values())
area = 2 * BOARD_CM2 * 1e-4
rise_chg = (total / (16 * area), total / (10 * area))          # (h 16 with radiation, h 10 convection only)
i_coil_s = I_CHG + P_SYS_AVG / 3.9
p_u5l1_s = V_BUS * I_IN_SUST * 0.08 + i_coil_s ** 2 * (L1_DCR - 0.015)
total_s = total - p_u5 - p_l1 + p_u5l1_s
rise_chg_s = (total_s / (16 * area), total_s / (10 * area))
say("heat on the board while charging: %.2f W at the input limit (mean rise %.0f-%.0f K), %.2f W sustained (%.0f-%.0f K)"
    % (total, rise_chg[0], rise_chg[1], total_s, rise_chg_s[0], rise_chg_s[1]))
for k, v in parts_charge.items():
    say("  %-22s %.3f W" % (k, v))
# battery case, average: loads P_SYS_AVG through U8, U19, R32 and the copper
p_bat_avg = P_SYS_AVG / ETA_U8 + COPPER_W_BAT * (P_SYS_AVG / (V33 * I33)) ** 2
rise_bat = (p_bat_avg / (16 * area), p_bat_avg / (10 * area))
say("heat on the board on battery, average %.2f W -> mean rise %.1f-%.1f K" % (p_bat_avg, rise_bat[0], rise_bat[1]))
out["board_rise_K"] = {"charging_input_limit": rise_chg, "charging_sustained": rise_chg_s, "battery_avg": rise_bat}

# fuses at the local temperature (ambient + the board's mean rise, h 10)
for t_amb in (TA_CHG,):
    t_loc = t_amb + rise_chg_s[1]
    say("fuses at %.0f C ambient, %.0f C local (sustained charge, h 10): hold %.2f A | F1 sustained %.0f %%, at the input "
        "limit %.0f %% | F2 at 2 A %.0f %%" % (t_amb, t_loc, hold(t_loc), 100 * I_IN_SUST / hold(t_loc),
                                                100 * I_ILIM / hold(t_loc), 100 * I_CHG / hold(t_loc)))
    out["fuse"] = {"t_local": t_loc, "hold": hold(t_loc), "F1_sust": I_IN_SUST / hold(t_loc), "F1_ilim": I_ILIM / hold(t_loc),
                   "F2": I_CHG / hold(t_loc)}

# battery case, peak
p_u8 = V33 * I33 * (1 / ETA_U8 - 1)
p_u19 = I_U8IN ** 2 * 0.066                      # LM66200 RON max 66 mOhm (SLVSG04 p5, 1.8 V, -40..105 C)
p_r32 = I_U8IN ** 2 * 0.05
say("U8: %.3f A of 2 A for VI >= 2.3 V (SLVSEU9D p1) = %.0f %%; loss %.2f W; input %.2f V" % (I33, 100 * I33 / 2, p_u8, V_U8IN))
say("U19: %.2f A of 2.5 A (SLVSG04 p4) = %.0f %%; %.0f mW at 66 mOhm" % (I_U8IN, 100 * I_U8IN / 2.5, 1e3 * p_u19))
say("R32: %.0f mW of 250 mW (LCSC C247602, not on file) = %.0f %%" % (1e3 * p_r32, 100 * p_r32 / 0.25))
series_lo = 0.045 + f_lo + 0.0109 + 0.005 + 0.0109 + CU_BAT_SIDE
series_hi = 0.045 + f_hi + q_r + 0.005 + q_r + CU_BAT_SIDE
say("charger BAT pin at a 3.0 V cell, %.2f A: %.2f to %.2f V; OTG exits below 2.7-2.9 V (SLUSEG4C p9, p53)"
    % (I_CELL_BAT, 3.0 - I_CELL_BAT * series_hi, 3.0 - I_CELL_BAT * series_lo))

# LP5036 (U20): all 12 outputs at 100 %, rail high, lowest Vf bin (led_headroom.py), VCC current max
I_LED = 105 * 0.7 / 10e3
V33_HI = 3.41
vf7 = {"R": 1.8 - 0.20, "G": 2.8 - 0.085, "B": 2.8 - 0.085}   # min bin at 20 mA (Tongjia p3) less the typical curve's drop to 7.35 mA (p4-p6)
p_out = 4 * I_LED * sum(V33_HI - v for v in vf7.values())
p_u20 = p_out + V33_HI * 0.010                  # IVCC 10 mA max (SLVSEH1B p8)
say("U20 LP5036: outputs %.0f mW + VCC %.0f mW = %.0f mW" % (1e3 * p_out, 1e3 * V33_HI * 0.010, 1e3 * p_u20))

# buzzer branch (buzzer_sweep.json): Q4 and D6 average while buzzing, worst corner
bz = {"p_q4": (0.0148, 0.109), "p_d6": (0.0015, 0.0106), "icoil_rms": (0.135, 0.175)}
sw = HERE / "buzzer_sweep.json"
if sw.exists():
    rows = json.loads(sw.read_text())["rows"]
    bz = {k: (next(r[k] for r in rows if r["L_coil"] == 2e-4 and r["R_coil"] == 16 and r["BF_Q4"] == 160 and r["V33"] == 3.308
                   and r["VOH_frac"] == 1.0), max(r[k] for r in rows)) for k in bz}
p_coil = bz["icoil_rms"][1] ** 2 * 13.0
say("buzzer: Q4 %.0f mW nominal, %.0f mW worst; D6 %.1f / %.1f mW; coil %.2f W at 13 ohm and %.0f mA rms"
    % (1e3 * bz["p_q4"][0], 1e3 * bz["p_q4"][1], 1e3 * bz["p_d6"][0], 1e3 * bz["p_d6"][1], p_coil, 1e3 * bz["icoil_rms"][1]))

# junction table: part, P (W), RthJA (C/W) or None, limit (C), limit source, ambient key
J = [
    ("U5 BQ25628 charger", p_u5, 60.1, 120.0, "TREG 120 C (SLUSEG4C p11); RthJA p8", "chg"),
    ("Q3 CSD83325L", I_CHG ** 2 * q_r, 150.0, 150.0, "TJ 150 C (SLPS494C p1); RthJA min Cu p3", "chg"),
    ("Q6 CSD83325L", I_CHG ** 2 * q_r, 150.0, 150.0, "TJ 150 C (SLPS494C p1); RthJA min Cu p3", "chg"),
    ("U8 TPS63802", p_u8, 81.0, 125.0, "TJ 125 C operating (SLVSEU9D p5); RthJA p5", "bat"),
    ("U19 LM66200", p_u19, 111.5, 125.0, "TA 125 C (SLVSG04 p4, TJ internally limited); RthJA p4", "bat"),
    ("U20 LP5036", p_u20, 35.7, 125.0, "TJ 125 C (SLVSEH1B p7); RthJA p7", "bat"),
    ("U25 TPS27081A", 0.05 ** 2 * 0.044, 105.0, 105.0, "TJ 105 C recommended (SLVSBE9E p4); RDS(on) 44 mOhm at -3 V p1", "bat"),
    ("U9 TPS7A0228", (4.4 - 2.8) * 52e-6, 179.1, 125.0, "TJ 125 C (SBVS277C p5); RthJA DQN p5", "chg"),
    ("U3 BQ27742-G1", 4.4 * 120e-6, 70.0, 85.0, "TA 85 C operating (SLUSBV9D p6); RthJA p7; IQ 120 uA ASSUMED", "chg"),
    ("U7 TPL5010", 3.4 * 1e-6, 163.0, 150.0, "TJ 150 C abs max (SNAS651A p5); RthJA p5", "bat"),
    ("U15 TMUX121", 3.4 * 10e-6, 225.9, 125.0, "TJ 125 C (SCDS381 p4); RthJA High K p4", "bat"),
    ("U17 TCA6408A", 3.4 * 1e-3, 65.5, 85.0, "TA 85 C operating (SCPS192E p5); RthJA RGT p6; 1 mA ASSUMED", "bat"),
    ("Q4 SS8050 (buzzing)", bz["p_q4"][1], None, None, "no datasheet on file", "bat"),
    ("D6 PMEG3005EL (buzzing)", bz["p_d6"][1], None, None, "no datasheet on file", "bat"),
    ("Q1 SIA445EDJ (+5V, 80 mA)", 0.08 ** 2 * 0.1, None, None, "no datasheet on file; RDS(on) 0.1 ohm assumed", "chg"),
    ("L2 XGL4020-471MEC", None, None, None, "LCSC only", "bat"),
    ("L3 XRIM201210S100MBCA", None, None, None, "LCSC only; peak current set by SSD1680 RESE, not given", "bat"),
]
say("\nJunctions: TJ = Ta + P x RthJA (Ta 45 C charging / 50 C battery; +60 C sensitivity), and with the board's mean rise (h 10)")
say("%-28s %8s %7s %8s %8s %8s %7s  %s" % ("part", "P mW", "RthJA", "TJ", "TJ@60C", "TJ+rise", "limit", "source"))
jt = {}
for name, p, th, lim, src, amb in J:
    ta = TA_CHG if amb == "chg" else TA_BAT
    rise = rise_chg_s[1] if amb == "chg" else rise_bat[1]
    if p is None or th is None:
        say("%-28s %8s %7s %8s %8s %8s %7s  %s" % (name, "-" if p is None else "%.1f" % (1e3 * p), "-", "-", "-", "-", "-", src))
        jt[name] = {"P": p, "limit": lim, "source": src}
        continue
    tj, tj_hot, tj_rise = ta + p * th, TA_HOT + p * th, ta + rise + p * th
    say("%-28s %8.1f %7.1f %8.1f %8.1f %8.1f %7.0f  %s" % (name, 1e3 * p, th, tj, tj_hot, tj_rise, lim, src))
    jt[name] = {"P": p, "RthJA": th, "Ta": ta, "TJ": tj, "TJ_60C": tj_hot, "TJ_with_rise": tj_rise, "limit": lim, "source": src}
out["junctions"] = jt

# parts whose limit is an ambient (modules, sensors, LEDs, buzzer): local temperature = ambient + mean rise
AMB = [("U4 ESP32-C5-MINI-1", 85, "TA 85 C (module datasheet v1.4 Table 6-2 p32)"),
       ("U18 TAU1113", 85, "operating 85 C (Tuya datasheet, ASSUMED page not read)"),
       ("U10 SGP41", 50, "operating 50 C (SPEC-SHEET.md section 11, SGP41 datasheet v1.0)"),
       ("U16 S12", 60, "works to 60 C (SPEC-SHEET.md section 11, PSP15871)"),
       ("U6 HYG-8503A", 80, "operating -30..+80 C (HYG-8503A p2)"),
       ("LED1-4", 80, "operating -40..+80 C (Tongjia p3)"),
       ("U11 ES1 (not fitted)", 55, "operating -40..+55 C (ES1-CO-100-01 V1.4 PDF p2)")]
say("\nParts limited by their ambient: local temperature = Ta + board mean rise (charging, sustained, h 16 / h 10; battery h 10)")
at = {}
for name, lim, src in AMB:
    t_chg = (TA_CHG + rise_chg_s[0], TA_CHG + rise_chg_s[1])
    t_bat = TA_BAT + rise_bat[1]
    say("%-24s charging %4.0f-%4.0f C, battery %4.0f C, limit %3d C  %s" % (name, t_chg[0], t_chg[1], t_bat, lim, src))
    at[name] = {"charging": t_chg, "battery": t_bat, "limit": lim, "source": src}
out["ambient_parts"] = at
# LED current derating (Tongjia p4-p6: 20 mA at 25 C to 5 mA at 85 C, linear)
for t in (TA_BAT, TA_BAT + rise_bat[1], TA_HOT, TA_CHG + rise_chg_s[1]):
    say("LED derated maximum at %.0f C: %.1f mA (set %.2f mA)" % (t, 20 - 15 * (t - 25) / 60, 1e3 * I_LED))
out["led_derate_mA_at_batt_local"] = 20 - 15 * (TA_BAT + rise_bat[1] - 25) / 60
out["values"] = dict(p_u5=p_u5, p_u8=p_u8, p_u19=p_u19, p_u20=p_u20, p_q3=I_CHG ** 2 * q_r, I_IN_SUST=I_IN_SUST,
                     rise_chg_s_h10=rise_chg_s[1], rise_chg_s_h16=rise_chg_s[0], rise_bat_h10=rise_bat[1], p_l1=p_l1,
                     p_r32=p_r32, p_q4_worst=bz["p_q4"][1], p_q4_nom=bz["p_q4"][0])
(HERE / "parts_budget.txt").write_text("\n".join(L) + "\n")
(HERE / "parts_budget.json").write_text(json.dumps(out, indent=1))

"""Power parts of the GO main board 3.1 (commit 35a7ebf, board 8c3e6696; port of the 2026-11-24 budget of board
b036eae5): current against rating, loss, junction rise, and the board's mean temperature rise while charging. Limits
from documents/ unless marked LCSC (part description only, not on file) or REQ (design/requirements.md).
Added for 3.1: the BATTERY case at the protector's cut-off (pdn-3v3.json PDN-06: 1.89 A into U8 at 1.89 V, buzzer at 0.25 A).
usage: python3 parts_budget.py"""

# operating points (pp_run.py and its sources)
V_BUS, I_ILIM, I_ILIM_MAX = 5.0, 2.27, 2.50     # R21 1.1 k: 2.05 / 2.27 / 2.50 A (R-V3-16)
I_CHG, V_CELL_CV = 2.0, 4.1                     # 2 A charge (R-V3-16), cell near the end of CC
P_SYS_AVG = 0.30                                # W, system average while charging (ESP32 Wi-Fi idle + SPS30), assumed
I_COIL = 2.95                                   # A, coil at the input limit, SYS 3.6 V (pp_run)
I33, V33, I_U8IN, V_U8IN = 0.929, 3.31, 1.32, 2.58  # BATTERY case at a 3.0 V cell (pp_run; buzzer peak 0.25 A since 3.1)
I_CELL_BAT = 1.47                               # A, cell in the BATTERY case (U8 + 5 V boost for the SPS30)
COPPER_W = 0.193                                # W, copper loss while charging (pp_heat.py on 8c3e6696, heat.txt; GND now routed)
BOARD_CM2 = 36.8                                # board area (pp_heat)

# sustained input current while charging 2 A at 4.1 V, 92 % (BQ25628 SLUSEG4C Fig 7-1, 2 A, VBUS 5 V)
I_IN_SUST = (I_CHG * V_CELL_CV + P_SYS_AVG) / 0.92 / 4.9      # 4.9 V after the cable
print("USB input, sustained 2 A charge: %.2f A; peaks to the input limit %.2f A (max %.2f)" % (I_IN_SUST, I_ILIM, I_ILIM_MAX))


FUSE = "BSMD1206L-350"     # R-V3-50; was BSMD1206-260-6V
HOLD = {"BSMD1206-260-6V": [(25, 2.60), (40, 2.23), (50, 2.03), (60, 1.87), (70, 1.57)],      # BHFUSE BSMD1206 rev 2025 p5
        "BSMD1206L-350": [(25, 3.50), (40, 2.92), (50, 2.65), (60, 2.45), (70, 2.10)]}        # BHFUSE BSMD1206L rev 2025 p3
FUSE_R = {"BSMD1206-260-6V": (0.010, 0.060), "BSMD1206L-350": (0.002, 0.013)}                # Rmin, R1max (same pages)


def hold(t, part=FUSE):
    pts = HOLD[part]
    for (t0, i0), (t1, i1) in zip(pts, pts[1:]):
        if t <= t1:
            return i0 + (i1 - i0) * (t - t0) / (t1 - t0)
    raise ValueError(t)


print("fuse:", FUSE)
for t in (25, 40, 50, 60, 70):
    print("  fuse hold at %d C: %.2f A | F1 sustained %.0f %%, at the input limit %.0f %% | F2 at 2 A %.0f %%"
          % (t, hold(t), 100 * I_IN_SUST / hold(t), 100 * I_ILIM / hold(t), 100 * I_CHG / hold(t)))

# charger: total loss at the input limit from Fig 7-1 (92 % with a 15 mOhm coil), plus L1's extra DCR
L1_DCR, L1_IR, L1_ISAT = 0.042, 4.2, 5.4         # LCSC C492725 description: 1 uH 4.2 A 42 mOhm 5.4 A
ripple = (V_BUS - 3.6) * 3.6 / V_BUS / (1e-6 * 1.5e6)        # BQ25628 1.5 MHz
i_rms2 = I_COIL ** 2 + ripple ** 2 / 12
p_total = V_BUS * I_ILIM * 0.08 + i_rms2 * (L1_DCR - 0.015)
p_l1 = i_rms2 * L1_DCR
p_u5 = p_total - p_l1
print("L1: rms %.2f A of %.1f (%.0f %%), peak %.2f A of Isat %.1f (%.0f %%), loss %.2f W"
      % (i_rms2 ** 0.5, L1_IR, 100 * i_rms2 ** 0.5 / L1_IR, I_COIL + ripple / 2, L1_ISAT, 100 * (I_COIL + ripple / 2) / L1_ISAT, p_l1))
print("U5: loss %.2f W, RthJA 60.1 C/W (p8) -> +%.0f K; TJ at 25/40 C ambient %.0f/%.0f C, TREG 120 C (p11, default p51)"
      % (p_u5, 60.1 * p_u5, 25 + 60.1 * p_u5, 40 + 60.1 * p_u5))

q_r = 0.0130 * 1.3                               # CSD83325L RS1S2(on) max 13.0 mOhm at 3.8 V (p3), x1.3 hot
f_lo, f_hi = FUSE_R[FUSE]
parts_charge = {
    "U5 charger": p_u5, "L1": p_l1,
    "F1": (I_IN_SUST ** 2 * f_lo + I_IN_SUST ** 2 * f_hi) / 2, "F2": (I_CHG ** 2 * f_lo + I_CHG ** 2 * f_hi) / 2,
    "Q3": I_CHG ** 2 * q_r, "Q6": I_CHG ** 2 * q_r, "R8": I_CHG ** 2 * 0.005,
    "USB1 contacts": I_IN_SUST ** 2 * 0.020,      # 4 VBUS + 4 GND contacts, 40 mOhm max each (GT-USB-7010ASV drawing)
    "copper": COPPER_W, "system (loads + U8)": P_SYS_AVG * 1.1,
}
print("Q3/Q6: 2 A of 8 A (p1), %.0f mW each, RthJA 150 (p1 note) -> +%.0f K" % (1e3 * I_CHG ** 2 * q_r, 150 * I_CHG ** 2 * q_r))
total = sum(parts_charge.values())
for k, v in parts_charge.items():
    print("  %-22s %.2f W" % (k, v))
area = 2 * BOARD_CM2 * 1e-4
print("heat on the board at the input limit %.2f W -> mean rise %.0f K (h 10, convection only) / %.0f K (h 16, with radiation)"
      % (total, total / (10 * area), total / (16 * area)))
# sustained 2 A charge (input 1.89 A): charger + coil from the same 92 %, coil current = 2 A + SYS load / 3.9 V
i_coil_s = I_CHG + P_SYS_AVG / 3.9
p_u5l1_s = V_BUS * I_IN_SUST * 0.08 + i_coil_s ** 2 * (L1_DCR - 0.015)
total_s = total - p_u5 - p_l1 + p_u5l1_s
print("sustained 2 A charge: charger + L1 %.2f W, board %.2f W -> mean rise %.0f K / %.0f K"
      % (p_u5l1_s, total_s, total_s / (10 * area), total_s / (16 * area)))
for ichg, eta in ((1.5, 0.935),):                # Fig 7-1 at 1.5 A, VBUS 5 V: about 93.5 %
    i_in = (ichg * V_CELL_CV + P_SYS_AVG) / eta / 4.9
    ic = ichg + P_SYS_AVG / 3.9
    p = V_BUS * i_in * (1 - eta) + ic ** 2 * (L1_DCR - 0.015)
    t = total_s - p_u5l1_s + p - (parts_charge["F1"] + parts_charge["F2"] + parts_charge["Q3"] + parts_charge["Q6"]
                                  + parts_charge["R8"]) * (1 - (ichg / I_CHG) ** 2)
    print("if ICHG %.1f A: input %.2f A (F1 at 60 C %.0f %%), F2 at 60 C %.0f %%, board %.2f W -> mean rise %.0f K / %.0f K"
          % (ichg, i_in, 100 * i_in / hold(60), 100 * ichg / hold(60), t, t / (10 * area), t / (16 * area)))

# battery case
p_u8 = V33 * I33 * (1 / 0.90 - 1)
print("U8: %.3f A of 2 A for VI >= 2.3 V (p1) = %.0f %%; loss %.2f W, RthJA 81 (p5) -> +%.0f K; input %.2f V" % (I33, 100 * I33 / 2, p_u8, 81 * p_u8, V_U8IN))
print("U19: %.2f A of 2.5 A (p4) = %.0f %%; %.0f mW at 66 mOhm (p5) -> +%.0f K (111.5 C/W)" % (I_U8IN, 100 * I_U8IN / 2.5, 1e3 * I_U8IN ** 2 * 0.066, 111.5 * I_U8IN ** 2 * 0.066))
print("R32: %.0f mW of 250 mW (LCSC C247602 description, not on file) = %.0f %%" % (1e3 * I_U8IN ** 2 * 0.05, 100 * I_U8IN ** 2 * 0.05 / 0.25))
# the cell at the hardware UVP's low corner, series parts at their worst, every load at peak (pdn-3v3.json PDN-06)
I_CUT, V_CUT, ETA_CUT = 1.885, 1.89, 0.88
p_u8c = V33 * I33 * (1 / ETA_CUT - 1)
print("at the cut-off: U8 input %.2f A at %.2f V; U8 loss %.2f W -> +%.0f K; U19 %.0f mW at 61 mOhm (p5, -40..85 C) -> +%.0f K; "
      "R32 %.0f mW (%.0f %% of the LCSC 250 mW)" % (I_CUT, V_CUT, p_u8c, 81 * p_u8c, 1e3 * I_CUT ** 2 * 0.061, 111.5 * I_CUT ** 2 * 0.061,
                                                  1e3 * I_CUT ** 2 * 0.05, 100 * I_CUT ** 2 * 0.05 / 0.25))
# cell 45 mOhm (spec 4.12, AC 1 kHz), F2 Rmin or R1max, Q6, R8, Q3 typical or hot maximum, battery-side copper 26 mOhm (pp_run)
series_lo = 0.045 + f_lo + 0.0109 + 0.005 + 0.0109 + 0.026
series_hi = 0.045 + f_hi + q_r + 0.005 + q_r + 0.026
print("charger BAT pin at a 3.0 V cell, %.2f A: %.2f to %.2f V; OTG exits below 2.7-2.9 V (VBAT_OTG_MIN=0, default, p9 p53)"
      % (I_CELL_BAT, 3.0 - I_CELL_BAT * series_hi, 3.0 - I_CELL_BAT * series_lo))
print("cell: charge 2.0 A of 2.6 A max (spec 4.9) = 77 %%; charging 0-45 C (4.13); discharge %.2f A of 7.8 A" % I_CELL_BAT)

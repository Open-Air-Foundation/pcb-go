#!/usr/bin/env python3
"""Writes load-switch.json (values and assertions). Kept as a script so that each value's source sits beside it."""
import json
import os
V = {}
S = {}
def v(name, val, src):
    V[name] = val; S[name] = src
# drawn in blocks/load_switch.json (checked against it by assert_check)
v("R76", "100K 1%", "load_switch.json; C60491 0402 1 %")
v("R77", "10K 1%", "load_switch.json; C327797 MR04X1002FTL 1 %")
v("C89", "0.1uF/25V 10%", "load_switch.json; C100072 CL05A104KA5NNNC (K = 10 %)")
v("C90", "0.1uF/25V 10%", "load_switch.json; C100072")
# other parts of the design (netlist IN/sch.net, BOM IN/bom.csv)
v("R33_pu", "1M 1%", "R33, RC0402FR-071ML (R-V3-52)")
v("R26_sda", "4.7K 1%", "R26 (R-V3-51), C25900")
v("R30_scl", "4.7K 1%", "R30 (R-V3-51), C25900")
v("R74_tx", "499R 1%", "R74, C2960788")
v("R75_rx", "499R 1%", "R75, C2960788")
v("R22_fb", "511K 1%", "R22 (U8 FB high side)")
v("R24_fb", "91K 1%", "R24 (U8 FB low side)")
v("C_1u", 1e-6, "C46, C44, C50, C40 1uF/50V 0402 (nominal, no DC-bias derating: worst for inrush)")
v("C_100n", 1e-7, "C39, C52, C57, C63, C70, C56, C74 0.1uF (nominal)")
v("C_10u", 1e-5, "C65, C60 10uF/25V 0603 (nominal)")
# datasheet figures
v("VFB", "0.5 1%", "TPS63802 SLVSEU9D p6: 500 mV, accuracy -1 %..+1 % (PWM)")
v("k_ll", 0.996, "TPS63802 p7: line 0.3 % + load 0.1 %, taken as a further drop")
v("KP1_u25", 9.03, "tps27081a.lib Q1 fit to RQ1(on) typ (SLVSBE9E p5)")
v("Rq1_max", 0.085, "SLVSBE9E p5: RQ1(on) max at VGS -2.5 V (VGS can fall to 2.91 V, LSW-11)")
v("RthJA_u25", 105, "SLVSBE9E p4: RthetaJA 105 C/W")
v("IIH_P6", 1e-6, "TCA6408A SCPS192E p7: P-port IIH 1 uA max")
v("VOL_P6_10mA", 0.25, "TCA6408A SCPS192E p7: P-port VOL 0.25 V max at IOL 10 mA, VCCP 3 V")
v("I_sgp_idle", 105e-6, "SGP41 v1.0 p5: idle 105 uA max")
v("I_sgp_bf", 34e-6, "SGP41 v1.0 p5: idle 34 uA typ")
v("I_sht_pu", 50e-6, "SHT4x v7.3 p9: power-up 50 uA typ")
v("I_s12_chg", 0.02, "S12 PSP15871 Rev 4 p3: peak current < 20 mA")
v("I_s12_bf", 34e-6, "S12 PSP15871 Rev 4 p3: average < 34 uA")
v("I_gnss", 0.021, "TAU1113 Tuya 2025-02-24 p8: 21 mA at 3.3 V (acquisition/tracking, typ)")
v("V_gnss_on", 2.0, "TAU1113 p8: main voltage 2.0 V min")
v("I_acc", 185e-6, "LIS2DH12 Rev 6 Table 12 p17: 185 uA (HR, 1.344 kHz)")
v("R_wpu", 45e3, "ESP32-C5-MINI-1 v1.4 Table 6-3 p32: RPU 45 kOhm typ")
v("I_sht_heat_max", 0.1, "SHT4x v7.3 p9: heater 200 mW 100 mA max")
v("I_s12_pk", 0.02, "S12 PSP15871 Rev 4 p3: peak < 20 mA")
v("I_sgp_max", 0.00552, "SGP41 v1.0 p5: 4.6 mA max at 3.3 V (conditioning) x 1.2 for 5 ms (note 10)")
v("I_acc_max", 185e-6, "LIS2DH12 Rev 6 Table 12 p17")
# board (IN/parasitics.json, IN/board.json)
v("R_path_sw", 0.0897, "board: all VDD_SW trace (80.5 mOhm) and via (9.2 mOhm) resistance, parasitics.json; upper bound (In3 pour in parallel)")
v("R_s12_path", 0.1233, "board: R_path_sw + VDD_S12 traces and vias 33.6 mOhm (parasitics.json)")
v("V33_src", 3.308, "U8 output nominal: 0.5 x (1 + 511/91) = 3.3077 V")
v("V33_low", 3.207, "lowest static +3.3V: lower corner of the LSW-11 expression without the divider R76/R77")
v("L_u8", 3.004e-7, "fit_u8.py: TPS63802 SLVSEU9D Figure 10-21 p25, -139.41 mV for 0.9 A")
# assumed (named; swept in bf_sweep.py where they matter)
v("C_u8_eff", 26e-6, "assumed: C36, C37 22 uF 0805 at 3.3 V, 13 uF each (no maker DC-bias curve on file)")
v("C_u4_eff", 10e-6, "assumed: C21 22 uF 0402 at 3.3 V and the module's own capacitance")
v("R_33_br", 0.01, "assumed: +3.3V copper U8 to U4 and U8 to U25 (In2 plane)")
v("L_33_br", 5e-9, "assumed")
v("I_u4_base", 0.1, "assumed: U4 awake, radio idle")
v("I_u25_off", 4e-7, "assumed: SLVSBE9E p5 0.05 uA typ at 5 V 25 C with R1 10 kOhm, x8 for R1 100 kOhm")
v("C_en", 25e-12, "assumed: EN_SW 63 mm of track (parasitics.json) plus U17 P6 and U25 ON/OFF")
v("I_en_leak", 0, "typical: U17 P6 leakage (worst case in lsw_on_a_enlow.cir)")
v("I_onoff_lk", 1e-7, "assumed: U25 ON/OFF leakage, not specified")
v("L_path_sw", 20e-9, "assumed: VDD_SW copper inductance, U25 to the far node")
v("I_spl", 1e-3, "assumed: SPL07 has no datasheet in documents/ (README section 3)")
v("I_spl_max", 1e-3, "assumed: SPL07, no datasheet")
v("V_s12_on", 2.5, "assumed: S12 start voltage not given")
v("V_s12_bf_on", 2.4, "assumed")
v("C_gnss_int", 2.2e-6, "assumed: TAU1113 internal decoupling, not given")
v("I_cn3", 0, "nothing is plugged into CN3")
v("I_cn3_max", 0, "nothing is plugged into CN3 (a plugged sensor adds its own current)")
v("I_gnss_max", 0.032, "assumed: TAU1113 p8 21 mA typ x 1.5 (no maximum given)")
v("I_exp_max", 1e-4, "assumed: TCA6408A 15 uA (SCPS192E p7) plus the P-port loads")
v("Ta_max", 60, "SPEC-SHEET.md: discharge -20 to 60 C, the widest range the device lists")
v("R_leak_sw", 1e6, "assumed: leakage of the unpowered parts below their start voltage (swept 30k..10M in bf_sweep.py)")
v("IS_esd", 1e-14, "assumed: ESD diode saturation current (0.69 V at 1 mA; swept 1e-15..1e-12)")
v("N_esd", 1.0, "assumed")
v("RS_esd", 10, "assumed")
v("R_tx_drv", 33, "assumed: U4 pad at the default 20 mA drive (chip v1.5 p20 note 3; IOH 40 mA at 2.64 V for drive 3, module Table 6-3)")
v("V_gnss_off", 1.7, "assumed: TAU1113 stop voltage not given (swept 1.5..1.95)")
v("V_bak", "2.8 1.5%", "U9 TPS7A0228: 2.8 V +-1.5 % (SBVS277C p1, R-V3-49); before 2026-12-01, used only by superseded LSW-39")

# ---- 2026-12-01: board 842d8600, root schematic abdac7e8 (snapshot sch.net, sch.xml, bom.csv, parasitics.json) ----
# Only the GNSS stays behind U25 (JP5 bridged 1-2 to VDD_SW; JP1-JP4, JP6-JP8 pad 1 on +3.3V); R80 discharge;
# D9/R79 on the TX line, U27 on the RX line; U9 now TPS7A0233P (3.3 V). Values above stay for the superseded rows.
v("R80_dis", "51K 1%", "R80 RC0402FR-0751KL (C107229, sch.xml), VDD_SW to GND (CHANGES-2026-12-01 item 5)")
v("R79_pu", "51K 1%", "R79 RC0402FR-0751KL (C107229, sch.xml), Net-(D9-A) to VDD_GPS (item 3)")
v("C65_gps", 1e-5, "C65 CL10A106MA8NRNC 10 uF 20 % 25 V X5R 0603 (C96446, sch.xml), nominal: no DC-bias loss, the upper bound for inrush")
v("C65_max", 1.2e-5, "C65 at +20 % (M), no DC-bias loss: the slowest discharge")
v("C91_u27", 1e-7, "C91 CL05A104KA5NNNC 0.1 uF 10 % (C100072, sch.xml), at U27 VCC on VDD_GPS")
v("C_100n_max", 1.1e-7, "C90 and C91 at +10 % (K)")
v("R_path_sw_g", 0.0914, "board 842d8600: all VDD_SW trace (82.3 mOhm) and via (9.2 mOhm) resistance, parasitics.json; an upper bound (sum of every segment)")
v("R_gps_path", 0.0351, "board 842d8600: all VDD_GPS trace (32.5 mOhm) and via (2.6 mOhm) resistance, parasitics.json; an upper bound")
v("I_gnss_lo", 0.016, "TAU1113 Tuya 2025-02-24 PDF p21 Table 9: 16 mA typ at VDD 3.3 V (GPS/QZSS), the lowest running current listed")
v("I_gnss_icc", 0.2, "TAU1113 Tuya PDF p19 Table 8: ICCmax 200 mA, maximum operating current at VDD")
v("R_leak_gps", 1e6, "assumed: the TAU1113 below its operating range, VDD to GND (not given; swept 100k..open in gps_off_sweep.py)")
v("I_u25_off_hot", 2e-6, "TPS27081A SLVSBE9E p5: VIN pin total leakage 2 uA typ at VIN 5 V, TJ 85 C, RR1 10 kOhm, taken whole into VOUT: an upper estimate for VIN 3.46 V and Ta 60 C (no maximum given at 5 V; LSW-38)")
v("I_d9_r", 1e-6, "assumed: D9 RB751V40T1G reverse leakage at VR 3.3 V up to 60 C; no RB751V40 datasheet in documents/ (LSW-48 states how much is allowed)")
v("IS_d9", 5e-8, "assumed: D9 forward drop 0.26 V at 1 mA (small Schottky); no datasheet; does not enter the off-state results")
v("I_u27_off", 1e-6, "assumed: U27 SN74AUP1G34DCKR Ioff at its output, VCC 0 V and 3.3 V on Y; no datasheet in documents/ (LSW-49)")
v("I_bak_vdd", 0, "TAU1113 Tuya PDF p27: 'There is no diode between AVDD_BAK and VDD inside the module'; no current from AVDD_BAK into VDD is given (swept to 15 uA, the whole backup current of p21, in gps_off_sweep.py)")
v("t_off_fw", 4.0, "proposed: GO firmware keeps EN_SW low at least this long before switching the GNSS on again (LSW-43, LSW-44, LSW-64: 2.31 s and 2.71 s at the stated leakages, up to 3.71 s in gps_off_sweep.txt); not yet in firmware")
v("V_bak3", "3.3 1.5%", "U9 TPS7A0233PDQNR (C2860046): 3.3 V, accuracy over temperature +-1.5 % for VOUT >= 1.5 V (SBVS277C p6)")
v("IFB_u8", "50nA 100%", "TPS63802 SLVSEU9D p6: IFB 100 nA max; as pdn-3v3 PDN-01 (0 to 100 nA)")
v("k_reg_u8", "1 0.4%", "TPS63802 SLVSEU9D p7: line 0.3 % + load 0.1 %; as pdn-3v3 PDN-01")
v("Rq1_typ", 0.044, "TPS27081A SLVSBE9E p5: RQ1(on) 44 mOhm typ at VGS -3 V (VGS here 3.0 V, Eq. 1 p10)")
v("I_gnss_drop", 0.016, "the lowest VDD current while the GNSS runs (Tuya p21, 16 mA): the smallest drop through U25, the bad way for LSW-61 and LSW-62")
v("R_DO9", 1.35, "TPS7A02 SBVS277C p6: VDO 270 mV max at IOUT 200 mA, 3.3 V <= VOUT <= 5.0 V, TJ -40 to 85 C; RDS(on) = VDO / IRATED (Eq. 1 p19)")
v("I_bak", 15e-6, "TAU1113 Tuya PDF p21 Table 9: standby 15 uA on AVDD_BAK at 3.3 V")
v("V_UVP", "2.438 1.2305%", "U3 BQ27742-G1 hardware under-voltage cut, Prot OV Config 0x07 (default): 2.438 V, as battery/ and pdn-3v3/ (V_UVP); the lowest Pack+ at which +3.3V can still be on")
v("P_0402", 0.0625, "assumed: 0402 thick-film chip resistor rating 1/16 W at 70 C; the Yageo RC0402 datasheet is not in documents/")

A = []
def a(**k): A.append(k)
DS = "TPS27081A SLVSBE9E"
a(id="LSW-01", claim="U25 model: Table 2 entry it was not fitted to (10k/1k/1uF, 3.3 V)", kind="sim", bench="lsw_calib.cir", meas="t_rise_cal",
  min="1.512m", max="2.268m", unit="s", source=f"{DS} Table 2 p11 (1.89 ms), Eq. 3 note p11 (+-20 %)")
a(id="LSW-02", claim="VDD_SW rise 10-90 %, R76/R77/C89, EN_SW at 3.31 V, case a", kind="sim", bench="lsw_on_a.cir", meas="t_rise_a",
  min="1.44m", max="2.16m", unit="s", source="R-V3-39: tRISE 1.8 ms +-20 % (SLVSBE9E Eq. 3 p11)")
a(id="LSW-03", claim="VDD_SW rise with EN_SW at its lowest high level (P6 leakage 1 uA)", kind="sim", bench="lsw_on_a_enlow.cir", meas="t_rise_enlow",
  min="1.44m", max="2.16m", unit="s", source="R-V3-39: tRISE 1.8 ms +-20 %; TCA6408A SCPS192E p7 IIH 1 uA")
a(id="LSW-04", claim="VDD_SW slew at turn-on within the SHT4x supply slew limit", kind="sim", bench="lsw_on_a.cir", meas="dvdt_a",
  max="20000", unit="V/s", source="SHT4x v7.3 Table 4 p9: VDD,slew max 20 V/ms")
a(id="LSW-05", claim="S12 supply rise 0.2 V to 3.05 V at switch-on (PSUP)", kind="sim", bench="lsw_on_a.cir", meas="psup_a",
  min="1u", max="10m", unit="s", source="S12 PSP15871 Rev 4 p5: PSUP 1 us to 10 ms")
a(id="LSW-06", claim="Peak U25 current at switch-on, case a", kind="sim", bench="lsw_on_a.cir", meas="ipk_a",
  max="3", unit="A", source=f"{DS} p3: IQ1(on) 3 A continuous at TJ 105 C")
a(id="LSW-07", claim="Peak U25 current at switch-on, case b (all eight on VDD_SW)", kind="sim", bench="lsw_on_b.cir", meas="ipk_b",
  max="3", unit="A", source=f"{DS} p3: IQ1(on) 3 A continuous")
a(id="LSW-08", claim="+3.3V at U4 during switch-on from the low static corner, case a", kind="sim", bench="lsw_on_a.cir", meas="vu4_low_a",
  min="3.0", unit="V", source="ESP32-C5-MINI-1 v1.4 Table 6-2 p32: VDD33 3.0 V min")
a(id="LSW-09", claim="+3.3V at U4 during switch-on from the low static corner, case b", kind="sim", bench="lsw_on_b.cir", meas="vu4_low_b",
  min="3.0", unit="V", source="ESP32-C5-MINI-1 v1.4 Table 6-2 p32: VDD33 3.0 V min")
a(id="LSW-10", claim="S12 supply rise 0.2 V to 3.05 V at board power-up (EN_SW tracks +3.3V)", kind="sim", bench="lsw_powerup.cir", meas="psup_pu",
  min="1u", max="10m", unit="s", source="S12 PSP15871 Rev 4 p5: PSUP 1 us to 10 ms")
a(id="LSW-11", claim="VGS of U25's PFET at the lowest +3.3V and resistor corners", kind="calc",
  expr="VFB*(1+R22_fb/R24_fb)*k_ll*R76/(R76+R77)", min="3.0", unit="V",
  source=f"{DS} p5: RQ1(on) 44/77 mOhm specified at VGS -3 V (the row R-V3-39 quotes); Eq. 1 p10; TPS63802 p6 VFB +-1 %, p7")
a(id="LSW-12", claim="U25 junction temperature at the summed peak load, case a", kind="calc",
  expr="Ta_max + (I_sht_heat_max+I_s12_pk+I_gnss_max+I_sgp_max+I_spl_max+I_cn3_max)**2*Rq1_max*RthJA_u25", max="105", unit="C",
  source=f"{DS} p4: TJ 105 C max recommended, RthetaJA 105 C/W; loads: SHT4x v7.3 p9, S12 PSP15871 p3, TAU1113 p8, SGP41 v1.0 p5")
a(id="LSW-13", claim="U25 junction temperature at the summed peak load, case b", kind="calc",
  expr="Ta_max + (I_sht_heat_max+I_s12_pk+I_gnss_max+I_sgp_max+I_spl_max+I_cn3_max+I_exp_max+I_acc_max)**2*Rq1_max*RthJA_u25", max="105", unit="C",
  source=f"{DS} p4; plus TCA6408A SCPS192E p7, LIS2DH12 Rev 6 Table 12 p17")
a(id="LSW-14", claim="S12 supply at the lowest +3.3V with every switched load at its peak", kind="calc",
  expr="VFB*(1+R22_fb/R24_fb)*k_ll - (I_sht_heat_max+I_s12_pk+I_gnss_max+I_sgp_max+I_spl_max+I_cn3_max)*(Rq1_max+R_s12_path)", min="3.05", unit="V",
  source="S12 PSP15871 Rev 4 p3 and p5: VBB 3.05 V min; SLVSBE9E p5 RQ1(on)")
a(id="LSW-15", claim="No negative spike on VDD_SW at turn-off: -(VOUT - R2) at its most negative", kind="sim", bench="lsw_off_a.cir", meas="vneg_mag",
  max="0.1", unit="V", source=f"{DS} p3: VOUT with reference to pin R2, -0.1 V min")
a(id="LSW-16", claim="EN_SW high while U17 P6 is an input (power-up, reset, before firmware)", kind="calc",
  expr="VFB*(1+R22_fb/R24_fb)*k_ll*(1-R77/(R76+R77)) - (IIH_P6+I_onoff_lk)*R33_pu - 1.0", min="0", unit="V",
  source=f"{DS} Eq. 5 p12: VIH(on) > 1.0 V + IQ2 x R2; TCA6408A SCPS192E p7 IIH 1 uA")
a(id="LSW-17", claim="EN_SW low when U17 P6 drives low against R33", kind="calc",
  expr="VOL_P6_10mA*(VFB*(1+R22_fb/R24_fb)/R33_pu)/10e-3", max="0.2", unit="V",
  source=f"{DS} Eq. 6 p12 and p5: VIL 0.2 V at 85 C; TCA6408A SCPS192E p7 VOL")
a(id="LSW-18", claim="Rail state at power-up, with U17 in reset, before firmware, in deep sleep", kind="review",
  source="TCA6408A SCPS192E p1, p21 (POR: all ports inputs), p5 (RESET); ESP32-C5 chip v1.5 Table 2-1 p20 (GPIO27 IE, WPU); R-V3-52",
  done="load-switch sim agent 2026-11-30: P6 is an input after POR and while ~RESET is low, so R33 holds EN_SW high and VDD_SW is ON (LSW-16, lsw_powerup.cir). IO27 has its pull-up from reset and R60 (on VDD_EXP = +3.3V via JP7) holds EXP_RST high, so U4 resets do not reset U17: a rail switched off stays off through a U4 reset or a watchdog reset until firmware writes P6 or pulses EXP_RST. In deep sleep U17 keeps P6 as last written (JP7 on +3.3V). If firmware enables IO27's pull-down in sleep, EXP_RST sits at 3.3 x 45k/145k = 1.02 V, at U17's VIL (0.3 x VCCI = 0.99 V): undefined; keep IO27 without pull-down.")
a(id="LSW-19", claim="Case b: the rail can be held off with U17 on VDD_SW", kind="calc",
  expr="VFB*(1+R22_fb/R24_fb)*k_ll - IIH_P6*R33_pu", max="0.2", unit="V",
  source=f"{DS} Eq. 6 p12 (VIL(off) 0.2 V); TCA6408A SCPS192E Figure 8-2 p19 (P-port: ESD diode to GND only); R-V3-52")
a(id="LSW-20", claim="Case a, awake: VDD_SW falls below 0.2 V with the rail off (S12 SDV)", kind="sim", bench="lsw_bf_a_awake.cir", meas="vsw_min_a_awake",
  max="0.2", unit="V", source="S12 PSP15871 Rev 4 p5: SDV 0.2 V max, PSINT 10 ms; note 3: else reset may not be performed")
a(id="LSW-21", claim="Case a, awake: VDD_SW below 0.3 V with the rail off (GNSS power-off)", kind="sim", bench="lsw_bf_a_awake.cir", meas="vsw_min_a_awake",
  max="0.3", unit="V", source="TAU1113 Tuya 2025-02-24 p23 (printed 21): VDD and IO power below 0.3 V at power-off")
a(id="LSW-22", claim="Case a: SHT4x SDA/SCL above its VDD with the rail off", kind="sim", bench="lsw_bf_a_awake.cir", meas="vpin_sht_a_awake",
  max="0.3", unit="V", source="SHT4x v7.3 Table 6 p10: any pin VSS-0.3 V to VDD+0.3 V (absolute maximum)")
a(id="LSW-23", claim="Case a: S12 SDA/SCL above its VBB with the rail off", kind="sim", bench="lsw_bf_a_awake.cir", meas="vpin_s12_a_awake",
  max="0.3", unit="V", source="S12 PSP15871 Rev 4 p5 (4.1): RxD/SDA, TxD/SCL -0.3 V to VBB+0.3 V (no absolute maximum table)")
a(id="LSW-24", claim="Case a: injection into SGP41 SDA/SCL with the rail off", kind="review",
  source="SGP41 v1.0 Table 5 p7: no pin voltage or current rating (only latch-up 100 mA, JESD78 class II)", done="")
a(id="LSW-25", claim="Case a: injection into SPL07 SDA/SCL with the rail off", kind="review",
  source="SPL07-003: no datasheet in documents/ (documents/README.md section 3)", done="")
a(id="LSW-26", claim="Case a: GNSS RXD1/TXD1 pin voltage with the rail off", kind="sim", bench="lsw_bf_a_awake.cir", meas="vgio_a_awake",
  max="3.6", unit="V", source="TAU1113 Tuya 2025-02-24 p16 (printed 14), Table 5: VImax 3.6 V")
a(id="LSW-27", claim="Case a: current into GNSS RXD1 (U0TXD via R74) with the rail off", kind="review",
  source="TAU1113 Tuya 2025-02-24 p16-p18: no input or injection current rating with VDD off (VIH max = VDD, Table 7)", done="")
a(id="LSW-28", claim="EEPA (S12 pin 6 to U4 IO9) with the rail off", kind="review",
  source="ESP32-C5 chip v1.5 Table 2-1 p19: GPIO9 'IE' after reset, no pull",
  done="load-switch sim agent 2026-11-30: IO9 is an input without pull after reset, so nothing drives EEPA while the rail is off. If firmware enables IO9's weak pull-up (45 kOhm), it feeds S12 pin 6: up to (3.3 - 0.6 - V_SW)/45k, about 20 uA. Keep IO9 without pull while VDD_SW is off.")
a(id="LSW-29", claim="Case a, awake: extra +3.3V current with the rail off vs. the idle it saves", kind="sim", bench="lsw_bf_a_awake.cir", meas="ibf_a_awake",
  max="68u", unit="A", source="idle saved: SGP41 v1.0 p5 34 uA + SHT4x v7.3 p9 0.08 uA + S12 PSP15871 p3 34 uA (GNSS VCC standby and SPL07 not given)")
a(id="LSW-30", claim="Case a, deep sleep: extra +3.3V current with the rail off vs. the idle saved", kind="sim", bench="lsw_bf_a_sleep.cir", meas="ibf_a_sleep",
  max="68u", unit="A", source="idle saved: SGP41 v1.0 p5 34 uA + SHT4x v7.3 p9 0.08 uA + S12 PSP15871 p3 34 uA")
a(id="LSW-31", claim="Case a, deep sleep: VDD_SW falls below 0.2 V with the rail off (S12 SDV)", kind="sim", bench="lsw_bf_a_sleep.cir", meas="vsw_min_a_sleep",
  max="0.2", unit="V", source="S12 PSP15871 Rev 4 p5: SDV 0.2 V max")
a(id="LSW-32", claim="Case a, awake: I2C high level with the rail off, against U4 VIH", kind="sim", bench="lsw_bf_a_awake.cir", meas="sda_margin_a_awake",
  min="0", unit="V", source="ESP32-C5-MINI-1 v1.4 Table 6-3 p32: VIH 0.75 x VDD")
a(id="LSW-33", claim="Case a, deep sleep: I2C high level with the rail off, against U4 VIH", kind="sim", bench="lsw_bf_a_sleep.cir", meas="sda_margin_a_sleep",
  min="0", unit="V", source="ESP32-C5-MINI-1 v1.4 Table 6-3 p32: VIH 0.75 x VDD")
a(id="LSW-34", claim="Case b: LIS2DH12 SDA/SCL above its Vdd_IO with the rail off", kind="sim", bench="lsw_bf_b_awake.cir", meas="vpin_acc_awake",
  max="0.3", unit="V", source="LIS2DH12 Rev 6 Table 9 p15: Vin -0.3 V to Vdd_IO+0.3 V")
a(id="LSW-35", claim="Case b: current into U17 SDA clamp with the rail off", kind="sim", bench="lsw_bf_b_awake.cir", meas="id_u17_sda_awake",
  max="20m", unit="A", source="TCA6408A SCPS192E p5: IIOK SDA (VO > VCCI) 20 mA")
a(id="LSW-36", claim="Case b, awake: extra +3.3V current with the rail off vs. the idle saved", kind="sim", bench="lsw_bf_b_awake.cir", meas="ibf_b_awake",
  max="71u", unit="A", source="as LSW-29 plus TCA6408A 1 uA (SCPS192E p7) and LIS2DH12 2 uA at 1 Hz (Rev 6 Table 12)")
a(id="LSW-37", claim="Case b, awake: VDD_SW falls below 0.2 V with the rail off (S12 SDV)", kind="sim", bench="lsw_bf_b_awake.cir", meas="vsw_min_b_awake",
  max="0.2", unit="V", source="S12 PSP15871 Rev 4 p5: SDV 0.2 V max")
a(id="LSW-38", claim="U25 off-state leakage with R1 = 100 kOhm", kind="review",
  source=f"{DS} p5 ILOAD (specified with R1 = 10 kOhm only, note 1) and p11 note (higher R1 may raise it)", done="")
a(id="LSW-39", claim="GNSS backup supply at or above its main supply while VDD_SW is on", kind="calc",
  expr="V_bak - VFB*(1+R22_fb/R24_fb)", min="0", unit="V",
  source="TAU1113 Tuya 2025-02-24 p22 (printed 20): a separately supplied AVDD_BAK must be >= the main voltage")
a(id="LSW-40", claim="GNSS reset held 10 ms after both supplies come up at first power-on", kind="review",
  source="TAU1113 Tuya 2025-02-24 p22 (printed 20) 5.2.1: PRRSTX active > 10 ms after backup and main reach their minimum; U18 pin 9 is not connected (IN/sch.net)", done="")
a(id="LSW-41", claim="Peak dissipation in U25's PFET during the switch-on ramp, case b", kind="sim", bench="lsw_on_b.cir", meas="pq_pk_b",
  max="0.857", unit="W", source=f"{DS} p3: PD 1190 mW at TA 25 C with TJ 150 C and RthetaJA 105 C/W, i.e. (150 - 60)/105 = 0.857 W at Ta_max 60 C")
a(id="LSW-42", claim="Peak dissipation in U25's PFET during switch-off at the heater load, case a", kind="sim", bench="lsw_off_a.cir", meas="pq_pk_off",
  max="0.857", unit="W", source=f"{DS} p3: PD 1190 mW at TA 25 C, TJ 150 C, RthetaJA 105 C/W: 0.857 W at Ta_max 60 C; p12 note (saturation region heats the switch)")

# ---- 2026-12-01: rows that no longer apply are kept, marked superseded (kind 'review', so the checker shows the
# reason instead of re-running a bench for a circuit that is no longer built). Their last result on board
# 8c3e6696 is read from assert_check_2026-11-30.txt.
HERE = os.path.dirname(os.path.abspath(__file__))
LAST = {}
for ln in open(os.path.join(HERE, "assert_check_2026-11-30.txt")):
    # fixed columns of assert_check.py: status 2-9, id 10-20, kind 21-27, claim 28-74, measured 75-111, limit 112-134
    if ln[10:14] == "LSW-":
        measured, limit = ln[75:111].strip(), ln[112:134].strip()
        if ln[21:27].strip() == "review":
            measured, limit = ("review open, nothing recorded" if ln[2:9].strip() == "GAP" else "review signed"), ""
        LAST[ln[10:20].strip()] = (ln[2:9].strip(), measured + (f" against {limit}" if limit else ""))
SENS = ("since 2026-12-01 (board 842d8600) JP1-JP4 and JP6 have pad 1 (the bridged side) on +3.3V: the SGP41, SHT4x, "
        "SPL07, S12 and CN3 pin 5 no longer sit on VDD_SW; only the GNSS (JP5) does")
CASEB = "case b (all eight jumpers on VDD_SW) is not built (review R-11); since 2026-12-01 only JP5 has pad 1 on VDD_SW"
SUPERSEDED = {
    "LSW-02": SENS + "; the rise with the new load is LSW-53 (GAP until measured, review R-09)",
    "LSW-03": SENS + "; replaced by LSW-53",
    "LSW-04": SENS + "; the SHT4x slew limit no longer applies, and no part now on VDD_SW gives one (TAU1113: none; U27: no datasheet)",
    "LSW-05": SENS + "; the S12 supply no longer ramps with VDD_SW",
    "LSW-06": SENS + "; replaced by LSW-51 (GNSS-only load)",
    "LSW-07": CASEB + "; replaced by LSW-51",
    "LSW-08": SENS + "; replaced by LSW-52",
    "LSW-09": CASEB + "; replaced by LSW-52",
    "LSW-10": SENS + "; at board power-up VDD_GPS still follows +3.3V (finding N6)",
    "LSW-12": SENS + "; replaced by LSW-57 (GNSS at its 200 mA maximum)",
    "LSW-13": CASEB + "; replaced by LSW-57",
    "LSW-14": SENS + "; the GNSS supply at the lowest +3.3V is LSW-58",
    "LSW-15": SENS + " (the SHT4x heater was the turn-off load); replaced by LSW-55",
    "LSW-19": CASEB,
    "LSW-20": SENS + "; no I2C pull-up reaches VDD_SW now; replaced by LSW-44 and LSW-45 (VDD_GPS < 0.3 V)",
    "LSW-21": SENS + "; replaced by LSW-44 and LSW-45",
    "LSW-22": SENS + " (the SHT4x pins and supply are both on +3.3V)",
    "LSW-23": SENS + " (also withdrawn by review R-08: VBB + 0.3 V is a recommended condition)",
    "LSW-24": SENS + " (the SGP41 pins and supply are both on +3.3V)",
    "LSW-25": SENS + " (the SPL07 pins and supply are both on +3.3V)",
    "LSW-26": "since 2026-12-01 RXD1 sits behind D9 with R79 to VDD_GPS, and TXD1 drives U27 (Ioff); replaced by LSW-46",
    "LSW-27": "since 2026-12-01 U0TXD reaches U18 RXD1 only through D9, reverse-biased when U0TXD is high; replaced by LSW-46 and LSW-48",
    "LSW-28": SENS + " (EEPA, S12 pin 6, no longer meets an unpowered part)",
    "LSW-29": SENS + "; replaced by LSW-47",
    "LSW-30": SENS + "; replaced by LSW-47 (U0TXD high is also the worst case in deep sleep)",
    "LSW-31": SENS + "; replaced by LSW-45",
    "LSW-32": SENS + " (no I2C part on VDD_SW: the bus is not loaded by an off rail)",
    "LSW-33": SENS + " (no I2C part on VDD_SW)",
    "LSW-34": CASEB,
    "LSW-35": CASEB,
    "LSW-36": CASEB,
    "LSW-37": CASEB,
    "LSW-39": "since 2026-12-01 U9 is TPS7A0233P (3.3 V); replaced by LSW-61 (normal cell) and LSW-62 (low cell)",
    "LSW-41": CASEB + "; replaced by LSW-54",
    "LSW-42": SENS + " (the SHT4x heater was the load); replaced by LSW-56",
}
for r in A:
    if r["id"] in SUPERSEDED:
        st, val = LAST.get(r["id"], ("?", "?"))
        r["was_kind"] = r["kind"]
        r["kind"] = "review"
        r["superseded"] = "2026-12-01"
        r["last_result"] = f"{val} ({st}) on board 8c3e6696, 2026-11-30"
        r["claim"] = "SUPERSEDED: " + r["claim"]
        r["done"] = f"SUPERSEDED 2026-12-01, not evaluated: {SUPERSEDED[r['id']]}. Last result: {r['last_result']}."
    if r["id"] == "LSW-11":
        r["min"] = "2.5"
        r["source"] = (f"{DS} p5: RQ1(on) 50 typ / 85 mOhm max at VGS -2.5 V, the row that covers VGS 2.5-3.0 V; Eq. 1 p10; "
                       "TPS63802 p6 VFB +-1 %, p7. Limit replaced 2026-12-01 as review R-08 asked (it was 3.0 V, the test condition of "
                       "the -3 V row: FAIL 2.995 V); same check as review REV-02")
    if r["id"] == "LSW-18":
        r["done"] += (" 2026-12-01 (board 842d8600): unchanged; only the GNSS is behind U25 now, so after a U4 reset a GNSS "
                      "switched off stays off until firmware writes P6.")
    if r["id"] == "LSW-40":
        r["source"] += ("; 2026-12-01: user decision, PRRSTX stays not connected and the load switch power-cycles the GNSS "
                        "(Tuya p22 5.4: power-up executes a reset). At cell insertion both supplies still rise together "
                        "without PRRSTX: GO firmware can power-cycle the GNSS once after first boot (LSW-43 timing)")

# ---- 2026-12-01: new rows, board 842d8600 ----
TAU = "TAU1113 Tuya 2025-02-24"
P33 = "(VFB*(1+R22_fb/R24_fb)+IFB_u8*R22_fb)*k_reg_u8"   # +3.3V set point, as pdn-3v3 PDN-01
a(id="LSW-43", claim="VDD_GPS below 0.3 V t_off_fw after EN_SW low, datasheet sequence (power-down command first), worst-case capacitors",
  kind="sim", bench="lsw_off_g_pd.cir", meas="v_gps_toff_pd", max="0.3", unit="V",
  source=f"{TAU} PDF p23 (printed 21) 5.2.2: VDD, AVDD_BAK (if powered off) and IO power below 0.3 V before the next power-on; t_off_fw is the proposed firmware off time")
a(id="LSW-64", claim="U18 RXD1 below 0.3 V t_off_fw after EN_SW low, datasheet sequence, worst-case capacitors (D9 leakage into R79)",
  kind="sim", bench="lsw_off_g_pd.cir", meas="v_rxd1_toff_pd", max="0.3", unit="V",
  source=f"{TAU} PDF p23 5.2.2: IO power below 0.3 V before the next power-on; D9 leakage assumed (I_d9_r)")
a(id="LSW-44", claim="VDD_GPS below 0.3 V t_off_fw after EN_SW low, switched off while tracking (21 mA until it stops)",
  kind="sim", bench="lsw_off_g.cir", meas="v_gps_toff_trk", max="0.3", unit="V",
  source=f"{TAU} PDF p23 5.2.2 (0.3 V); TAU1113 p8 21 mA; stop voltage assumed (V_gnss_off)")
a(id="LSW-45", claim="VDD_GPS settles below 0.3 V with the rail off (U25, D9, U27 leakage; U0TXD high; U0RXD pull-up on)",
  kind="sim", bench="lsw_bf_g.cir", meas="v_gps_floor", max="0.3", unit="V",
  source=f"{TAU} PDF p23 5.2.2: VDD below 0.3 V; leakages: TPS27081A p5 (U25), assumed for D9 and U27 (no datasheets)")
a(id="LSW-46", claim="U18 RXD1 (pin 3) below 0.3 V with the rail off, U0TXD high (D9 reverse leakage into R79)",
  kind="sim", bench="lsw_bf_g.cir", meas="v_rxd1_floor", max="0.3", unit="V",
  source=f"{TAU} PDF p23 5.2.2: IO power below 0.3 V; PDF p25: with the main power off, cut the serial port or make it high impedance with a pull-down")
a(id="LSW-47", claim="Extra +3.3V current with the rail off, against the GNSS current that switching off saves",
  kind="sim", bench="lsw_bf_g.cir", meas="ibf_g", max="16m", unit="A",
  source=f"{TAU} PDF p21 Table 9: 16 mA typ, the lowest VDD running current; extra = U25 leakage + R33 + D9 reverse + U27 Ioff")
a(id="LSW-48", claim="D9 RB751V40 reverse leakage at VR 3.46 V up to Ta 60 C is at most 1.7 uA (3.3 uA if nothing else leaks): keeps LSW-45/46 under 0.3 V",
  kind="review", source="no RB751V40T1G datasheet in documents/ (CHANGES-2026-12-01 item 3); both limits are bisections in gps_off_sweep.txt (the other leakages at their stated values, or zero)",
  done="")
a(id="LSW-49", claim="U27 SN74AUP1G34 Ioff at Y (VCC 0 V, Y 3.3 V) is at most 2.5 uA (7.4 uA if nothing else leaks): keeps LSW-45/46 under 0.3 V",
  kind="review", source="no SN74AUP1G34 datasheet in documents/ (CHANGES-2026-12-01 item 4); both limits are bisections in gps_off_sweep.txt",
  done="")
a(id="LSW-50", claim="VDD_BAK (U18 AVDD_BAK, always on from U9) cannot hold up VDD_GPS through the module with the rail off",
  kind="review", source=f"{TAU} PDF p27 8.1 note: 'There is no diode between AVDD_BAK and VDD inside the module'; PDF p22 5.1: with VDD off, RTC and BBR run from AVDD_BAK; PDF p17 Table 6: PRRSTX/PRTRG are in the AVDD_BAK domain (both not connected)",
  done="load-switch sim agent 2026-12-01: the datasheet states no internal diode between AVDD_BAK and VDD and describes no other path, so VDD_BAK does not feed VDD_GPS by design. Any leakage from AVDD_BAK to VDD is not given: with R80 51K, a leak from AVDD_BAK into VDD must stay under 6.1 uA if nothing else leaks, or 1.3 uA with the other leakages at their stated values, for VDD_GPS and RXD1 to fall below 0.3 V (gps_off_sweep.txt; 15 uA, the whole backup current, would hold VDD_GPS at 0.90 V). Measure VDD_GPS with the rail off on the first board.")
a(id="LSW-51", claim="Peak U25 current at switch-on, GNSS-only load", kind="sim", bench="lsw_on_g.cir", meas="ipk_g",
  max="3", unit="A", source=f"{DS} p3: IQ1(on) 3 A continuous at TJ 105 C")
a(id="LSW-52", claim="+3.3V at U4 during switch-on from the low static corner, GNSS-only load", kind="sim", bench="lsw_on_g.cir", meas="vu4_low_g",
  min="3.0", unit="V", source="ESP32-C5-MINI-1 v1.4 Table 6-2 p32: VDD33 3.0 V min")
a(id="LSW-53", claim="VDD_SW rise 10-90 % against R-V3-39, GNSS-only load (simulated 1.12 ms at EN_SW 3.31 V, 1.70 ms at 2.2 V)",
  kind="review", source="R-V3-39: tRISE 1.8 ms +-20 % (SLVSBE9E Eq. 3 p11); benches lsw_on_g.cir (t_rise_g), lsw_on_g_enlow.cir; the U25 model is outside its fit at R2 = 10k (review R-09), so the row waits for a measurement",
  done="")
a(id="LSW-54", claim="Peak dissipation in U25's PFET during the switch-on ramp, GNSS-only load", kind="sim", bench="lsw_on_g.cir", meas="pq_pk_g",
  max="0.857", unit="W", source=f"{DS} p3: PD 1190 mW at TA 25 C, TJ 150 C, RthetaJA 105 C/W: (150 - 60)/105 = 0.857 W at Ta_max 60 C")
a(id="LSW-55", claim="No negative spike on VDD_SW at turn-off with the GNSS load: -(VOUT - R2) at its most negative", kind="sim", bench="lsw_off_g.cir", meas="vneg_mag_g",
  max="0.1", unit="V", source=f"{DS} p3: VOUT with reference to pin R2, -0.1 V min")
a(id="LSW-56", claim="Peak dissipation in U25's PFET during switch-off with the GNSS tracking", kind="sim", bench="lsw_off_g.cir", meas="pq_pk_off_g",
  max="0.857", unit="W", source=f"{DS} p3, p4: 0.857 W at Ta_max 60 C; p12 note (saturation region heats the switch)")
a(id="LSW-57", claim="U25 junction temperature with the GNSS at its maximum operating current (200 mA)", kind="calc",
  expr="Ta_max + I_gnss_icc**2*Rq1_max*RthJA_u25", max="105", unit="C",
  source=f"{DS} p4: TJ 105 C max recommended, RthetaJA 105 C/W; p5 RQ1(on) 85 mOhm max at -2.5 V; {TAU} PDF p19 Table 8 ICCmax 200 mA")
a(id="LSW-58", claim="GNSS supply VDD_GPS at the lowest +3.3V with the GNSS at 200 mA", kind="calc",
  expr=f"{P33} - I_gnss_icc*(Rq1_max+R_path_sw_g+R_gps_path)", min="2.0", unit="V",
  source=f"{TAU} PDF p19 Table 8: VDD 2.0 V min, ICCmax 200 mA; +3.3V as pdn-3v3 PDN-01 (TPS63802 p6, p7); {DS} p5")
a(id="LSW-59", claim="R80 draws 65 uA (62-69 uA over the corners) whenever the GNSS rail is on: against a standby budget",
  kind="review", source="checks.md 'Every part' (always-connected paths against the standby requirement); no standby or battery-life requirement exists (review REV-17, SPEC-SHEET section 11)",
  done="")
a(id="LSW-60", claim="R80 dissipation at the highest +3.3V (R79 carries less: at most VDD_GPS minus D9's drop)", kind="calc",
  expr=f"({P33})**2/R80_dis", max="62.5m", unit="W",
  source="assumed rating: 0402 thick-film 1/16 W at 70 C (Yageo RC0402 datasheet not in documents/); +3.3V as PDN-01")
a(id="LSW-61", claim="GNSS backup VDD_BAK (U9 3.3 V) at or above its main supply VDD_GPS, cell above U9's dropout", kind="calc",
  expr=f"V_bak3 - ({P33} - I_gnss_drop*(Rq1_typ+R_path_sw_g+R_gps_path))", min="0", unit="V",
  source=f"{TAU} PDF p22 (printed 20) 5.1: a separately supplied AVDD_BAK must be >= the main voltage; TPS7A02 SBVS277C p6 (+-1.5 %); +3.3V as PDN-01")
a(id="LSW-62", claim="Same at the lowest cell while +3.3V is on (U9 in dropout: VDD_BAK = Pack+ less 15 uA x RDS(on))", kind="calc",
  expr=f"min(V_bak3, V_UVP - I_bak*R_DO9) - ({P33} - I_gnss_drop*(Rq1_typ+R_path_sw_g+R_gps_path))", min="0", unit="V",
  source=f"{TAU} PDF p22 5.1; TPS7A02 SBVS277C p6 (VDO 270 mV at 200 mA, VOUT 3.3-5.0 V), Eq. 1 p19; Pack+ at U3's hardware cut (V_UVP)")
a(id="LSW-63", claim="VDD_BAK at its highest against the TAU1113 backup supply maximum", kind="calc",
  expr="V_bak3", max="3.63", unit="V",
  source=f"{TAU} PDF p16 Table 5 (AVDD_BAK -0.5 to 3.63 V absolute maximum) and PDF p19 Table 8 (3.63 V max); TPS7A02 SBVS277C p6")

data = {"block": "load_switch",
        "note": "Values with a REF-style name are checked against blocks/load_switch.json; the others are named with a suffix because they are drawn outside the block specs. 'sources' gives each value's origin. 2026-12-01: design = board 842d8600, root schematic abdac7e8 (only the GNSS behind U25). Rows with a 'superseded' field no longer apply to that design: they keep their claim, limit, bench and 'last_result' (board 8c3e6696) for history, and are kind 'review' so the checker shows the reason instead of evaluating them; count them apart from the live rows.",
        "values": V, "sources": S, "assertions": A}
json.dump(data, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "load-switch.json"), "w"), indent=1, ensure_ascii=False)
print(len(V), "values,", len(A), "assertions")

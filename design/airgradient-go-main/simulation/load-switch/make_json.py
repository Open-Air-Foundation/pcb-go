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
v("V_bak", "2.8 1.5%", "U9 TPS7A0228: 2.8 V +-1.5 % (SBVS277C p1, R-V3-49)")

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
data = {"block": "load_switch",
        "note": "Values with a REF-style name are checked against blocks/load_switch.json; the others are named with a suffix because they are drawn outside the block specs. 'sources' gives each value's origin.",
        "values": V, "sources": S, "assertions": A}
json.dump(data, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "load-switch.json"), "w"), indent=1, ensure_ascii=False)
print(len(V), "values,", len(A), "assertions")

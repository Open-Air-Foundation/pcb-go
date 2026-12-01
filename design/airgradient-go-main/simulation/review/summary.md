# Cross-area review of the GO main 3.1 electrical simulations

**Design:** branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`.
**Scope:** the eight areas under `design/airgradient-go-main/simulation/`.
**Reviewer:** an agent that did not design or simulate any of it.

> **This file is the reviewer's working log, kept as evidence.** It is written for whoever re-checks the simulations, not as the place to read the results. For what to decide, set and measure, read [`../README.md`](../README.md) and each area's bottom line. Corrections made after the review, 2026-12-01: R-01's "within 30 mV" holds at equal loads only (see the note in R-01); R-02's "always-on source ≥ 3.31 V" is too low, since the backup must stay at or above the GNSS main supply at every corner, up to 3.46 V; PDN-07's corner is also kept out of reach by GO firmware's ship mode below 2.9 V (`firmware-core-go` `products/go/main/go_power.h:427`).

**Reproduction.** `assert_check.py`, run on copies of all eight areas, gives the stated tally: 347 assertions, 250 PASS, 67 FAIL, 30 GAP.

**Re-run benches** (on copies):
- `pdn_tx.cir`, in four variants;
- `nand_cs_edge.cir`, with extra measures.

**Written:**
- `review.json` (22 assertions);
- `rev_pdn_tx.cir`, `rev_nand_cs.cir` (review copies of area benches);
- `review.values.inc`, written by `assert_check`.

No area folder was touched.

**Headline.** Of the 67 FAILs:
- **8 rest on a wrong limit or condition, and should be withdrawn:** LSW-11, SIF-19, SIF-21, USB-10, LSW-23, ANA-BZ-06, ANA-LED-03, PDN-07.
- **7 rest on an assumed or out-of-range model, and should be GAP until data exists:** LSW-02, ANA-BZ-02, USB-33/34/35, BUS-73/74.
- **4 are for a jumper configuration that is not built** (case b): LSW-19, 34, 36, 37.
- **The rest stand.**

Two problems no area raised to its real weight:
- **TAU1113 backup rule.** Its backup supply must be at or above its main supply. VDD_BAK is 2.8 V against a 3.31 V main.
- **Switched rail cannot be switched off.** Two independent models agree on it. That defeats R-V3-39 and R-V3-52.

> **Orchestrator's check (2026-11-30).** The datasheet lines behind the main corrections were opened again with `pdftotext`, and each says what the review states:
> - TAU1113 PDF p22: backup "greater than or equal to" the main voltage; PRRSTX held more than 10 ms.
> - W25N512GV RevC p60: VIOT −2.0 to VCC+2.0 V for under 20 ns.
> - TPS27081A SLVSBE9E p5: RQ1(on) row at VGS −2.5 V, 85 mΩ maximum.
> - HYG-8503A: "Current Consumption (mA/max.) 120 at Rated Voltage".
> - SGP41 v1.0: operating temperature range −20 to +55 °C; recommended −10 to 50 °C (Table 4).
> - SLUSEG4C p11: IVBUS_OCP is 108 % of IINDPM.
> - R-V3-50: BSMD1206L-350 Imax 50 A.
>
> The netlist facts behind the main area findings were also confirmed from `sch.net`:
> - R26/R30 4.7K from +3.3V to SDA/SCL, with U10, U12, U13, U14, CN3 on the bus;
> - R74 from U0TXD to U18.3;
> - C5/C10 from BAT+ to SRN/SRP;
> - R16 20K at Q1's gate, and C20 47 µF on +5V;
> - R23 1K from BUZZ to Q4's base.

---

## 1. Findings, most severe first

| ID | Area and assertion | Evidence | What it does to the board | Severity | Recommended action |
|---|---|---|---|---|---|
| R-01 | load-switch LSW-20/21/29–33 (F1, F2, F4); buses-levels BUS-16/17/20 (F2) | **Rail off.** With U25 off, VDD_SW is back-fed to 1.70–2.00 V (sweep 1.45–2.72 V). It is fed by R26/R30 4.7K through the ESD diodes of U10, U12, U13 and U16, and by U0TXD through R74. Limits: S12 SDV 0.2 V (PSP15871 p5), TAU1113 0.3 V (Tuya PDF p23). **Bus level.** SDA/SCL idle at 2.28 V (2.03–2.53 V), under U4's VIH of 2.48 V (MINI-1 v1.4 Table 6-3 p32) and U17's 2.32 V (0.7·VCCI). **Independent check.** At the same loads, buses-levels' own bench agrees within 30 mV (load-switch §4b). Its static bounds are 0.74 V with the GNSS running and 3.03 V only if nothing starts; the 2.28 V figure above comes from the GNSS starting and stopping on the back-fed rail. **Current.** 1.84 mA awake and 0.39 mA asleep, against 68 µA saved. | **The parts are not switched off.** The S12 may skip its POR: EN is tied to its own rail through R44, so there is no other reset. The GNSS cycles start/stop. Sleep current is higher with the rail off than on. **The LP core loses the bus.** With the rail off it cannot reach U17 to turn the rail back on. That recovery was the stated reason for R-V3-52. Only the HP core, through EXP_RST on IO27 (an HP pad), can recover. LP-core offline mode (R-LP-01) and "rail off" cannot coexist. The board works if firmware never switches VDD_SW off. | **stop** for the R-V3-39/R-V3-52 feature (not for the board). The areas said fix. | Decide before fab. **Option 1:** bus isolation for the switched parts, e.g. a second TMUX121 with EN on EN_SW (CHANGES-v3 §6), plus a discharge path on VDD_SW. **Option 2:** declare that firmware never switches VDD_SW off, and drop the LP-core rationale. Either way: U0TXD low or input before any switch-off. Bench: VDD_SW, SDA, SCL with the rail off, U0TXD high and low. |
| R-02 | load-switch LSW-39 (F5); review REV-01, REV-18 | **Opened TAU1113 PDF p22 (printed 20) §5.1:** "If the AVDD_BAK needs to be supplied separately, please make sure the voltage is greater than or equal to the main voltage." VDD_BAK = U9 2.8 V ±1.5 % (2.758–2.842 V). VDD_GPS = +3.3V through U25 (3.21–3.46 V). Margin −0.36 to −0.71 V (REV-01 FAIL). Not checked by R-V3-49, which checked only 1.8–3.63 V, and not in CHANGES-v3 §6. **Also §5.2.1:** PRRSTX must be held more than 10 ms after both supplies, "please connect … PRRSTX to the Host". U18 pin 9 is not connected, PRTRG went in R-V3-53, and VDD_SW cannot reach 0.3 V when off (R-01). | **Backup rule.** Not described in the datasheet. Possible effects: current from VCC into V_BCKP and U9's output; lost RTC/BBR data, so hot starts fail. **Reset.** Firmware has no way to reset or truly power-cycle the receiver. | **fix** (agree). This is new: it is not in the requirements. | Ask Allystar what the rule protects. If it is binding, V_BCKP must never sit below VCC. One way is AVDD_BAK tied to the main supply, as the datasheet note allows, at the cost of backup with the rail off. Another is an always-on source ≥ 3.31 V. Consider routing PRRSTX to a free U17 port (P0 is free since R-V3-53). |
| R-03 | battery F8 | Protection item, kept in the internal report, not in this public repository. | — | **fix (decide)** | — |
| R-04 | analog-discretes ANA-TH-07 (F4); review REV-11 | **Board temperature.** 59.1–67.6 °C while charging at 2 A in a 45 °C room (flat-plate, no enclosure). **Limits.** ANA-TH-07 judged it against SGP41's recommended 50 °C (Table 4 p6). The datasheet's absolute operating range is −20 to +55 °C (Table 5 p7), so the board also exceeds that (REV-11 FAIL). The S12 limit of 60 °C is an accuracy limit (PSP15871 p3 note 1). | The gas sensor runs outside its absolute operating range while charging warm, not only outside its accuracy range. | **fix (decide)**: understated. | Measure U10, U16 and U5 in the closed enclosure during a 2 A charge (CHANGES §6 already lists it). Set a charging-ambient limit or a thermal fold-back of the charge current. |
| R-05 | all areas | **Firmware and data-flash settings decide many verdicts, and no requirement records them:** <br>- **Gauge undervoltage cut.** UV Prot Threshold ≥ 2.80 V with a 1 s delay (SLUUAX0C p60). Without it, PDN-07's corner is reachable. <br>- **Gauge thresholds.** OV/UV data flash and Shutdown V (BAT-20/21/23). <br>- **OTG minimum.** VBAT_OTG_MIN (BAT-43/44). Setting it to 1 moves the OTG exit to 2.3–2.5 V, at or below the hardware UVP. With the SPS30 back on, REV-03's corner reads 1.001 (re-run). <br>- **Charger TS.** TS_TH4_TH5_TH6 and TS_ISET_WARM (USB-24/25). <br>- **Charger input limit.** IINDPM: see R-06. <br>- **Accelerometer.** CTRL_REG0 = 0x90; the SA0 pull-up draws 143 µA until written (BUS-68, LIS2DH12 p21 note 1). <br>- **Drive strengths.** IO15/IO26 at 10 mA, IO7/IO23/IO25 at ≤ 20 mA (SIF F1, F2, F6). <br>- **Expander and I2C.** U17 P0/P7 as outputs; I2C at ≤ 90 kHz (BUS F4). <br>- **Watchdog.** Feed at ≤ 429 s. <br>- **Sleep pulls.** No pull-down on IO27 and no pull on IO9 in sleep. | **On default settings the unit:** <br>- charges up to 60 °C; <br>- lets the cell reach 4.39–4.45 V if VREG is ever set wrong; <br>- draws 143 µA more in standby; <br>- can brown out near empty if the UV threshold is lowered. | **fix** (documentation and firmware) | Add a "firmware and data-flash requirements" table to `requirements.md`, one row per setting above, each citing the assertion that depends on it. |
| R-06 | usb-input USB-34 (F1), F3, F4; review REV-14, REV-15 | **Input over-current threshold.** IVBUS_OCP is 108 % of the IINDPM register and drives PMID_GD low (SLUSEG4C p11, §8.3.10.2.7 p34). USB-34 judged only the ILIM pin's 0.9 V level. That is valid while IINDPM sits at its POR value of 3200 mA (REG0x06). **Proposed fixes.** F3 (IINDPM 500 mA) puts the threshold at 0.54 A. F4 (2.2 A) puts it at 2.38 A. **Missing check.** R-V3-19's "Wi-Fi TX bursts while charging at 2 A must not trip PMID_GD" is in no area's benches. | If firmware follows F3 or F4, Q1's switch-on into C20 and the SPS30, or a TX burst at the input limit, can drop PMID_GD. Each drop power-cycles the SPS30. | **fix** (missing check; bench gate) | Re-run `pmid_usb.cir` with IVBUS_OCP = 1.08 × IINDPM for each proposed IINDPM. Do R-V3-19's bench test on a v2 board (with R35 lifted) before choosing F3 or F4. |
| R-07 | pdn-3v3 PDN-07 (F1, rated fix) | **Reproduced 1.085.** Three errors in the corner: <br>- **SPS30 cannot be on.** The SPS30 (0.47 W) is on at a 2.41 V cell, but OTG stops below VBAT_OTGZ 2.7–2.9 V (SLUSEG4C p9; REV-04: 2.488/2.7 = 0.92). Fixing this alone gives 0.986. <br>- **Wrong sense point.** The UVP is applied at the cell terminal with F2, Q6 and the cell-return copper after it. The gauge compares BAT with VSS on BAT− (SLUSBV9D pin table, Fig 19), so the terminal sits 17 mV higher. Both corrections give **0.940** (REV-03, `rev_pdn_tx.cir`); U19 then carries 2.30 A. <br>- **Unreachable corner.** The default firmware UV of 2.80 V with a 1 s delay opens DSG first (SLUUAX0C p60); pdn's own sweep gives 0.51–0.61 there. <br>Fig 10-2 is a typical curve (MODE = High; read-off checked, it is correct). | No brown-out on the default configuration. The margin is thin and rests on a typical curve; the SHT4x heater (see R-12) would take back about 0.09. | **note**: overstated, withdraw the FAIL. | Record UV Prot Threshold ≥ 2.8 V (R-05). Scope +3.3V during TX plus buzzer at a 2.8 V cell through 0.15 Ω. |
| R-08 | Wrong limits: LSW-11, SIF-19, SIF-21, USB-10, LSW-23, ANA-BZ-06, ANA-LED-03 | **LSW-11.** TPS27081A p5 gives RQ1(on) at −2.5 V, 85 mΩ max. VGS of 2.91–3.15 V is above that row (REV-02 PASS). The 3.0 V limit is a test condition. <br>**SIF-19/21.** W25N p60 also gives VIOT −2.0 to VCC + 2.0 V for < 20 ns. The overshoot is +0.68 V for 0.39 ns and the undershoot −0.68 V for 0.19 ns (REV-05/05b/05c PASS). It happens only at 40 mA drive. <br>**USB-10.** It compares a TVS clamp (10 V typ, TPD1E05U06 p7) with VDD33's supply rating. No TVS can meet that. USB-11, the residual current through R28, is the meaningful check, and it passes (0.85 A against 1.33 A). <br>**LSW-23.** S12 "VBB + 0.3 V" sits in §4.1 recommended conditions. The absolute maximum is ±15 mA input current (§4.4 p6), met at about 50 µA (BUS-21). <br>**ANA-BZ-06.** The 132 mA limit comes from the HYG-8503A's "120 mA max current consumption", an ammeter (average) figure, but it is compared with the instantaneous 198 mA peak. The average is 92 mA nominal and 122 mA at the 3.41 V / 13 Ω corner. <br>**ANA-LED-03.** VSAT 0.35 V is specified at 20 mA (LP5036 p8); Fig 7 p10 shows the knee near 0.2–0.25 V at 5–10 mA. | None. These FAILs inflate the tally and hide the real ones. The functional parts of LSW-23 and ANA-BZ-06 stay under R-01 and C-02. ANA-LED-02 (max-Vf bin) fails at any VSAT. | **note** | Replace the limits as stated. REV-02 and REV-05 are written. ANA-BZ-06 should check the average against 120 mA. |
| R-09 | Model-driven: LSW-02, ANA-BZ-02, USB-33/34/35, BUS-73/74 | **LSW-02.** The Q2 fit (VTO 0.09 V, KP 1.35 mA/V²) gives about 255 Ω at VGS 3 V, against RQ2(on) of 2.3 Ω typ / 6.2 Ω max (p5). At R2 = 10 kΩ it runs Q2 at a tenth of its fitted current. Neither 1.10 ms nor the 1.37 ms bracket is supported. <br>**ANA-BZ-02.** hFE 85 is assumed; the SS8050-G (C164886) datasheet is not on file. At hFE 160 the coil gets 2.95 V. <br>**USB-33/34/35.** Q1's Cgs and Cgd and the OTG loop (20 kHz) are assumed. The area says it is "v2's circuit unchanged", and v2 is in production. <br>**BUS-73/74.** They assume a 50 % duty counted from release. The C5 master timing is not on file. The shortfall is 23 ns of 4 µs. | **LSW-02:** none either way (2.4 V/ms against 20 V/ms; 81 mA inrush). **ANA-BZ-02:** possibly a quieter buzzer. **USB-33/34/35:** unknown until v2 is measured. **BUS-73/74:** possibly rare misreads, fixed at 90 kHz. | **note.** These should be GAP, not FAIL. | Measure tRISE. File the SS8050-G datasheet, or measure VCE while buzzing. Scope PMID, +5V, VBUS and PMID_GD on a v2 board before any Q1 change. Scope SCL. |
| R-10 | battery BAT-42 (PASS) | **Capability rule.** "2 A × VIN / 2.3 V" has no datasheet basis below VIN;LOAD of 2.3 V, which is given at TJ 25 °C (SLVSEU9D p6). Fig 10-2 gives 1.23 A at 1.8 V where the rule gives 1.57 A (27 % optimistic). **Load.** 0.811 A is the stale R-V3-13 figure; pdn uses 0.929 A with the 0.25 A buzzer. | **Operating point:** at BAT-41's 2.136 V the two agree (1.83 A against 1.86 A), so no verdict flips. **Margin contradiction:** battery reports 2.3× margin where pdn reports about 1.0× for the same converter. | **note** | Use Fig 10-2 and pdn's I_33. |
| R-11 | load-switch LSW-19, 34, 36, 37 (case b) | All eight jumpers on VDD_SW is not the built configuration: JP7 and JP8 are bridged 1-2 to +3.3V (netlist, R-V3-40). R-V3-52 already says JP7 must stay on +3.3V. | None as built. | **note** | Keep these as warnings, not FAILs. |
| R-12 | Missing checks (no area owns them) | **CAP1203 supply:** VDD 3.0 V min (DS00001572B Table 2-2), against +3.3V at CN2 during the low-corner TX dip of about 3.11 V. That is about 4 % margin, unasserted. <br>**SHT4x heater:** 100 mA max (v7.3 Table 4 p9). It is in load-switch's budget (LSW-12/14) but not in pdn's I_33. <br>**Deep-sleep budget:** no requirement and no summed figure (REV-17). <br>**BQ25628 component ranges** (SLUSEG4C 7.3 p7–8): unasserted until now. REV-06 to REV-10 pass. CSYS is 21 µF against 20 µF min, only by counting C66 at U19. <br>**Soft start:** VDD_SW's 14.4 µF bank charges inside U8's soft start at power-up (load-switch N6). It is not in boot-clocks' 35–80 µF ramp. <br>**Gauge bus-free time:** tBUF 66 µs (SLUSBV9D 6.21 p11), a firmware timing item. <br>**ESD on SW1/SW2 and CN3:** not reviewed by any area. <br>**RF rows** from checks.md: module antenna keep-out, GNSS match. <br>**Capacitor voltage ratings:** no row; by BOM inspection the lowest is 2.9×. | Each is low risk by inspection, but nothing covers them. | **note** | Add rows. The BQ25628 rows are in review.json. Add the SHT4x heater to pdn's I_33, or make "no heater near empty" a firmware rule. |
| R-13 | buses-levels BUS-05/06/09/10 (F1) | The limit is valid by the documents. BQ27742 6.21 p11 is its only I2C table: tR 300 ns alongside 400 kHz values. CAP1203 Table 2-2 p8 gives tRISE 300 ns for fSMB 10–400 kHz. Measured: 720 ns. | Possible gauge and touch read errors, unlikely with Schmitt inputs at 100 kHz. | **fix** as a bench gate (agree, low physical risk) | Scope at U3 and CN2; read through a cold soak. |

### Cross-area contradictions

| ID | Shared figure | What the areas say | Better founded, and why | Effect |
|---|---|---|---|---|
| C-01 | **+3.3V range and dip** | **Range:** pdn 3.207–3.463 V (PDN-01); usb-input 3.46 V max; analog-discretes and boot-clocks ±3 %; buses-levels ±2 % (3.244–3.376 V); si-fast 3.31 V only. **Dip at U4:** pdn 92 mV (worst corner); analog-discretes 50 mV; R-V3-13 150 mV; load-switch < 1 mV (no loop). | **pdn**: FB, resistor and IFB tolerances come from the datasheet. | **BUS-31** margin falls from 4 % to 1.6 % (REV-12 PASS). **ANA-SW-06** 0.386 V against 0.4 V (REV-13 PASS). No flips. |
| C-02 | **Buzzer current** | **pdn and analog-discretes:** 0.25 A peak at 2.7 kHz (198 mA nominal, 135–250 mA over corners). **Battery:** a 0.811 A rail total carrying 132 mA. | **analog-discretes' bench**, which uses the coil resistance from the datasheet (p2). | Battery's BAT-40/41/42 load is stale. No flip. |
| C-03 | **VDD_SW rise** | **Load-switch:** 1.13 ms, an unsupported model (R-09); at power-up 0.37 ms, because C89 holds the gate at VOUT and slew control is inactive. **boot-clocks, SPEC-SHEET §6, R-V3-39:** 1.8 ms, including at power-up. | **Load-switch's power-up mechanism** (physical). The steady-state value is unproven in both. | The VDD_SW bank charges inside U8's soft start (R-12). |
| C-04 | **VDD_SW at power-up** | All areas: ON (LSW-18, BOOT-24). | Consistent. | — |
| C-05 | **VDD_SW and bus level when off** | **Load-switch:** rail 1.70–2.00 V, bus 2.28 V. **buses-levels:** static bounds of 3.03 V (nothing started) and 0.74 V (GNSS running). **boot-clocks BOOT-10:** "pins clamp near 0.6 V". **BUS-20:** rail at 0 V, giving 11× over the limit. | **Load-switch**: per-part start voltages and GNSS hysteresis, cross-checked within 30 mV. BUS-20's 11× and BOOT-10's 0.6 V assume a 0 V rail the board never reaches. | All agree the bus is below VIH and the parts are back-powered. The SHT4x sits 0.46–0.64 V over VDD, against 0.3 V. |
| C-06 | **Jumpers** | All areas: JP1–JP6 on VDD_SW, JP7/JP8 on +3.3V, pads 1-2 bridged. | Consistent with the netlist and R-V3-40. | — |
| C-07 | **F1/F2 temperature and hold** | **Board rise:** 14–26 K (usb-input, from R-V3-50); 14–23 K (battery); 14.1–22.6 K (analog-discretes). **Hold at the hot point:** <br>- usb-input: 2.45 A at 60 °C, while USB-16 itself says 71 °C; <br>- battery: 2.29 A at 68 °C, by linear extrapolation from 50/60 °C; <br>- analog-discretes: 2.185 A at 68 °C, from a 2.10 A point at 70 °C that comes from Reports `parts_budget.py`. It is cited as R-V3-50, which does not state it. | **None is verifiable**: the datasheet is not on file. Analog-discretes' figure is the most conservative and claims a table source. **All three ignore** that the hold is a one-hour rating, while a charge from empty is longer (R-V3-42/50 warning 4). | **Ratios:** F2 0.84–0.92; F1 sustained 0.77–0.86. No flips. REV-16. |
| C-08 | **Copper resistances** | **pdn** (DC solver on the snapshot): Pack+ 12.66, BAT+_RS 4.64, GND return 2.57, U19→U8 3.59, PMID 28.4 mΩ. **Battery** (2026-11-24 summary, older board): 11.6, 4.3, 1.8, 3.4 mΩ. **usb-input:** PMID 16 mΩ, tracks only. | **pdn**: it solves the current board. | BAT-43 moves about 4 mV. No flips. |
| C-09 | **Cell voltage at cut-off** | **pdn:** 2.408 V (UVP −30 mV, from the −5 to 50 °C row) at the cell terminal, with F2/Q6 after it. **Battery:** 2.438 V ±50 mV (−40 to 85 °C row), at the gauge's BAT–VSS. **Both:** firmware cut at 2.80 V. **U8 input at the cut:** pdn 1.945 V; battery BAT-41 2.136 V. | **Battery**, for the sense point and the wider row (the product range is unspecified). **pdn**, for Q3's on-resistance: VGS is about 2.0 V at the UVP, below the −2.5 V row, so battery's 23 mΩ is optimistic. | R-07. |
| C-10 | **OTG at cut-off** | **pdn:** SPS30 on at 2.41 V. **Battery:** OTG stops below 2.7–2.9 V. | **Battery** (SLUSEG4C p9). | R-07. |
| C-11 | **I2C bus capacitance** | **buses-levels:** 100–181 pF. **R-V3-51:** 98–154 pF. **ANA-CO-09:** uses 154 pF. | **buses-levels**: field solve, plus UM10204's 10 pF per unspecified pin. | ANA-CO-09 goes from 693 to about 800 ns, still under 1 µs (CO block not fitted). |
| C-12 | **U8 capability** | **pdn:** Fig 10-2. **Battery:** linear rule. | **Fig 10-2.** | R-10. |
| C-13 | **USB lines** | **Zdiff:** 91.3–94.7 Ω (si-fast) against 88 Ω (usb-input's basis). **Line capacitance:** 0.122 against 0.14 pF/mm. **Capacitance limit:** 20 pF (SIF-42) against 100 pF (USB-12), both quoting "USB 2.0 Table 7-7". | **si-fast's field solve.** One of the two table quotes is wrong; the specification is not on file. | Both pass. |
| C-14 | **Ambient** | **pdn and load-switch:** 60 °C on battery. **analog-discretes:** 50 °C on battery, 45 °C charging. | **Undefined:** SPEC-SHEET §11 does not specify a device range. | U8 TJ 94 against 79 °C, both pass. A device range is needed. |

---

## 2. Area findings re-examined

| Area finding | Verdict | Reason |
|---|---|---|
| pdn F1 (PDN-07) | overstated | R-07: 0.940 at a corrected corner, and the corner is unreachable on default data flash. |
| pdn N1 (PDN-22) | confirmed, note | The limit is correct: 2.5 A continuous, 4 A for 1 ms at 2 % duty (SLVSG04 p4). It reads 2.30 A at REV-03. |
| pdn N2–N5 | confirmed | PDN-25 rests on a rule of thumb (PWR-52), not a rating. |
| load-switch F1, F2, F4 | confirmed; F1/F4 understated | R-01. Two independent models agree. The current figures depend on assumptions (sweep 73 µA–2.7 mA). |
| load-switch F3 | partly | The SHT4x limit is valid (v7.3 Table 6 p10). The S12 limit is the wrong type (R-08). |
| load-switch F5 | confirmed | I opened Tuya p22; R-02. |
| load-switch N1 / N2 | confirmed as notes | N1's model is unsupported (R-09). LSW-11 should not FAIL (REV-02). |
| usb-input F1 | unproven | Assumed Q1 and boost loop; unchanged v2 circuit in production. Measure v2 first; R-06 adds the IINDPM coupling. |
| usb-input F2 | confirmed (firmware) | Opened SLUSEG4C p13: TS thresholds as cited. |
| usb-input F3 | confirmed (product decision) | Its fix interacts with F1 through IVBUS_OCP (R-06). |
| usb-input F4 | overstated → note | The input limit is reached only during peaks; the PTC responds over minutes. Sustained ratio 0.77–0.86. |
| usb-input F11 (USB-10) | wrong limit | R-08. |
| battery F1 (BAT-03) | overstated → note plus scope | Unclamped model, under 1 µs. The same model gives v2 5.6–6.3 V at every cold insertion, and v2 is in the field. Do not leave TI's §8.2.3.2 topology on model evidence alone. |
| battery F2, F3 | confirmed (data flash) | Opened SLUSBV9D p8 and SLUUAX0C p60. The cell specification gives only 4.20 ± 0.05 V and 2.50 V (p4). |
| battery F4 | confirmed, with a caveat | VBAT_OTG_MIN = 1 brings back the SPS30 load at the UVP corner (R-05). |
| battery F5, F6, F7 | agree (notes) | BAT-13 is the forward drop of a diode at 0.35 µA. BAT-26: the charger's ceiling of 2.11 A protects the cell. |
| battery F8 | understated → fix | R-03 (internal report). |
| si-fast F1 | overstated → note | The SSD1680 limit is valid (Table 10-1 p40), but the model omits the COG/ITO series resistance; the 20 mA result spans +0.26 to +0.78 V over the assumed flex. 10 mA drive is free anyway. |
| si-fast F2 | wrong limit | R-08 (VIOT). |
| buses-levels F1 | confirmed limit, modest risk | R-13. |
| buses-levels F2 | confirmed | R-01. |
| buses-levels F3 | confirmed (firmware) | LIS2DH12: "write 90h in CTRL_REG0". |
| buses-levels F4 | overstated → note | Assumed master timing (R-09). |
| analog F1 | confirmed for the max-Vf bin (cosmetic) | LED-03 is overstated (R-08). |
| analog F2 | overstated → GAP | Assumed hFE (R-09). The cheap fix (R23 330R) is still sensible. |
| analog F3 | confirmed | Battery has not adopted it (C-02). |
| analog F4 | confirmed; understated for the SGP41 | R-04. |
| analog F5 (ANA-CO-10) | note | The CO block is not fitted; this is a process instruction for when it is. |
| boot-clocks N-1 to N-7 | agree | BOOT-10/27 mechanism contradictions (C-03, C-05) change no verdict. |

---

## 3. `assert_check.py review.json --blocks ../../blocks`

```
  FAIL    REV-01     calc   GNSS backup supply VDD_BAK at or above the ma… -533.2 mV [-705.5 mV … -364.7 mV]    ≥ 0 V
  FAIL    REV-11     calc   SGP41 board temperature while charging at 2 A… 63.35 C [59.11 C … 67.59 C]          ≤ 55 C
  GAP     REV-14     review USB in, after firmware lowers IINDPM (usb-inp… —
  GAP     REV-15     review Wi-Fi TX burst plus buzzer while charging at … —
  GAP     REV-16     review F1/F2 hold current above 60 C and for a charg… —
  GAP     REV-17     review Board deep-sleep current, all always-on paths… —
  GAP     REV-18     review TAU1113 PRRSTX held active > 10 ms after both… —
  PASS    REV-02     calc   U25 Q1 VGS at the low +3.3V corner against th… 3.03 V [2.91 V … 3.154 V]            ≥ 2.5 V
  PASS    REV-03     sim    U8 output current over its typical capability… 940.3 m                              ≤ 1
  PASS    REV-03b    sim    U19 current peak in the same burst (REV-03 co… 2.3 A                                ≤ 2.5 A
  PASS    REV-04     calc   The charger's OTG boost is already off at the… 903 m [884.5 m … 921.5 m]            ≤ 1
  PASS    REV-05     sim    W25N /CS overshoot at 40 mA drive against the… 676.5 mV                             ≤ 2 V
  PASS    REV-05b    sim    Time /CS spends above VCC + 0.4 V per edge, 4… 391.5 ps                             ≤ 20 ns
  PASS    REV-05c    sim    W25N /CS undershoot at 40 mA against the tran… -676.4 mV                            ≥ -2 V
  PASS    REV-06     calc   BQ25628 SYS capacitance (C4 + C11 + C66, nomi… 21 µF                                20 µF … 500 µF
  PASS    REV-07     calc   BQ25628 PMID capacitance (C6 + C3, nominal) a… 10.1 µF                              ≥ 10 µF
  PASS    REV-08     calc   BQ25628 BAT capacitance (C22 + C35 on Pack+ =… 11 µF                                ≥ 10 µF
  PASS    REV-09     calc   L1 inductance over its tolerance inside the B… 1 µH [800 nH … 1.2 µH]               680 nH … 2.2 µH
  PASS    REV-10     calc   Charger switch-node (coil) current in the CHA… 2.95 A                               ≤ 3.5 A
  PASS    REV-12     calc   BUS-31 at PDN-01's rail corners: TAU1113 TXD … 1.056 [1.016 … 1.098]                ≥ 1
  PASS    REV-13     calc   ANA-SW-06 at PDN-01's rail corners: QON low t… 353.3 mV [320.7 mV … 386.3 mV]       ≤ 400 mV
TOTAL 22 assertions: 2 FAIL, 0 WARN, 6 GAP, 0 PENDING, 14 PASS
(REV-19, a protection check, is kept in the internal report; the public `review.json` holds 21 rows and 5 GAP.)
```

The source column is cut here; it is in full in `review.json`. Sim rows take values copied from `pdn-3v3.json` and `si-fast.json`, so the benches run on the areas' own numbers. The six GAPs are open review rows that need a document or a bench.

---

## 4. What could not be checked, and what would settle it

**Documents not on file:**
- **BHFUSE BSMD1206L:** hold above 60 °C and the trip curve. Settles C-07, REV-16 and the internal protection item.
- **Part datasheets:** XGL4020 Isat, L1 Isat, R32 rating, SS8050-G, SiA445EDJ, ZVN4106F, SI1308EDL, PMEG3005EL.
- **Standards:** USB 2.0 and Type-C, UM10204. Their limits were used as quoted (C-13 shows one quote is wrong).
- **Others:** SPL07-003 datasheet; the ESP32-C5 TRM (I2C master timing; 5 and 10 mA drive levels).

**Questions for makers:**
- **Allystar:** the reason for the AVDD_BAK ≥ VDD rule, whether PRRSTX is required, and the pin injection ratings.
- **Senseair:** EEPA level and polarity, and the COMSEL pull-up value.

**Behaviour only a bench settles:**
- **Switched rail off:** how the unpowered parts behave (start/stop voltages, bus level) with VDD_SW off.
- **Load switch:** U25 leakage at R1 = 100k, and tRISE at R2 = 10k.
- **Charger:** its input loop during TX bursts at the input limit (R-06).
- **Q1 switch-on:** on a v2 board.
- **Cell insertion:** U3 SRN–VSS at re-insertion.
- **Heat:** board and sensor temperatures in the enclosure during a 2 A charge.
- **Touch board supply:** the CAP1203 supply at CN2 during a TX dip.

**Pages not opened** (rows with margin ≥ 10 % or not fitted): CSD83325L SLPS494C (BAT-07 to 11, 15 to 18, 29 to 31), TPL5010 (BOOT-19/20), FC-135R (BOOT-13 to 18), TCA6408A, the Murata NTC table, TPS7A02, and ES1-CO (not fitted).

**Not re-run:** benches other than `pdn_tx.cir` (4 variants) and `nand_cs_edge.cir`.

*Written by the review agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

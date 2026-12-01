# analog-discretes: buzzer, LED driver, small switches, CO read-out, stress and temperature (GO main 3.1)

**Design.** Revision 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic `1039b1a5`. Inputs were the read-only snapshot of that commit.

## Bottom line (after the review)

- **Decide:** board heat while charging: in a 45 °C room a 2 A charge puts the board at 59-68 °C, past the gas sensor's absolute operating range (55 °C), not only its recommended 50 °C; measure in the closed enclosure, then set a charging-ambient limit or a thermal fold-back of the charge current (finding F4; ANA-TH-07, ANA-TH-08; review R-04: understated, the SGP41 leaves its absolute range). Green/blue LED colour on units that get high-Vf LEDs: a Vf bin, LED anodes on a rail of 3.7 V or more, or accept (finding F1, ANA-LED-02).
- **Set in GO firmware or gauge data flash:** nothing required; a charge-current fold-back in GO firmware (ESP32) if that is the choice for board heat (finding F4).
- **Measure on the first boards:** board and sensor temperatures in the closed enclosure during a 2 A charge (finding F4); Q4's VCE while buzzing at 3.21 V, or file the SS8050-G datasheet (finding F2, ANA-BZ-02); green/blue Vf on 10 LEDs (finding F1); Q5's peak current during an ePaper refresh on a v2 board (ANA-SW-05).
- **Changed by the review:** ANA-BZ-06: withdrawn — an average 120 mA rating was compared with an instantaneous peak; ANA-LED-03: withdrawn — VSAT is specified at 20 mA, the LEDs run at 7.35 mA (review R-08, wrong limits).
- **Changed by the review:** ANA-BZ-02: now GAP until measured — Q4's hFE of 85 is assumed, its datasheet is not on file (review R-09, model-driven).
- **Fine:** the buzzer's average current and IO8's drive, the LED current and driver temperature, red LED headroom, every junction temperature (charger U5 up to 115 °C against 120 °C, N1), fuse hold currents, the small-switch levels, and the CO read-out's range, resolution and settling when fitted.
- **Count after the review:** 5 FAIL rows stand (= 3 problems: LED colour, ANA-LED-02; heat while charging, ANA-TH-07/08 and ANA-TH-15; CO leakage, ANA-CO-10; ANA-TH-15 and ANA-CO-10 count only if the CO read-out is fitted), 9 GAP. The tally line below is from before the review.

**Jumpers.** JP1–JP8 are all `SolderJumper-3_P0.9mm_Bridged12` (pads 1-2 joined), and that is what was simulated. None of them is in this area's supply paths: U20, the LEDs, U6 and Q7's gate are on `+3.3V`, and the CO read-out is on `VDD_BAK`.

**Not fitted.** The whole CO read-out is DNP: U11, U22, U23, R69, R71–R73, C76, C77, C79–C81. Every CO result is **for when it is fitted**.

**Result.** `python3 $S/assert_check.py analog-discretes.json --blocks ../../blocks` gives 47 rows: 8 FAIL, 0 WARN, 8 GAP, 0 PENDING, 31 PASS. Here `$S` is the ee-review skill's `scripts/` folder. The full table is in `assert_check.txt`.

## 1. What was simulated, on which model, and what each model cannot tell

### Buzzer: `buzzer.cir`, `buzzer_worst.cir`, `buzzer_sweep.py` (162 corners)
- **Model:** ngspice transient at 2.7 kHz, half duty (HYG-8503A p2).
- **Coil:** R 16 ± 3 Ω (p2) in series with `L_coil`. The datasheet gives no inductance, so L is assumed at 200 µH and swept from 50 µH to 1 mH.
- **Q4 and D6:** generic Gummel-Poon and Schottky models, because no datasheet is on file. hFE is swept over 85, 160 and 300 (assumed).
- **IO8:** a source at the rail behind 16.5 Ω, derived from IOH 40 mA at VOH ≥ 2.64 V (ESP32-C5-MINI-1 v1.4 Table 6-3 p32). At the worst corner it sits at the 0.8 × VDD floor.
- **+3.3V:** 3.21, 3.308 and 3.41 V (R-V3-13, U8 output raised to 3.31 V, +3.3V budget), as an ideal source.
- **It cannot tell:**
  - the diaphragm's back-EMF;
  - the real SS8050 hFE at 0.25 A, its VCEO and its storage time;
  - the rail's droop, which belongs to pdn-3v3.

### LEDs: `led_headroom.py`
- **Driver model:** I = I_set·(1 − e^(−3·VOUT/VSAT)). The current is 5 % down at VSAT, which is how SLVSEH1B p8 defines VSAT: typical 0.25 V, maximum 0.35 V at 20 mA. Fig 7 (p10) shows the knee no higher at 5–10 mA.
- **LED model:** the typical I-V curves read off the Tongjia figures (red p4, green and blue p5/p6), shifted to the min and max Vf bins of p3.
- **Anode voltages:** 3.16 (TX dip, R-V3-13), 3.21, 3.308 and 3.41 V, less 4.8 mV of copper (DC solver on the board dump).
- **It cannot tell:**
  - Vf's temperature coefficient (an assumed +70 mV line shows low temperature);
  - the true shape of a max-bin LED's curve below 20 mA.

### Thermal: `parts_budget.py` (port)
- **Operating points:** as in the 3.0 checks.
- **Copper:** from the 2026-11-24 power-path solver, `pp_run.py`, run on this board. Charging 0.178 W; on battery 0.036 W; battery-side copper 22 mΩ.
- **Junctions:** TJ = Ta + P·RthJA, with each part's RthJA and limit from its datasheet page.
- **Board mean rise:** heat / (h·2·36.8 cm²), with h from 16 (radiation included) down to 10 W/m²K (convection only).
- **Room temperature (ambient):**
  - 45 °C charging (cell charge limit) and 50 °C on battery (SGP41 limit), both from SPEC-SHEET.md §11;
  - 60 °C is printed as a sensitivity.
  - The board temperature is the room temperature plus the board's mean rise.
- **It cannot tell:**
  - the difference between JEDEC RthJA and this board;
  - hot spots;
  - the enclosure.

### CO read-out: `afe_sim.py` (port), `co_afe.cir`, `co_we_clearance.py`
- **Amplifier:** behavioural TIA, single pole, GBW 100 kHz (assumed).
- **Zero:** 0.2·VDD, with a 1.7 % mismatch against R72/R73 (R-V3-24, the CO read-out's filter and AIN3 zero: ±11 mV).
- **Sensor:** Cdl + Rs, swept from 10 µF to 10 mF; RE is held by an ideal A1.
- **Supply:** VDD_BAK = U9 2.8 V. A Pack+ dip reaches it attenuated by 55 dB (SBVS277C p6) or 30 dB (assumed, for fast edges).
- **Noise:** 3.4 µVpp at the sensor, the figure the 2026-11-10 script took from SNIS163B (not on file).
- **Leakage:**
  - the nearest copper to the WE side, found on the board dump with shapely;
  - surface resistance across the gap assumed at 1–100 GΩ.
- **It cannot tell:**
  - A1's own loop;
  - the real LMP91002 noise;
  - the sensor's capacitance;
  - the real surface resistance, which depends on cleaning and humidity.

## 2. Results

**Terms in this file**
- **Result:** simulated or calculated, not measured on a board.
- **Corner:** every tolerance pushed the bad way at once.
- **Headroom:** the voltage left at an LP5036 output pin: rail less the LED's Vf less the drop on the cathode line. The driver needs at least VSAT to give its set current.
- **VSAT:** the LP5036's output voltage at which the current is 5 % below its set value; 0.35 V maximum at 20 mA.
- **Vf bin:** the LED maker's sorting by forward voltage; the max-Vf bin is the highest Vf the LED datasheet allows.
- **hFE / forced beta:** a transistor's current gain / the IC:IB ratio the circuit imposes. The transistor saturates when the forced beta is well below hFE.
- **TX dip:** the drop of +3.3V while Wi-Fi transmits.
- **TREG:** the charger's thermal regulation point (120 °C); above it the charger lowers its current.
- **RthJA:** junction-to-ambient thermal resistance.
- **"Ambient" in ANA-TH-06 to ANA-TH-15:** the board temperature around the part: 45 °C room plus the board's mean rise while charging.
- **WE, VREF:** the CO sensor's working electrode, and the amplifier's reference pin on VDD_BAK.
- **ppm (CO):** parts per million of carbon monoxide; 0.1 ppm is the ES1's resolution. **t90:** time to 90 % of a step.
- **PSRR:** how much of a supply dip the LDO keeps from its output.
- **Bare number against "≤ 1" (PASS rows only):** one side of the check divided by the other; ANA-TH-10's 0.86 means 86 % of the fuse's hold current.
- **[ ]:** lowest to highest over all tolerances.

**Parts in this file**
- U5 BQ25628 (BQ25628RYKR, datasheet SLUSEG4C): battery charger; its losses heat the board while charging.
- U8 TPS63802 (TPS63802DLAR, SLVSEU9D): buck-boost converter that makes +3.3V.
- U19 LM66200 (LM66200DRLR, SLVSG04): switch that picks battery or USB power ahead of U8.
- U9 TPS7A0228 (TPS7A0228DQNR, TPS7A02 datasheet SBVS277C): 2.8 V LDO that makes VDD_BAK; supplies the CO read-out when fitted.
- U20 LP5036 (SLVSEH1B): LED driver for the four RGB LEDs. LED1–LED4 TJ-S1608SW6TDSLCCYRGB-A5 (Tongjia): the RGB LEDs. R49 10K sets their current.
- U6 HYG-8503A: magnetic buzzer. Q4 SS8050-G: NPN transistor that drives it; R23 1K: Q4's base resistor; D6 PMEG3005EL: the coil's turn-off diode.
- U4 ESP32-C5-MINI-1: the module; IO8 drives the buzzer, IO5 the charger's QON.
- Q1 SIA445EDJ: P-MOSFET that switches PMID to +5V for the SPS30 particle sensor. Q2 ZVN4106F (ZVN4106FTA): N-MOSFET that turns Q1 on from the charger's PMID_GD.
- Q3, Q6 CSD83325L (SLPS494C): MOSFET pairs in the battery path (Q3 the gauge's switch, Q6 reverse-battery protection).
- Q5 SI1308EDL: switch of the ePaper booster (L3 10 µH, R43 2.2 Ω). Q7 SI1308EDL: passes IO5 to the charger's QON pin.
- U10 SGP41: VOC/NOx gas sensor. U16 S12: CO2 sensor. U11 ES1-CO-100-01: CO sensor, not fitted.
- U22 LMP91002 (amplifier) and U23 ADS1115 (ADC): CO read-out, not fitted.
- Fuse F1 (USB input) and fuse F2 (battery): BSMD1206L-350 resettable fuses.
- L1 (charger inductor), L2 (U8 inductor), L3 (ePaper booster inductor), R32 (50 mΩ between U19 and U8), D3–D6 PMEG3005EL Schottky diodes.

| ID | Check | Result (sim/calc) | Limit | Source | Status |
|---|---|---|---|---|---|
| ANA-BZ-01 | Coil voltage, Q4 on, nominal (L 200 µH and hFE 160 assumed) | 3.155 V | 2–4 V | HYG-8503A p2 | PASS |
| ANA-BZ-02 | Is the buzzer (U6) driven hard enough at the worst corner: does its coil get at least 2 V while Q4 is on? (hFE 85 assumed, coil 13 Ω, +3.3V at 3.21 V, IO8 high at 0.8·VDD) | 1.759 V across the coil (Q4 not saturated) | 2–4 V operating voltage; below it the buzzer is quieter | HYG-8503A buzzer p2, p3 | FAIL — now GAP until measured (review R-09): hFE 85 is assumed, no SS8050-G datasheet on file; measure Q4's VCE while buzzing at 3.21 V or file the datasheet; R23 1K → 330R is cheap either way (finding F2) |
| ANA-BZ-03 | Does R23 drive Q4's base hard enough to saturate the SS8050-G? | IB 1.7–2.6 mA for IC up to 0.25 A: forced beta 65–135 (simulated) | hFE at 0.25 A well above 65–135 (not on file) | SS8050-G transistor (Q4): datasheet not on file | GAP — file the SS8050-G datasheet or measure VCE (finding F2) |
| ANA-BZ-04 | Does Q4 survive the turn-off spike with D6 clamping? | VCE 3.51–3.74 V at turn-off (simulated) | Q4's VCEO (not on file) | SS8050-G transistor (Q4), PMEG3005EL diode (D6): datasheets not on file | GAP — file the datasheets |
| ANA-BZ-05 | U6 has a turn-off path (D6 from Q4-C to +3.3V) | D6 anode on Q4's collector with U6, cathode on +3.3V; D6 carries 0.13–0.25 A peak after turn-off and VCE stays under 3.74 V | checked by eye (netlist) | IN/sch.net; buzzer_qon.csv | PASS |
| ANA-BZ-06 | Does the buzzer's peak current fit the +3.3V budget? | 198.3 mA peak (simulated, nominal); 92.3 mA average | ≤ 132 mA, the buzzer's share of the +3.3V budget (R-V3-13) | R-V3-13 budget; pp_run LOADS_33 | FAIL — withdrawn by the review (R-08): the 132 mA comes from the HYG-8503A's "120 mA max current consumption", an average figure, compared here with an instantaneous peak; the average is 92–122 mA; the 0.25 A peak is in pdn-3v3's transient and passes there |
| ANA-BZ-07 | Average buzzer current, nominal | 92.3 mA | ≤ 132 mA | R-V3-13 | PASS |
| ANA-BZ-08 | IO8 source current | 2.42 mA [2.09–2.78] | ≤ 40 mA | MINI-1 v1.4 Table 6-3 p32 | PASS |
| ANA-LED-01 | Full-scale current 105·0.7/R49 (±5 % in K) | 7.35 mA [6.91–7.80] | ≤ 11.25 mA | SLVSEH1B p8, p18; Tongjia p4–p6 derating at 60 °C | PASS |
| ANA-LED-02 | Do green and blue LEDs of the highest-Vf bin get their full current: is enough voltage left at the LED driver's (U20) output? (+3.3V at its tolerance, 0.214 Ω cathode line) | −13 mV [−113…+86] left at the output pin | ≥ 350 mV (VSAT); below it green and blue get less current: 11–12 % of 7.35 mA at 3.21 V, 36–40 % at the nominal rail | LP5036 LED driver (SLVSEH1B) p8; Tongjia RGB LED p3, p5/p6; R-V3-13 | FAIL — stands, cosmetic (review): on units that get high-Vf green/blue LEDs, green and blue are dimmer and mixed colours shift (finding F1) |
| ANA-LED-03 | Same as ANA-LED-02 with a typical LED (Vf 3.015 V at 7.35 mA) | 287 mV [187…386] | ≥ 350 mV (VSAT at 20 mA) | LP5036 LED driver (SLVSEH1B) p8; Tongjia RGB LED p5/p6 | FAIL — withdrawn by the review (R-08): VSAT 0.35 V is specified at 20 mA; at 7.35 mA the knee is about 0.2–0.25 V (LP5036 Fig 7 p10) |
| ANA-LED-04 | Red headroom, highest-Vf bin, low rail plus TX dip | 1.05 V [0.95…1.15] | ≥ 350 mV | same; Tongjia p4 | PASS |
| ANA-LED-05 | U20 VCC | 3.31 V [3.21…3.41] | 2.7–5.5 V | SLVSEH1B p7 | PASS |
| ANA-LED-06 | U20 junction (12 outputs on, rail high, lowest Vf) | 54.2 °C | ≤ 125 °C | SLVSEH1B p7 (RthJA 35.7), p8 | PASS |
| ANA-LED-07 | Power in one green/blue die, highest Vf | 25 mW | ≤ 108 mW | Tongjia p3 | PASS |
| ANA-LED-08 | LED current against derating at the local temperature while charging | 0.71 [0.60…0.83] | ≤ 1 | Tongjia p4–p6 | PASS |
| ANA-SW-01 | What Q2, Q5, Q7 switch, and their load current | Q2 turns Q1 on (PMID to +5V for the SPS30), load ≤ 0.43 mA; Q5 is the ePaper booster switch, its load is L3's peak current (ANA-SW-05); Q7 shifts QON, load 20 µA | checked by eye (netlist) | IN/sch.net; SLUSEG4C p16; GDEY p29 | PASS |
| ANA-SW-02 | PMID_GD sink current through R10 | 0.52 mA [0.50…0.55] | ≤ 6 mA | SLUSEG4C p7, p14 | PASS |
| ANA-SW-03 | Is Q2 (switches on the SPS30's 5 V) fully on at the VGS it gets? | VGS 4.4 V (the charger's REGN minimum) | the VGS at which its RDS(on) is specified (not on file) | ZVN4106F MOSFET (Q2): datasheet not on file | GAP — file the datasheet |
| ANA-SW-04 | Is Q7 (QON level shift) fully on at the VGS it gets? | VGS 2.89 V | the VGS at which its RDS(on) is specified (not on file) | SI1308EDL MOSFET (Q7): datasheet not on file | GAP — file the datasheet |
| ANA-SW-05 | Do Q5's gate drive and peak current stay within its limits? (ePaper booster, L3 10 µH, R43 2.2 Ω) | not judged | the SSD1680 gives no drive level or current threshold; Q5's and L3's ratings are not on file. The produced v2 uses the same Q5, L3 and R43 | SSD1680 ePaper controller Rev 0.14 silent; SI1308EDL (Q5), L3 datasheets not on file | GAP — scope GDR and R43 on a v2 board |
| ANA-SW-06 | QON low level through Q7 (Ron 0–2 kΩ assumed) | 0.351 V [0.321…0.381] | ≤ 0.4 V | SLUSEG4C p16; MINI-1 p32 | PASS |
| ANA-TH-01 | U5 junction at 45 °C, 0.79 W | 92.3 °C | ≤ 120 °C (TREG) | SLUSEG4C p11, p8 | PASS |
| ANA-TH-02 | U5 junction with the board rise | 110.6 °C [106.4…114.9] | ≤ 120 °C | same | PASS |
| ANA-TH-03 | U8 junction, 0.30 W, 50 °C plus rise | 78.6 °C | ≤ 125 °C | SLVSEU9D p5 | PASS |
| ANA-TH-04 | U19 junction, 84 mW | 63.9 °C | ≤ 125 °C | SLVSG04 p4, p5 | PASS |
| ANA-TH-05 | Q3/Q6 junction, 68 mW, with rise | 73.5 °C [69.3…77.7] | ≤ 150 °C | SLPS494C p1, p3 | PASS |
| ANA-TH-06 | U4 ambient while charging | 63.4 °C [59.1…67.6] | ≤ 85 °C | MINI-1 Table 6-2 p32 | PASS |
| ANA-TH-07 | Does the gas sensor (U10, SGP41) stay within its temperature range while charging? Board temperature = 45 °C room + the board's mean rise | 63.4 °C [59.1…67.6] | ≤ 50 °C recommended (SPEC-SHEET §11); its absolute operating range ends at 55 °C (Table 5 p7); past it the readings are out of spec | SGP41 gas sensor: SPEC-SHEET §11 (datasheet v1.0) | FAIL — stands, understated (review R-04): the board is also past the 55 °C absolute operating range (finding F4) |
| ANA-TH-08 | Does the CO2 sensor (U16, S12) stay within 60 °C while charging? Board temperature as ANA-TH-07 | 63.4 °C [59.1…67.6] | ≤ 60 °C, the S12's accuracy limit; past it CO2 readings are out of spec | S12 CO2 sensor: SPEC-SHEET §11 (PSP15871) | FAIL — stands; review R-04 notes that 60 °C is an accuracy limit (finding F4) |
| ANA-TH-09 | U6 buzzer ambient while charging | 63.4 °C | ≤ 80 °C | HYG-8503A p2 | PASS |
| ANA-TH-10 | Fuse F1 (USB input) at 1.89 A against hold at 68 °C (2.18 A) | 0.86 | ≤ 1 | R-V3-50 (fuses to BSMD1206L-350 for 2 A charge), BSMD1206L p3 | PASS |
| ANA-TH-11 | Fuse F2 (battery) at 2 A against hold at 68 °C | 0.92 | ≤ 1 | R-V3-50 | PASS |
| ANA-TH-12 | How hot does Q4 get while buzzing? | 15–109 mW in Q4 (simulated) | Q4's RthJA and TJ limit (not on file) | SS8050-G transistor (Q4): datasheet not on file | GAP — file the datasheet |
| ANA-TH-13 | Are L1, L2, L3, R32, Q1 and D3–D6 within their current and temperature ratings? | not judged | their ratings (not on file) | L1, L2, L3, R32, SIA445EDJ (Q1), PMEG3005EL (D3–D6): datasheets not on file | GAP — file the datasheets |
| ANA-TH-14 | Low-power ICs stay at the local ambient | each dissipates under 4 mW, so TJ is within 0.3 K of the board temperature (59–68 °C while charging); the limits read are 85 °C or more | checked by eye (parts_budget.txt) | parts_budget.txt | PASS |
| ANA-TH-15 | (when fitted) Does the CO sensor (U11, ES1) stay within 55 °C while charging? Board temperature as ANA-TH-07 | 63.4 °C [59.1…67.6] | ≤ 55 °C operating; past it the CO reading is out of spec | ES1 CO sensor V1.4 PDF p2 | FAIL — stands; counts only if the CO read-out is fitted (finding F4) |
| ANA-CO-01 | (when fitted) U22 supply VDD_BAK | 2.80 V [2.758…2.842] | 2.7–3.6 V | SBVS277C p1; LMP91002 part.md p4 | PASS |
| ANA-CO-02 | (when fitted) U23 supply | 2.80 V | 2.0–5.5 V | ADS1115 part.md p4 | PASS |
| ANA-CO-03 | (when fitted) largest AIN1−AIN3 | 0.771 V | ≤ 2.048 V | ES1 PDF p2, p4; R-V3-17 (CO sensor read-out, not fitted) | PASS |
| ANA-CO-04 | (when fitted) largest VOUT / VDD_BAK | 0.48 | ≤ 1 | ADS1115 part.md p4 | PASS |
| ANA-CO-05 | (when fitted) 1 LSB at 15 nA/ppm and −10 °C | 0.079 ppm | ≤ 0.1 ppm | ES1 PDF p2, p4 | PASS |
| ANA-CO-06 | (when fitted) Is the CO reading's noise below the resolution? | 0.02–0.87 ppm pp at the typical 30 nA/ppm, up to 3.9 ppm pp at the lowest sensitivity and −10 °C (from the 2026-11-10 noise figure) | no limit until the amplifier's noise is on file | LMP91002 amplifier (SNIS163B): not on file | GAP — file SNIS163B |
| ANA-CO-07 | (when fitted) t90 of a 10 ppm step | 46 ms | ≤ 30 s | ES1 PDF p2 (T90) | PASS |
| ANA-CO-08 | (when fitted) 150 mV Pack+ dip at 30 dB PSRR, peak | 0.048 ppm | ≤ 0.1 ppm | ES1 PDF p2; SBVS277C p6 | PASS |
| ANA-CO-09 | (when fitted) I2C rise time, 154 pF + 2×10 pF, 4.7K | 693 ns [686…700] | ≤ 1 µs | UM10204 Table 10; R-V3-51 (I2C pull-ups 4.7K, Standard-mode bus) | PASS |
| ANA-CO-10 | (when fitted) Does surface leakage from VDD_BAK (U22 pin 11, 0.131 mm from the WE pin) shift the CO reading by more than the sensor's resolution? | 0.034 ppm [0.018…0.34] at the lowest sensitivity and −10 °C, over 19 to 1 GΩ: 0.034 ppm at 10 GΩ (the middle of the assumed range), 0.34 ppm at 1 GΩ | ≤ 0.1 ppm (the ES1's resolution); crossed below about 3.4 GΩ | ES1 CO sensor V1.4 PDF p2, p4 | FAIL — only if the surface resistance falls toward 1 GΩ (flux residue, humidity); counts only if the CO read-out is fitted; the review rates finding F5 a note for hand-fitting |

ES1 page numbers are the PDF's: specifications on p2, temperature curve on p4. `part.md` calls these p1 and p3.
QON low has two figures: ANA-SW-06 (351 mV [321 … 381]) takes Q7's on-resistance as 0-2 kΩ (no SI1308EDL datasheet on file) and +3.3V at ±3 %; buses-levels BUS-62 (331 mV [324.4 … 337.6]) takes 1 Ω and ±2 %. Use ANA-SW-06 as the worst case; both are under 0.4 V.
I2C figures belong to buses-levels: ANA-CO-09 uses R-V3-51's 154 pF (434-700 ns), the routed bus there is 100-181 pF (394-727 ns); with U22 and U23 added the review puts ANA-CO-09 at about 800 ns, still under 1 µs (review C-11, which found three different bus capacitances).

## 3. Findings

**F1 (finding), ANA-LED-02 (ANA-LED-03 withdrawn), U20 OUT0–8 and OUT15–17: green/blue LED headroom. Severity: fix (decide). After the review: confirmed for the highest-Vf bin, cosmetic; ANA-LED-03 withdrawn (review R-08).**
- **Evidence:** the highest-Vf green/blue LED (3.4 V at 20 mA, Tongjia p3, about 3.32 V at 7.35 mA by the p5/p6 curve) leaves −0.11 to +0.09 V at the output pin over +3.3V's 3.21–3.41 V, against VSAT 0.35 V (SLVSEH1B p8). A typical LED leaves 0.19–0.39 V; the 0.35 V is specified at 20 mA, and at 7.35 mA the knee is about 0.2–0.25 V (Fig 7 p10), so typical LEDs are fine.
- **Model result** (`led_headroom.txt`):

  | Green/blue LED | 3.21 V | TX dip (3.16 V) | Nominal | 3.41 V |
  |---|---|---|---|---|
  | Typical | 82–90 % of 7.35 mA | 73–83 % | 92–97 % | — |
  | Max-Vf bin | 11–12 % | — | 36–40 % | 62–71 % |

  Red is at 100 % everywhere.
- **What it does to the product (cosmetic):** on units that get high-Vf green/blue LEDs, green and blue are dimmer and mixed colours shift: white turns reddish, and cyan and magenta shift toward red. On every unit, brightness and colour also follow the rail and dip with Wi-Fi TX. R-V3-23 (LED current lowered to 7.35 mA) cures this only for typical LEDs at the nominal rail.
- **Decide:**
  - specify a Vf bin for green/blue (≤ 3.0–3.1 V at 20 mA), or choose an RGB LED with lower Vf;
  - or move the anodes to a rail of 3.7 V or more. The max bin needs 3.56–3.66 V for 95 %, and OUTx takes 5.5 V (p7);
  - or accept the colour shift on those units.

**F2 (finding), ANA-BZ-02/03, Q4 base through R23: buzzer drive. Severity: fix. After the review: ANA-BZ-02 now GAP until measured (review R-09: hFE 85 is assumed); the cheap fix still makes sense.**
- **Evidence:** IB is 1.7–2.6 mA for up to 0.25 A of collector current, a forced beta of 65–135. With hFE 85 (an assumed low SS8050 class; datasheet not on file) and IO8 at 0.8·VDD:
  - VCE(on) 1.45–1.51 V;
  - coil 1.76–1.90 V, against 2 V minimum (HYG-8503A p2; p3 asks for a saturated transistor);
  - Q4 92–109 mW.

  At hFE 160 the coil has 2.95 V or more.
- **What it does to the product:** only if the real hFE at 0.25 A is near 85: a quieter buzzer on some units, and Q4 warm while it buzzes.
- **What to do:** measure Q4's VCE while buzzing at 3.21 V, or put the SS8050-G datasheet (LCSC C164886) on file and confirm hFE ≥ 150 at 0.25 A. R23 1K to 330R is cheap either way: at the same corner this gives IB 5.05 mA, forced beta 46, VCE 0.16 V and coil 3.05 V; IO8 sources 5–8 mA of its 40 mA.

**F3 (finding), ANA-BZ-06, buzzer current on +3.3V. Severity: fix (analysis). After the review: ANA-BZ-06 withdrawn (review R-08); what remains is a correction of R-V3-13's current budget.**
- **Evidence:** a 2.7 kHz pulse train peaking at 198 mA nominal, 135–250 mA over the corners, with an average of 55–122 mA. The rail current falls from its peak to about 0 within Q4's turn-off each cycle, because D6 then carries the coil current locally. R-V3-13's current budget and `pp_run` carry 132 mA as the buzzer's peak, taken from the HYG-8503A's "120 mA max current consumption", which is an average figure.
- **Now covered by pdn-3v3:** its transient includes the 0.25 A buzzer peak at 2.7 kHz on top of a Wi-Fi TX burst. Its PDN-07 showed that U8's 2 A rating holds only for an input of 2.3 V or more (about 1.0 A at 1.69 V); review R-07 withdrew PDN-07 because that corner cannot be reached: the gauge's UV cut at 2.80 V (data flash default) and GO firmware's ship mode below 2.9 V (`go_power.h:427`) stop the cell first.
- **What it does to the product:** nothing found. The +3.3V peak is up to 0.93 A rather than 0.81 A, and the rail holds in pdn-3v3's check.
- **What to do:** correct R-V3-13's current budget (the +3.3V load list in `design/requirements.md`): buzzer 0.25 A peak, 92–122 mA average. The battery area still uses the old 0.811 A total (review C-02, which found the buzzer current differing between areas).

**F4 (finding), ANA-TH-07/08/15, board heat while charging. Severity: fix (decide). After the review: understated (review R-04): the gas sensor also leaves its absolute operating range.**
- **Evidence:** a 2 A charge puts 1.66 W into the board sustained (1.92 W at the input limit). That is a mean rise of 14–23 K with h 16–10 and no enclosure. In a 45 °C room (the cell's charge limit) the board runs at 59–68 °C; this board temperature is what rows ANA-TH-06 to ANA-TH-15 call "ambient". Limits: SGP41 50 °C recommended and −20 to +55 °C absolute operating range (Table 5 p7); S12 60 °C (an accuracy limit); ES1 55 °C. The SGP41 stays within 50 °C only up to about 27–36 °C room temperature while charging.
- **What it does to the product:** while charging in a warm room the VOC/NOx sensor runs outside its absolute operating range, not only its accuracy range, and the VOC/NOx and CO2 readings are out of spec.
- **Decide:** first measure U5, U10 and U16 with thermocouples in the closed enclosure during a 2 A charge. Then a charging-ambient limit in SPEC-SHEET §11, or a thermal fold-back of the charge current in GO firmware (ESP32) (1.5 A gave 1.23 W in the 3.0 check), or a flag on readings taken while charging.

**F5 (finding), ANA-CO-10, U22.11 (VREF on VDD_BAK) beside U22.12 (WE), when fitted. Severity: fix. After the review: note, a process instruction for when the CO read-out is fitted.**
- **Evidence:** 0.131 mm on F.Cu (`co_we_clearance.json`); 2.24 V across the gap (VDD_BAK less the 20 % zero). At 10 GΩ, the middle of the assumed 1–19 GΩ: 0.034 ppm at the lowest sensitivity (15 nA/ppm) and −10 °C, inside the 0.1 ppm resolution (ES1 PDF p2). At 1 GΩ (flux residue, humidity): 2.24 nA, which is 0.34 ppm at the lowest sensitivity and −10 °C, or 0.075 ppm at the typical 30 nA/ppm. At the lowest sensitivity the limit is crossed below about 3.4 GΩ.
- **What it does to the product:** a CO zero that drifts with humidity after the sensor is fitted by hand.
- **What to do:** wash U22's area before fitting U11 (the sensor cannot be washed, per `part.md`), and keep flux away from U22.

**Notes (6):**
- **N1, ANA-TH-02:** U5 reaches 106–115 °C with the board rise, against TREG 120 °C. On a warm board the charge current folds back. Shared with usb-input.
- **N2, ANA-TH-10/11:** fuse F1 (USB input) at 86 % and fuse F2 (battery) at 92 % of hold at the local 68 °C. Fuse F1 (USB input) at the input limit is at 104 %, but only during system peaks. Shared with usb-input and battery.
- **N3, ANA-SW-06:** QON low level 0.32–0.38 V against 0.4 V. The margin comes from the ESP32's VOL spec at high-impedance load; the real VOL is lower. buses-levels BUS-62 gives 331 mV with a near-ideal Q7 (see under the table).
- **N4, ANA-CO-05:** 1 LSB is 0.079 ppm at −10 °C, a thin margin, and 0.13 ppm at −20 °C (sensitivity 4.5 nA/ppm, PDF p4).
- **N5, documentation:** R-V3-44 (D6, the buzzer's turn-off diode) and R-V3-45 (Q7 and R78, the QON level shift) have no rows in requirements.md. Only `layout/intake.md` and `connections/buzzer_qon.csv` mention them. CHANGES-v3.md §1 still maps IO5 to QON, where it is now QON_3V3 through Q7. CLAUDE.md "a change is done when", items 2 and 3, asks for both.
- **N6, kicad-happy sims:** the R72/R73 divider is simulated at 3.3 V (0.66 V), but it sits on VDD_BAK and gives 0.56 V. It also uses 5 % tolerance instead of the 1 % parts. The Q2/Q4/Q5/Q7 checks use generic models and prove nothing about the real parts.

**About the GAPs:** Q5 boosts with L3 at 10 µH, where the GDEY0213B74 reference circuit (p29) uses 47 µH 500 mA. The produced v2 boards use the same Q5, L3 and R43, which is field evidence but not a datasheet value.

## 4. Against the earlier results

**`afe_sim.py` of 2026-11-10** (v3-reroute; AFE on +3.3V; 10K pull-ups; no AIN3 zero).

| Item | Then | Now (3.1) |
|---|---|---|
| Rail dip | +3.3V dip of 39 mV moved VOUT 7.07 mV, 1.96 ppm typical | 150 mV Pack+ dip through U9 at 30 dB: 4.7 mV on VDD_BAK, 38 µV peak on AIN1−AIN3 (0.048 ppm at minimum sensitivity, −10 °C), 0.26 µV over one 125 ms conversion |
| Step | 36 mV, t90 45 ms | 36 mV, t90 46 ms |
| Noise | — | same model and numbers; new −10 °C column |
| I2C | 10K pull-ups: 805–1454 ns | 4.7K (R-V3-51) with the CO block: 434–700 ns at R-V3-51's 154 pF, passes Standard mode |
| Leakage | +3.3V at 0.35 mm, 0.088 ppm typical at 1 GΩ | VDD_BAK at 0.131 mm, at 1 GΩ: 0.075 ppm typical; 0.34 ppm at minimum sensitivity, −10 °C |

The rail sensitivity went with R-V3-24's AIN3 reference and R-V3-49's LDO (R-V3-49: the CO read-out moved onto U9's VDD_BAK).

**`parts_budget.py` of the 3.0 boards** (2026-11-24/25/26).

| Item | 3.0 boards | 3.1 |
|---|---|---|
| Copper while charging | 0.186–0.191 W | 0.178 W |
| Battery-side copper | 26 mΩ | 22 mΩ |
| Charger BAT pin at a 3.0 V cell | 2.84–2.87 V | 2.85–2.88 V |
| U5, L1, U8, U19, Q3/Q6 losses | 0.79 W / 0.34 W / 0.30 W / 84 mW / 68 mW | unchanged |
| Ambient | 25 and 40 °C | 45 and 50 °C (SPEC-SHEET §11) |
| Fuses evaluated at | 60 °C ambient | 68 °C local |
| Fuse F1 (USB input) / fuse F2 (battery) | 77 % / 82 % | 86 % / 92 % |

New in this port: the junction table for every fitted IC and the ambient table.

**led-2026-11-26:** layout pictures only, with no simulation to compare against. R-V3-23's claim was checked here (finding F1).

## 5. Not settled, and what would settle it

| Open point | What would settle it |
|---|---|
| SS8050 hFE at 0.25 A, VCEO, RthJA | Its datasheet (LCSC C164886) in `documents/misc`, or Q4's VCE measured while buzzing at 3.21 V |
| Buzzer coil inductance and back-EMF | An LCR meter on one HYG-8503A, and a scope on the coil current |
| Green/blue Vf at 7.35 mA | Vf measured on 10 LEDs, or Tongjia's Vf bins; U20 OUTx voltage measured at 3.21 V |
| Small FETs, inductors, R32 | ZVN4106F, SI1308EDL (Vishay 63399), SIA445EDJ, PMEG3005EL, L1/L2/L3 and R32 datasheets in `documents/` |
| Q5 peak current | A scope on GDR and R43 during a refresh on a v2 board: peak current = V(R43) / 2.2 Ω |
| Board heat | Thermocouples on U5, U10 and U16 in the closed enclosure during a 2 A charge (review R-04) |
| LMP91002 noise, sensor capacitance | SNIS163B in `documents/`; the ES1 capacitance measured |
| Surface leakage | The CO zero measured against RH on a fitted board |
| TAU1113, SPL07 temperature limits | The TAU1113 limit was not read; the SPL07 document is not on file |

**Assumed values, each named and swept:**

| Area | Assumed |
|---|---|
| Buzzer | L_coil 200 µH (50 µH–1 mH); hFE 160 (85–300); VBE 0.85 V ±15 %; R23 ±5 %; generic Q4/D6 models |
| LEDs | Vf drop from 20 to 7.35 mA: 0.085 V green/blue, 0.20 V red (read off the curves); bins keep the typical curve's shape; low temperature +70 mV |
| Thermal and power | system average 0.30 W; U8 efficiency 0.90; RS1S2 ×1.3 hot; U3 120 µA; U17 1 mA; Q1 RDS(on) 0.1 Ω; h 10–16 W/m²K; Q7 Ron 0–2 kΩ |
| CO read-out | Cdl 100 µF (10 µF–10 mF), Rs 10 Ω; TIA GBW 100 kHz; Pack+ dip 20–150 mV; PSRR 30 dB on edges; zero mismatch 1.7 %; R_leak 1–19 GΩ (1–100 GΩ in afe_sim); I2C pin capacitance 5–10 pF |

## 6. How to re-run

Run from the repository root. `S` is the ee-review skill's `scripts/` folder, and `KPY` is KiCad's bundled Python.

```
D=design/airgradient-go-main/simulation/analog-discretes
kicad-cli sch export netlist -o /tmp/sch.net PCB/airgradient-go-main/airgradient-go-main.kicad_sch
cp -r PCB/airgradient-go-main /tmp/proj && $KPY $D/dump.py /tmp/proj/airgradient-go-main.kicad_pcb /tmp/board.json   # add --fill to refill zones
cd $D
python3 $S/assert_check.py analog-discretes.json --blocks ../../blocks   # writes the .values.inc and runs buzzer.cir, buzzer_worst.cir, co_afe.cir
python3 buzzer_sweep.py
python3 led_headroom.py
$KPY co_we_clearance.py /tmp/board.json co_we_clearance.json
python3 afe_sim.py > afe_sim.txt
python3 parts_budget.py
python3 $S/assert_check.py analog-discretes.json --blocks ../../blocks > assert_check.txt
```

Four copper figures are constants in `parts_budget.py` and the JSON: 0.178 W and 0.036 W of copper loss, 22 mΩ on the battery side, and 4.8 mV on +3.3V. They come from `pp_run.py` of the 2026-11-24 power-path check, which is not in this repository.

*Written by the `analog-discretes` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![Buzzer driver sweep.](buzzer_sweep.png)

*Buzzer driver sweep.*

![LED headroom against the supply.](led_headroom.png)

*LED headroom against the supply.*

![CO read-out AFE (not fitted).](afe_sim.png)

*CO read-out AFE (not fitted).*

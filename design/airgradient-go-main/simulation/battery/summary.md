# Battery side of the GO main board 3.1: simulation and checks

Design: revision 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic sha1 `1039b1a5`, read from a snapshot (`nets_battery.txt` lists the parts, nets, positions and BAT- track used).


## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

**Status:** nothing on the battery side changed and every earlier row stands. The one addition: below a cell of about 3.34 V the GNSS backup supply sits under its main supply (BAT-81); the decision is review R-14.

Board sha1 `842d8600`, root schematic sha1 `abdac7e8`. Public rows 42 → 45 (33/8/1 → 35/9/1 PASS/FAIL/GAP); counted with the two internal rows as in this summary, 44 → 47, 33/10/1 → 35/11/1. New script `u9_window.py` → `u9_window.txt` (thresholds, a Monte Carlo of 2 × 20000 units, a reverse-current table); checker output in `assert_check.txt`.

- **Decide:** the same R-02 point seen from the cell [BAT-81]. The decision sits in pdn-3v3 finding F2.
- **Firmware:** nothing new. The option "GNSS off below a 3.50 V gauge reading" is in pdn-3v3 F2.
- **Measure:** nothing new.
- **Fine:** VDD_BAK stays inside the backup range down to the cut-off (2.79 V at the UV cut, 2.42 V at UVP) [BAT-82]. U9's draw at a low cell does not rise [BAT-83].
- **Stand unchanged:** all earlier rows, BAT-01 to BAT-80, and the two internal rows. No battery-side part changed (bom.csv of 842d8600 matches battery.json value for value) and the solver's battery rows are equal. U9 takes from Pack+ only its 15 µA output current with either part, so P_bat_sys (3.77 W) and I_sys_bat (1.28 A) stay and BAT-40 to BAT-44 stand; R80 adds 0.2 mW. BAT-14 uses the same −0.3 V U9 IN rating (SBVS277C 6.1 p4).

| ID | Claim | Result vs limit (source) | Status |
|---|---|---|---|
| BAT-81 | Cell (gauge reading) below which VDD_BAK < VDD_GPS, against the gauge UV cut | 3.337 V [3.198…3.476] vs ≤ 2.80 V (SLUUAX0C T5-3 p60; TAU1113 PDF p22) | FAIL |
| BAT-82 | VDD_BAK at the 2.80 V UV cut (dropout, 0–0.3 A) | 2.793 V [2.785…2.800] vs 1.8–3.63 V (TAU1113 Table 8) | PASS |
| BAT-83 | U9 at a low cell: dropout from 3.25–3.37 V, IQ low (SBVS277C §7.3.3 p19) | signed | PASS |

| ID | Row | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F12 | BAT-81 | Every unit breaks the rule from 3.20–3.21 V down to ship mode at 2.90 V: 0.30–0.31 V, 23–24 % of the 1.30 V span from full to ship mode; the nominal unit breaks it over the whole span. Cell spec A0 has no discharge curve, so the share of capacity is unknown | as pdn-3v3 F2 | fix (decide) | as pdn-3v3 F2 |
| N12 | BAT-82, BAT-83 | 2.79 V at the UV cut; U9 draw unchanged | none | note | — |

## Bottom line (after the review)
- **Decide:** whether a hardware over-voltage cut 25–55 mV above the cell's 4.25 V is acceptable [finding F2, BAT-20]. One protection item also needs a decision; it is kept in the internal report, not in this public repository (review R-03).
- **Set in GO firmware or gauge data flash:** gauge Prot OV Config = 0x00 and OV Prot Threshold ≤ 4.25 V [finding F2, BAT-20/21]; keep the gauge's UV Prot Threshold at ≥ 2.80 V (the default), because 0x00 also lowers the hardware under-voltage cut to 2.340 V [finding F2]; set the gauge's Shutdown V [finding F3, BAT-23]; charger VBAT_OTG_MIN = 1 from GO firmware, only together with that UV threshold [finding F4, BAT-43/44]. The GO firmware already requests ship mode when the cell reads below 2.9 V (`go_power.h:427`), so in normal use the cell stops above both gauge cuts [findings F2 to F4].
- **Measure on the first boards:** U3's SRN–VSS while inserting a cell, cold and within 2 s of removal, before any change to C5/C10 [finding F1, BAT-03]; the cell's impedance from 100 kHz to 2 MHz, and the cell current at insertion [BAT-11, section 5].
- **Changed by the review** (cross-area review, `../review/summary.md`; no row withdrawn or moved to GAP in this area):
  - Finding F1: fix → note plus a scope check — the model has no clamp, and it puts v2, in the field, over 5.5 V too [BAT-03].
- **Fine:** cold insertion (4.857 V of 5.5 V), the voltages on U5, U19, Q3 and Q6 at insertion, the turn-on surge against the short-circuit cut, the reversed cell apart from U3's pins, the discharge over-current cut, the coulomb-counter range, R8's power, U8's input at the protector cuts, U19's pins, fuse F2 (battery) holding a 2 A charge [BAT-01, 02, 04 to 12, 14 to 18, 22, 24, 25, 27 to 29, 32 to 34, 40 to 42, 50/51, 60, 70, 80].
- **Count after the review:** 10 FAIL rows stand (= 8 problems), 1 GAP. Two of the rows (BAT-30, BAT-31) are protection checks kept in the internal report, not in this public repository. The tally line below is from before the review.

Area `battery`: BT1, fuse F2 (battery), Q6 with R68, C75/C82, gauge-protector U3 (BQ27742-G1) with Q3 and R8, power mux U19 (LM66200) with R32, and what the system sees at a low cell. Not fitted: R35, R46 (R-V3-19: U19 off raw VBUS, R35/R46 not fitted). NT1 is a net tie. No solder jumper in this area. `battery.json`: 44 assertions; **33 PASS, 10 FAIL, 1 GAP, 0 PENDING**.

## 1. What was simulated, models, limits

- **insert_cell.cir** (BAT-01, 02, 05–12): a full cell goes into an uncharged board (cold insertion), then U3 turns CHG, then DSG, on (Pack+, U5, and SYS/U19 via the BATFET).
  - Cell: 4.25 V (spec A0 p4 item 4.5), 20 mΩ, L_cell. Contact: switch + 5 mΩ.
  - Board: copper R from the earlier DC solver, assumed loop inductances, each MLCC with ESR/ESL.
  - Q3/Q6: VDMOS halves fitted to CSD83325L (SLPS494C) p3. `fet_fit.cir` gives RS1S2(on) 17.0/11.1/9.7 mΩ against 17.5/10.9/9.9 mΩ typical, and VF 0.80 V against 0.79 V. Q6 is at its VGS(th) minimum, 0.7 V (the worst corner).
  - U3: its filters, ICC 167 µA (one-way), pumps as 2×VPWR−0.2 V behind 7.6 kΩ (fastest tFETON, BQ27742 (SLUSBV9D) 6.8). U3's power-on (POR) and internal timing are compressed.
  - U5: BATFET 20 mΩ, on at 2.4 V, plus its body diode.
  - U19: input capacitor only (its 1.3 ms soft start keeps the output out of the window).
  - Cannot tell: U3's internal clamps (peaks are unclamped), temperature, the real L_cell, real pump strength.
- **insert_warm.cir** (BAT-03, 04), re-insertion: the board still holds V0 with Q6 on and Q3 off (`.ic`). U3 drops out near its POR and Q3 opens; the cell side then holds through U3's 0.1–0.5 µA shutdown current.
- **insert_sweep.py**: 680 runs.
  - Swept: L_cell 10–300 nH (plus 1 µH as a stress bound, reported apart), cell 20/45 mΩ, L_ext and L_batm 15/60 nH, Q6 VGS(th) 1.0/0.7 V, pump 7.6/16 kΩ, V0 1.0–2.4 V.
  - Also run: Q6 replaced by copper (v2 topology). `--fixes` runs the candidate fixes.
- **Contact order does not matter.** The board floats and forms one series loop with the cell, so both orders gave identical results.
- **reverse_cell(_usb).cir, reverse_sweep.py** (BAT-13–18): DC operating point.
  - FET leakage at the datasheet maximum (1 µA at 9.6 V).
  - Substrate diodes of U3, U5, U9, U19 with assumed IS, swept 1e-15 to 1e-12.
  - With USB, the charger holds Pack+ at 4.2 V.
- **calc rows**: datasheet values with tolerance corners. What the gauge's data flash holds and what GO firmware writes into the charger in production decide BAT-20, 21, 23, 43, 44.
- **Assumed values** (each named in battery.json):
  - L_cell 10–300 nH (the cylinder alone is about 13 nH, plus clips and internal inductance).
  - L_ext 15–60 nH (cell-to-plane loop round the 51×26.4 mm cut-out).
  - L_batm 15–60 nH (U3's BAT- track, 61 mm of 0.2 mm).
  - L_batp 10 nH; MLCC ESR 20 mΩ, ESL 0.4 nH; cell resistance at MHz 20 mΩ (spec gives 45 mΩ max only).
  - Constant system power on battery 3.77 W.
  - No capacitor DC-bias derating.

## 2. Results

**Terms in this file**
- **Result (sim/calc):** simulated or calculated, not measured on a board. "sweep" is the worst value over the assumed range; "a–b" is the range over tolerances.
- **Cold insertion:** a cell put into a board that holds no charge.
- **Re-insertion:** a cell taken out and a cell put back within seconds, while the board still holds charge and Q6 is still on.
- **Reversed cell:** a cell put in the wrong way round.
- **Corner:** the worst combination of tolerances and assumed values.
- **Hardware OVP / UVP (HW OVP, HW UVP):** U3's own over- and under-voltage cuts. One data-flash setting, Prot OV Config, picks the pair: 0x07 (default) = 4.450 / 2.438 V, 0x00 = 4.275 / 2.340 V.
- **Data-flash OV / UV:** the gauge's slower cuts, set in its data flash: OV Prot Threshold (default 4.39 V) and UV Prot Threshold (default 2.80 V), each with a 1 s delay.
- **Shutdown V:** data-flash voltage at which the gauge turns itself off; default 0, i.e. never.
- **OCC, OCD, SCD:** U3's cuts for over-current in charge, over-current in discharge, and short circuit in discharge, sensed as a voltage across R8.
- **CHG, DSG:** U3's drives for the two halves of Q3, the charge and discharge switch.
- **Cut-off:** the lowest cell voltage before the protector cuts the system off (hardware UVP, about 2.44 V).
- **VREG, ICHG:** the charger's charge voltage and charge current, written by GO firmware.
- **OTG, OTG exit, OTG enable:** U5's boost from the cell to 5 V for the SPS30. It switches off when U5's BAT pin falls below the exit level and starts only above the enable level. The U5 register bit VBAT_OTG_MIN moves both levels lower.
- **Ship mode:** GO firmware requests it (the charger turns its BATFET off) when the cell reads below 2.9 V on battery for 3 polls in a row.
- **ISM, IS:** a FET's pulse and continuous current ratings. **TJ:** junction temperature, 150 °C max. **Zth:** thermal impedance for a single pulse.
- **VGS(th), VS1S2:** gate threshold; the voltage across the dual FET, source 1 to source 2.
- **L_cell:** inductance of the cell and its holder, assumed 10–300 nH.
- **"cell 4.x":** item 4.x of the cell specification (Cowon INR18490NP A0 p4).
- **"signed":** a review row checked by eye and recorded in battery.json.
- **Substrate diode:** the diode from an IC pin to the chip's ground.
- **I²t:** the energy figure that decides how fast a fuse opens.

**Parts in this file**
- BT1: the cell, Cowon INR18490NP 2600 mAh (cell spec A0): full at 4.20 ± 0.05 V, empty at 2.50 V; charge at 0–45 °C and at most 2.6 A; discharge at most 7.8 A.
- Fuse F2 (battery), BSMD1206L-350: PTC fuse in the cell's negative lead (R-V3-42: cell fuse at BAT−, no pour under clips), sized to hold a 2 A charge (R-V3-50: both fuses BSMD1206L-350 for 2 A); datasheet not on file.
- Q6, CSD83325L (datasheet SLPS494C): dual N-FET in the negative lead, against a reversed cell (R-V3-15: reverse-cell protection); R68 10 kΩ feeds its gates.
- U3, BQ27742-G1 (datasheet SLUSBV9D; data-flash reference SLUUAX0C, the "TRM"): fuel gauge and cell protector.
- Q3, CSD83325L: U3's charge and discharge switch. R8, 5 mΩ 1 % 1 W: U3's current-sense resistor.
- C5, C10, 0.1 µF: filter capacitors from BAT+ to U3's sense inputs SRN/SRP; R5, R12 200 Ω in series with those inputs; R6, R9 10 Ω: filters in U3's BAT and VPWR supply pins.
- C75 + C82, 0.1 µF in series from BAT+ to ground (R-V3-20: one shorted capacitor cannot short the cell).
- U5, BQ25628 (datasheet SLUSEG4C): charger; its BATFET connects Pack+ to SYS; its boost (OTG) makes 5 V for the SPS30.
- U19, LM66200 (datasheet SLVSG04): ideal-diode switch from SYS to U8; R32 50 mΩ after it; C67 on its unused input VIN1.
- U8, TPS63802 (datasheet SLVSEU9D): the 3.3 V buck-boost converter.
- SPS30: Sensirion's PM (particulate matter) sensor, on the 5 V from U5's boost.

| ID | Check | Result (sim/calc) | Limit (source) | Status |
|---|---|---|---|---|
| BAT-01 | Cold insertion, highest U3 pin | 4.857 V | ≤5.5 V (SLUSBV9D 6.1 p6) | PASS |
| BAT-02 | Cold, lowest U3 pin | −0.34 mV | ≥−0.3 V | PASS |
| BAT-03 | Re-insertion: when a cell is put back within seconds (board still charged, Q6 on), do U3's pins stay within their rating? | 5.988 V on SRP/SRN for under 1 µs; VPWR and BAT stay at 4.25 V | ≤ 5.5 V; above it U3's sense inputs are overstressed (BQ27742 (SLUSBV9D) §6.1 p6) | FAIL — stands; the review makes finding F1 a note plus a scope check: the model has no clamp, and the same model puts v2 (in the field) at 5.6–6.3 V on cold insertion |
| BAT-04 | Re-insertion, lowest | −0.41 mV | ≥−0.3 V | PASS |
| BAT-05 | U5 BAT peak | 4.848 V (sweep 4.955) | ≤6 V (SLUSEG4C 7.1) | PASS |
| BAT-06 | SYS / U19 VIN2 peak | 4.841 V (sweep 4.948) | ≤6 V (SLVSG04 6.1) | PASS |
| BAT-07/08 | Q6 VGS | 4.25 / −0.77 V | ±10 V (SLPS494C p1) | PASS |
| BAT-09 | Q6 VDS | 0.90 V | ≤12 V | PASS |
| BAT-10 | Q3 abs VGS | 4.24 V | ≤10 V | PASS |
| BAT-11 | Peak cell current (DSG inrush) | 18.3 A (sweep 21.8) | ≤52 A ISM | PASS |
| BAT-12 | Time over the SCD trip | 6.1 µs | ≤218.75 µs (6.13) | PASS |
| BAT-13 | Reversed cell, no USB: do U3's pins stay above −0.3 V? | −0.414 V at 0.35 µA | ≥ −0.3 V (BQ27742 (SLUSBV9D) §6.1 p6; R-V3-15) | FAIL — accepted as a note (finding F5): the pin sits at the forward drop of U3's substrate diode with only 0.35 µA flowing, Q6's leakage; the review agrees |
| BAT-14 | Reversed cell, Pack+/SYS | −0.143 V | ≥−0.3 V | PASS |
| BAT-15/16 | Reversed cell, Q6 VGS / VS1S2 | −4.25 / 3.84 V | ±10 / 12 V | PASS |
| BAT-17/18 | Reversed + USB, U3 pin / Q3 VGS | −0.145 / −4.69 V | ≥−0.3 / ≥−10 V | PASS |
| BAT-20 | Does U3's hardware over-voltage cut, at its default, stop a charge before the cell passes 4.25 V? | cuts at 4.450 V (4.417–4.483 V), default Prot OV Config 0x07 | ≤ 4.25 V, the cell's highest end-of-charge voltage (BQ27742 TRM (SLUUAX0C) Table 5-20 p84; cell 4.5: 4.20 ± 0.05 V) | FAIL — set in gauge data flash (finding F2) |
| BAT-21 | Does the gauge's data-flash over-voltage cut, at its default, stop the charge by 4.25 V? | cuts at 4.39 V (OV Prot Threshold 4390 mV) | ≤ 4.25 V (BQ27742 TRM (SLUUAX0C) Table 5-3 p60) | FAIL — set in gauge data flash (finding F2) |
| BAT-22 | HW OVP over VREG max | 1.047–1.072 | ≥1 | PASS |
| BAT-23 | Does U3's hardware under-voltage cut stop the discharge before the cell falls below its 2.50 V end of discharge? | cuts at 2.438 V (2.388–2.488 V) | ≥ 2.50 V; below it the cell is over-discharged and may be damaged (BQ27742 (SLUSBV9D) Table 1 p4, §6.10; cell 4.7) | FAIL — set Shutdown V in gauge data flash (finding F3); the 2.80 V data-flash UV cut acts first |
| BAT-24 | Gauge data-flash UV | 2.80 V | ≥2.50 V | PASS |
| BAT-25/26 | Does U3's charge over-current cut (OCC, 18 mV across R8) sit above a normal charge and below the cell's charge maximum? | trips at 2.874–4.34 A | ≥ 2.11 A, the charger's highest charge current (passes) / ≤ 2.6 A, the cell's highest charge current (cell 4.9) | PASS / FAIL — accepted as a note (finding F6): no OCC setting fits with a 5 mΩ R8; the charger's own 2.11 A ceiling protects the cell |
| BAT-27 | OCD highest trip | 7.637 A | ≤7.8 A (cell 4.10) | PASS |
| BAT-28 | OCD over system peak current | 3.79× | ≥1 | PASS |
| BAT-29 | OCD highest trip vs FET IS | 7.637 A | ≤8 A | PASS |
| BAT-30, BAT-31 | Protection checks | kept in the internal report | — | FAIL (2 rows; findings F7, F8) |
| BAT-32 | Coulomb counter range | 24.75 A | ≥7.8 A (6.18) | PASS |
| BAT-33/34 | R8 tolerance / power at OCD | 1 % / 289 mW | ≤1 % / ≤1 W (8.2.3.3) | PASS |
| BAT-35 | Is R8's temperature drift (TCR) within TI's recommendation? | value right (5 mΩ, what the data-flash defaults assume, TRM p105); TCR unknown | ≤ 50 ppm/K (BQ27742 (SLUSBV9D) §8.2.3.3 p31); more makes the current reading drift with temperature | GAP: R8's datasheet (C2988648) is not in `documents/` |
| BAT-40 | U8 VIN at the gauge data-flash UV cut | 2.537 V | ≥2.3 V (SLVSEU9D p6) | PASS |
| BAT-41 | U8 VIN at lowest HW UV | 2.080–2.192 V | ≥1.29 V UVLO | PASS |
| BAT-42 | U8 current there | 1.809 A | ≥0.811 A | PASS |
| BAT-43 | At a 3.0 V cell with the system running (1.28 A), does U5's BAT pin stay above the level where the 5 V boost for the SPS30 (OTG) switches off? | 2.830–2.844 V at U5's BAT pin | ≥ 2.9 V: the boost switches off somewhere between 2.7 and 2.9 V (BQ25628 (SLUSEG4C) p9, VBAT_OTG_MIN = 0); the PM sensor then loses its supply | FAIL — set VBAT_OTG_MIN in GO firmware (finding F4) |
| BAT-44 | At a 3.0 V cell (U8 drawing 1.13 A), can the 5 V boost start? | 2.850–2.862 V at U5's BAT pin | ≥ 3.1 V: the boost starts somewhere between 2.9 and 3.1 V (BQ25628 (SLUSEG4C) p9) | FAIL — set VBAT_OTG_MIN in GO firmware (finding F4) |
| BAT-50/51 | U19 pins, VIN1 reverse blocking | signed | – | PASS |
| BAT-60 | Fuse F2 (battery) current / derated hold | 0.810–0.873 | ≤1 | PASS |
| BAT-70 | All pins defined | signed | – | PASS |
| BAT-80 | R-V3-20 | signed, holds | – | PASS |

## 3. Findings

Before the review: 4 `fix` (F1 to F4), 7 `note`. After the review: 4 `fix` (F2, F3, F4, and protection finding F8 to decide); F1 a note plus a scope check; 6 `note`.

- **F1, BAT-03 (was fix; the review makes it a note plus a scope check).**
  - Evidence: 5.99 V at SRP/SRN against 5.5 V, for under 1 µs. VPWR and BAT stay at 4.25 V. C5/C10 tie SRN/SRP to BAT+, and with Q6 already on nothing slows the step into about 100 nF behind L_cell. The model has no clamp: U3's own clamps near 6 V (8.2.3.8) are left out. Cold insertion is 4.86 V. The same model gives the v2 topology, which is in the field, 5.6–6.3 V on cold insertion.
  - What it would do: when a cell is taken out and a cell put in within a few seconds, or a contact bounces open for milliseconds, U3's sense inputs see 0.5 V over their rating for under 1 µs. Over many swaps this could offset the coulomb counter or kill the gauge.
  - What to do: measure U3's SRN–VSS while inserting a cell, cold and within 2 s of removal, first. Do not change TI's C5/C10 connection (BQ27742 (SLUSBV9D) §8.2.3.2) on model evidence alone. If the scope shows it, the simulated candidates are: C5/C10 to VPWR (after R9) → 4.36 V on re-insertion, 4.87 V cold; to VSS → 4.25 V, but against TI's 8.2.3.2; a 1 Ω + 2×1 µF snubber → only 4.93 V.
- **F2, BAT-20/21 (fix, gauge data flash; the review confirms it).**
  - Evidence: hardware OVP 4.450 V and data-flash OV 4.39 V against the cell's 4.25 V. The gauge defaults suit a 4.35 V cell. The charger's VREG can be set from 3.5 to 4.8 V, so only these cuts catch a wrong VREG.
  - Why 4.25 V matters: the cell specification allows 4.20 ± 0.05 V at end of charge (p4 item 4.5) and says the charging voltage must not exceed it (p8 §10.1). Outside its specified conditions the cell's life may be shortened, or it may leak electrolyte (p9 §12). Its overcharge test to 5.0 V (p6–7 §8.1, "no fire or explosion") is an abuse test, not an operating limit.
  - What it does: if GO firmware ever sets VREG wrong, the cell is charged to 4.39 V before the gauge stops it, 4.45 V if the data-flash cut is also off.
  - Fix: Prot OV Config 0x00 puts the hardware cut at 4.275 V nominal, 4.242–4.305 V over tolerance: still above the charger's highest VREG of 4.217 V, so no false trips, but 25 mV above 4.25 V nominal and up to 55 mV at the high corner. That residual is the owner's call. Also OV Prot Threshold ≤ 4.25 V (it can go down to 4.20 V, SLUUAX0C p60).
  - Pair it: 0x00 also moves the hardware UVP to 2.340 V (2.29–2.39 V), further below the cell's 2.50 V. So keep UV Prot Threshold ≥ 2.80 V (default 2800 mV, UV Prot Delay 1 s; SLUUAX0C p60 table, p66 description) and set Shutdown V (finding F3). The GO firmware's ship mode at 2.9 V keeps the cell above both cuts in normal use.
- **F3, BAT-23 (fix, gauge data flash; the review confirms it).**
  - Evidence: hardware UVP 2.39–2.49 V (2.29–2.39 V at 0x00) against the cell's 2.50 V end of discharge.
  - What it does: Shutdown V defaults to 0, so after the data-flash UV cut opens DSG the gauge itself keeps drawing 40–167 µA from the cell. GO firmware's ship mode turns the charger's BATFET off, but the gauge sits on the cell ahead of it. An empty unit left unused drains below 2.50 V: the cell is over-discharged and may be damaged (cell spec p9 §10.4: a long over-discharge loses performance and function).
  - Fix: set Shutdown V in gauge data flash. Watch UV Prot Recovery 2.90 V, which can close DSG again when a rested cell recovers.
- **F4, BAT-43/44 (fix, GO firmware writes the charger register; the review confirms it with a caveat).**
  - Evidence: at a 3.0 V cell U5's BAT pin is at 2.83–2.84 V, while OTG is only sure to stay on at ≥ 2.9 V (its exit level is 2.7–2.9 V); and at 2.85–2.86 V, while OTG is only sure to start at ≥ 3.1 V (enable level 2.9–3.1 V).
  - What the user sees: the SPS30 (PM sensor) loses its 5 V supply. PM readings can stop below a cell of about 3.07 V, and the SPS30 cannot be started again below about 3.25 V.
  - Fix: VBAT_OTG_MIN = 1 moves the OTG exit to 2.3–2.5 V (enable 2.5–2.7 V; SLUSEG4C p9), at or below the hardware UVP. Caveat (review R-05, the firmware and data-flash settings list): the SPS30 can then stay on down to the cut-off, and review REV-03, a re-run of pdn-3v3's low-cell burst, reads 1.001 there: U8 is asked for 100.1 % of its typical capability at the 2.44 V cut-off. Safe only with gauge UV Prot Threshold ≥ 2.80 V, which opens first; the GO firmware's 2.9 V ship mode comes before both.
- **F5, BAT-13 (note).** Reversed cell: U3 pins at −0.20 to −0.47 V, 0.35 µA (Q6 leakage through U3's substrate diodes). Accepted because the pin sits at a diode's forward drop with sub-µA current. Before R-V3-15 this path carried 0.35 A per 10 Ω.
- **F6, BAT-26 (note).** No OCC setting fits between 2.11 and 2.6 A with 5 mΩ (offset ±0.63 A). Accepted because the charger's 2.0 A ICHG ceiling, 2.11 A at most, is what protects the cell.
- **F7, F8 (BAT-30, BAT-31).** Protection findings, kept in the internal report, not in this public repository. F7 is accepted as a note; F8 needs a decision (review R-03).
- **F9, BAT-27/29 (note).** Thin margins: 2 % and 4.5 %.
- **F10, BAT-60 (note).** Fuse F2 (battery) at 81–87 % of hold at 59–68 °C, on a one-hour rating; a charge from empty takes longer (review C-07, the fuse hold figures across areas).
- **F11, BAT-50 (note).** U19 VIN1 is held only by C67 and settles between 0 V and VOUT, not at the 0 V R-V3-19 states. Harmless.
- **GAP, BAT-35.** R8's datasheet (C2988648) is missing from `documents/`.

## 4. Against earlier results

- **OTG exit:** was 2.84–2.87 V, now 2.830–2.844 V. Q3/Q6 are taken at 23 mΩ (VGS 2.5–2.9 V) instead of 13×1.3 mΩ, and copper is 22+1.8 mΩ instead of 26. The enable-threshold check (BAT-44) is new.
- **U8 at a 3.0 V cell:** the earlier solver gave 2.63 V; this chain gives 2.65 V. New figures at the protector cuts: 2.54 V and 2.08–2.19 V.
- **Fuse F2 (battery):** was 82 % at 60 °C, now 81–87 % at 59–68 °C.
- **New:** the insertion transient, the reversed cell, the protector thresholds and U19.

## 5. Not settled

- **L_cell.** At 1 µH the cold insertion reaches 5.75 V and Pack+ 5.79 V. To settle: scope SRN–VSS while inserting a cell, cold and within 2 s of removal, or measure the cell's impedance from 100 kHz to 2 MHz.
- **DSG inrush model:** U3's pump strength and U5's BATFET turn-on (use a current probe at insertion).
- **Substrate-diode IS and Q6's typical leakage.**
- **Missing documents:** the BSMD1206L trip curve and its hold above 60 °C; R8's TCR; the cell's minimum resistance.
- **Copper:** quoted from the earlier solver; pdn-3v3 owns the current figures.
- **Settings:** the gauge's data flash; the charger's VREG/ICHG and VBAT_OTG_MIN, written by GO firmware.
- **Finding F1's fix, if the scope shows one is needed:** its effect on gauge current noise is not simulated.

## 6. Re-run

```
cd design/airgradient-go-main/simulation/battery
python3 <ee-review skill>/scripts/assert_check.py battery.json --blocks ../../blocks
ngspice -b fet_fit.cir
python3 insert_sweep.py --jobs 8      # about 2 min
python3 insert_sweep.py --fixes
python3 reverse_sweep.py
python3 nets_battery.py sch.net board.json > nets_battery.txt
```

Inputs, made from a copy of `PCB/airgradient-go-main/`:
- `kicad-cli sch export netlist --format kicadsexpr -o sch.net PCB/airgradient-go-main/airgradient-go-main.kicad_sch`
- board.json from the earlier power-path `dump.py` (AirGradient Reports, outside this repository), run as `<KiCad python3> dump.py <board> board.json --fill`.
- BAT- track resistance per mm from kicad-happy `extract_parasitics.py`.

The benches read only battery.json.

*Written by the `battery` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![Cell insertion sweep: the system side while a cell is put in.](insert_sweep.png)

*Cell insertion sweep: the system side while a cell is put in.*

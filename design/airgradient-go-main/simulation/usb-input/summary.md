# USB input to the charger: simulations of GO main 3.1

Design: branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic sha1 `1039b1a5` (rev 3.1).

## Bottom line (after the review)
- **Decide:** how much current the board may draw from a USB source it cannot identify: 500 mA at first and more only when it is safe, or 2 A as a user setting. Run the bench test under "Measure" first, because a lower input limit also lowers the charger's input over-current trip (review R-06) [finding F3, USB-08]. A smaller choice: the SPS30's supply margin or the charge current on weak sources [findings F7, F8].
- **Set in GO firmware or gauge data flash:** charger registers TS_TH4_TH5_TH6 = 000b and TS_ISET_WARM = 00b, so that charging stops at 38.4–41.4 °C instead of about 60 °C [finding F2, USB-24/25]; the charger's input limit IINDPM, as decided above [finding F3].
- **Measure on the first boards:** PMID, +5V, VBUS and PMID_GD when Q1 switches on, on a v2 board first [finding F1, USB-33/34/35]; Wi-Fi TX bursts while charging at 2 A, the bench test of R-V3-19 (U19 fed from SYS only, R35/R46 not fitted), at each proposed IINDPM [review R-06]; the temperature of fuse F1 (USB input) during a 2 A charge at 45 °C [USB-16]; the ripple on the ILIM pin, or TI's answer [USB-18]; an IEC 61000-4-2 ESD test on the prototype [finding F11].
- **Changed by the review** (cross-area review, `../review/summary.md`):
  - USB-10: withdrawn — a TVS clamp compared with a supply rating; USB-11 is the real check and passes [review R-08].
  - USB-33/34/35: now GAP until measured — Q1 and the boost loop are assumed; the circuit is v2's, in production [review R-09].
  - Finding F4: fix → note — fuse F1 (USB input) reaches its hold current only at peaks; sustained 77–86 % [USB-14].
- **Fine:** the hot-plug overshoot (8.475 V of 26 V), the CC resistors, the ESD diodes and the D+ capacitance, USB1's current rating, the charge voltage and current against the cell, the boost's 5 V for the SPS30, the switch-node copper and vias [USB-01 to 03, 06/07, 09, 11 to 13, 15, 19 to 21, 26 to 31, 37, 39].
- **Count after the review:** 11 FAIL rows stand (= 9 problems: 2 to settle in GO firmware, the charger's TS and IINDPM settings; 7 notes to accept or watch), 6 GAP. The tally line below is from before the review.

**Area and scope**
- Area `usb-input`, assertion IDs `USB-`.
- Covered:
  - USB1, fuse F1 (USB input), D7/D8, the CC resistors R7/R11;
  - the charger U5 (BQ25628) and its programming: R21, R18/R19/NTC1, register reset values;
  - PMID through Q1 to +5V and CN1 (the SPS30).
- No solder jumper (JP1 to JP8) sits on these paths.
- Not here:
  - the cell side from Pack+ (area `battery`);
  - the DC copper drops of the power nets (area `pdn-3v3`).

Result of `assert_check.py`: **39 assertions: 15 FAIL, 0 WARN, 3 GAP, 0 PENDING, 21 PASS.**

## 1. What was simulated, and what each model cannot tell

| File | What | Model and its basis | What it cannot tell |
|---|---|---|---|
| `hotplug.cir`, `sweep.py` → `hotplug_sweep.txt`, `hotplug.png` | VBUS hot-plug: overshoot at U5.18, PMID, +5V at CN1, the charge drawn | Ideal step source: 5.25 V (USB 2.0 Table 7-7), 5.5 V in the sweep. Cable as series R and L (assumed; swept 0.5–1.5 µH, 0.05–0.4 Ω). USB1 contacts. Fuse F1 (USB input) at 2 mΩ, the minimum in R-V3-50 (both fuses BSMD1206L-350, for a 2 A charge). Board copper from `vbus_copper.txt` and `parasitics.json`. Capacitors × assumed DC-bias factor, with ESR/ESL. U5's RBFET off (body diode only). Q1 as a level-1 PMOS with fixed Cgs/Cgd (SiA445EDJ datasheet not on file; assumed, swept). SPS30 as an assumed input capacitance plus its idle current (p3) | A real source's output impedance and bulk capacitance, both of which lower the peak. Contact bounce. Capacitance falling above 5 V (the peak is slightly underestimated). The real Q1 |
| `pmid_otg.cir` | On battery: PMID_GD rises, Q2 pulls Q1's gate through R16, Q1 connects C20 + C47 + SPS30 to PMID | Boost as a transconductance clamped at 2.0 A (BQ25628, SLUSEG4C p3). Crossover assumed 20 kHz, swept 10–50 kHz. Q1 as above | The boost's hiccup timing, cycle-by-cycle limit and PFM. Whether the charger recovers or clears EN_OTG |
| `pmid_usb.cir` | With USB in: the same switch-on | VBUS from a 4.75 V source through a 1 µH / 0.1 Ω cable (assumed, swept). RBFET on, 34 mΩ (p14). Buck in soft start at 0.5 A (assumed; swept 0–2.27 A) | The deglitch of the ILIM over-current and poor-source comparators; the datasheet gives none. The bench shows thresholds crossed, not whether the charger acts on a 20–40 µs excursion |
| `ts_thresholds.py` → `ts_thresholds.txt` | Cell temperature at every TS threshold, with tolerances | Ratiometric divider R18/R19/NTC1. NTC from the Murata R-T table (p17), R25 ±1 %, B ±1 % (p10). Thresholds min/max from SLUSEG4C p11–13. Resistors ±1 % | NTC self-heating (negligible; TS_BIAS is pulsed). NTC1 reads the board under fuse F2 (battery), not the cell (R-V3-42: cell fuse F2 at BAT−, no pour under clips; area `battery`) |
| `sw_check.py` + `pp_copper.py` → `sw_node.txt` | SW node copper against SLUSEG4C §11.1 p76 | DC solver at 20 °C. Coil current 2.83 A: 2 A charge plus the system at SYS 3.6 V | AC resistance, loop inductance, EMI |
| `vbus_copper.py` → `vbus_copper.txt` | DC resistance USB1 → fuse F1 (USB input) → U5.18 at 2.27 A, used by the benches | Same solver | The ground return |
| `usb-input.json` calc rows | Everything settled by arithmetic, including tolerance corners | Values from the BOM and netlist. Named assumed figures in the file's `assumed` block | — |

kicad-happy's own subcircuit runs (`../auto-sweep/`) touch this area in five places:
- **`decoupling` C12/C30, C20/C47, C3/C6:** replaced by the benches.
- **`protection_device` D7, D8:** replaced by USB-09 to USB-12.
- **`voltage_divider` R18/R19:** it leaves out NTC1. USB-23 to USB-27 cover the real network.
- **`rc_filter` R10/C8:** not a filter. R10 is PMID_GD's pull-up to REGN and C8 is REGN's capacitor, so it needs no assertion.
- **`rc_filter` R27/C31, R28/C32:** the USB series resistors with C31/C32 1 nF, both not fitted. Fitted, they would stop USB: finding F14.

## 2. Results

**Terms in this file**
- **Result (sim/calc):** simulated or calculated, not measured on a board. [a … b] is the range over all part tolerances; "sweep" is the range over the assumed values each bench was re-run with.
- **Corner:** the worst combination of tolerances and assumed values.
- **Hot-plug:** plugging in a live cable; the cable's inductance makes VBUS ring above the source voltage.
- **PMID:** U5's node behind its input FET (RBFET); it feeds the SPS30 through Q1. **+5V** is the SPS30's side of Q1.
- **OTG (boost):** with no USB in, U5 runs backwards and makes 5 V on PMID from the cell, for the SPS30.
- **PMID_GD:** U5's "PMID good" output; through Q2 it turns Q1 on.
- **Input limit (ILIM, IINDPM):** U5 draws at most the lower of the ILIM pin's limit (set by R21: 2.273 A) and the IINDPM register.
- **VINDPM:** the input voltage U5 defends by drawing less current: 4.6 V ±4 %.
- **VREG, ICHG:** charge voltage, charge current.
- **TS ratio:** V(TS)/V(TS_BIAS) from R18, R19 and NTC1. Each threshold (COLD 0 °C, COOL 10 °C, WARM 45 °C, HOT 60 °C) is a ratio; the rows below give the cell temperature where it lands.
- **TS_ISET_WARM, TS_TH4_TH5_TH6:** U5 register fields: the charge current in the warm band (45–60 °C at reset), and where that band starts.
- **Hold / trip current:** a PTC fuse carries its hold current without tripping, and trips at its trip current.
- **VOTG_UVP, VPOORSRC, VPMID_OVP:** U5's levels for "boost overloaded", "source too weak, treat it as removed" and "PMID too high, PMID_GD low".
- **Hiccup:** the boost stops and retries.
- **DC-bias derating:** ceramic capacitors lose capacitance under DC voltage.
- **Clamp, TLP, HBM, contact discharge:** the TVS's voltage at a test current; the 2 kV human-body pulse U4 is rated for (1.33 A peak); the IEC 61000-4-2 8 kV contact pulse (30 A first peak, 16 A at 30 ns).
- **PWR-52:** layout rule, one via per amp, at least two.

**Parts in this file**
- USB1, GT-USB-7010ASV: USB-C connector; VBUS rated 3 A ("drawing" in the table is its drawing).
- Fuse F1 (USB input), BSMD1206L-350: PTC resettable fuse on VBUS; hold 2.45 A at 60 °C, trip 7 A (datasheet not on file; figures from R-V3-50).
- D7, D8, TPD1E05U06 (datasheet SLVSBO7O): ESD diodes on USB D+ and D−.
- R7, R11, 5.1 kΩ: CC resistors that mark the board as a USB-C sink.
- R27, R28, 22 Ω: series resistors in the USB data lines to U4 (R28 on IO14).
- U4, ESP32-C5-MINI-1 (module datasheet v1.4, "MINI-1"): the processor module.
- U5, BQ25628 (datasheet SLUSEG4C): charger, and the boost (OTG) that makes 5 V for the SPS30.
- R21, 1.1 kΩ: sets U5's input limit on the ILIM pin.
- R18 5.23 kΩ, R19 30.1 kΩ, NTC1 NCP15XH103F03RC (Murata catalogue): the TS network that tells U5 the temperature.
- L1, 252012CDMCDDS-1R0MC: U5's 1 µH coil.
- Q1, SIA445EDJ-T1-GE3: P-FET switch from PMID to +5V (datasheet not on file); Q2, ZVN4106FTA: drives Q1's gate from PMID_GD; R16 20 kΩ: Q1's gate resistor.
- C12 22 µF and C30 1 µF on VBUS; C6 10 µF and C3 0.1 µF on PMID; C20 47 µF and C47 1 µF on +5V.
- CN1, HCZZ0032-5: connector to the SPS30, Sensirion's PM (particulate matter) sensor (datasheet v2.0).
- BT1: the cell, Cowon INR18490NP (cell spec A0, "Cowon" in the table): charge at 4.20 ± 0.05 V, at most 2.6 A, at 0–45 °C.

| ID | Check | Result (sim/calc) | Limit | Source | Status |
|---|---|---|---|---|---|
| USB-01 | VBUS peak at U5.18 at hot-plug, cable 1.5 µH / 50 mΩ, fuse F1 (USB input) 2 mΩ | 8.475 V (sweep 5.25–9.28 V) | ≤ 26 V | SLUSEG4C §7.1 p7 | PASS |
| USB-02 | +5V (SPS30 VDD) peak during hot-plug, Q1 nominally off | 0.337 V (sweep 0–3.68 V) | ≤ 5.5 V | SPS30 v2.0 Table 3 p3 | PASS |
| USB-03 | TVS on VBUS: none in the netlist | see `done` | looked at | netlist; SLUSEG4C p7 | PASS |
| USB-04 | Is the capacitance a USB port sees at plug-in within USB 2.0's limit? (C12 + C30 + C6 + C3 after DC-bias derating; C6 and C3 through the RBFET's body diode) | 16.29 µF [9.19 … 25.29] | ≤ 10 µF; more makes a larger plug-in current surge | USB 2.0 §7.2.4.1 | FAIL — stands as a note (finding F5): v2 is the same, and no USB compliance requirement is stated |
| USB-05 | How much charge does plug-in draw in its first 2 ms, as an equivalent capacitance (including what Q1 lets into C20)? | 20.2 µF (sweep 15.0–40.8) | ≤ 10 µF | USB 2.0 §7.2.4.1 | FAIL — stands as a note (finding F5) |
| USB-06/07 | Rd on CC1 (R7) and CC2 (R11) | 5.1 kΩ [5.05 … 5.15] | 4.59 … 5.61 kΩ | Type-C Rd 5.1 kΩ ±10 % | PASS |
| USB-08 | Does the board keep to 500 mA from a USB source it cannot identify? (CC is not read; U5 has no D± detection) | draws up to 2.273 A [2.025 … 2.525], the input limit set by R21 | ≤ 0.5 A; a PC port or a 500 mA adapter may trip its current limit | USB 2.0 §7.2.1 | FAIL — stands (finding F3): a product decision, set in GO firmware |
| USB-09 | D7/D8 VRWM against the highest D± level | 3.46 V | ≤ 5.5 V | SLVSBO7O p7; R-V3-13 (U8 output raised to 3.31 V) | PASS |
| USB-10 | Do the ESD diodes D7/D8 hold USB D± below U4's supply rating during a discharge? | 10 V clamp at 1 A | ≤ 3.6 V, U4's VDD33 rating | TPD1E05U06 (SLVSBO7O) p7; MINI-1 v1.4 Tables 6-1, 6-3 | FAIL — withdrawn by the review (R-08): no TVS can clamp to a supply rating; USB-11, the residual current through R28, is the real check and passes |
| USB-11 | Residual into U4 IO14 through R28 at 8 kV contact (16 A) | 0.855 A | ≤ 1.333 A (HBM 2 kV peak) | MINI-1 v1.4 §12.2 p58; IEC 61000-4-2 Table 2 | PASS |
| USB-12 | Capacitance on USB_D+ | 10.2 pF | ≤ 100 pF | USB 2.0 Table 7-7 | PASS |
| USB-13 | IINREG against USB1's VBUS rating | 2.273 A [2.025 … 2.525] | ≤ 3 A | GT-USB-7010ASV drawing item 1; SLUSEG4C p11, p23 | PASS |
| USB-14 | Does fuse F1 (USB input) stay below its hold current at the input limit, at 60 °C? | 2.273 A [2.025 … 2.525] through it: 93 % [83 … 103 %] of the 2.45 A hold | ≤ 2.45 A, the hold at 60 °C; above it the fuse can slowly trip | R-V3-50; SPEC-SHEET §11 | FAIL — stands; the review makes finding F4 a note: the input limit is reached only at peaks, and the sustained 1.89 A is 77–86 % of the hold |
| USB-15 | Fuse F1 (USB input) at 1.89 A sustained / hold at 60 °C | 0.771 | ≤ 1 | R-V3-50 | PASS |
| USB-16 | Does fuse F1 (USB input) still hold the charge above 60 °C (45 °C room + 26 K board rise = 71 °C)? | — | hold at 71 °C at least the input current: not known | BSMD1206L datasheet not on file | GAP: needs the datasheet, or the fuse's temperature measured during a 2 A charge at 45 °C |
| USB-17 | Does fuse F1 (USB input) trip before USB1's 3 A rating is passed? | trips at 7 A (25 °C) | ≤ 3 A; above it the fuse does not protect the connector | R-V3-50; GT-USB-7010ASV drawing item 1 | FAIL — stands as a known note (finding F10) |
| USB-18 | Does the ILIM pin need TI's RC filter, with the input limit above 2 A and a 1 µH coil? | — (no filter fitted) | TI requires 1.2 kΩ + 330 nF above 2 A with a 2.2 µH coil; nothing stated for 1 µH | BQ25628 (SLUSEG4C) §8.3.3.4 p23 | GAP: needs TI's answer, or the ILIM ripple measured |
| USB-19 | VREG reset value 4.20 V ±0.4 % against the cell | 4.183 … 4.217 V | ≤ 4.25 V | SLUSEG4C p9, p45; Cowon A0 p4 item 4.5 | PASS |
| USB-20 | ICHG 2 A written by GO firmware, ±5.5 %, against the cell | 1.89 … 2.11 A | ≤ 2.6 A | SLUSEG4C p10; Cowon item 4.9 | PASS |
| USB-21 | VINDPM − VREG against VSLEEP | 0.199 … 0.601 V | ≥ 0.085 V | SLUSEG4C p9, p11, p23 | PASS |
| USB-22 | From a source at the USB minimum (4.75 V, no cable), does VBUS at U5 stay above VINDPM, so that the 2 A charge is reached? | 4.575 … 4.61 V at U5 | ≥ 4.784 V, VINDPM's highest value; below it U5 draws less and charges slower | USB 2.0 Table 7-7; BQ25628 (SLUSEG4C) p11 | FAIL — stands, accepted (finding F8) |
| USB-23 | Does charging stop when the cell is colder than 0 °C? | stops at −0.2 °C typical, anywhere from −2.5 to +2.0 °C over tolerances (TS ratio 0.7321 [0.7271 … 0.7371]) | stop by 0 °C (ratio ≥ 0.738); the cell allows charging at 0–45 °C | BQ25628 (SLUSEG4C) p11; Murata p10, p17; Cowon item 4.14 | FAIL — stands as a note (finding F9): at the worst corner it charges at 20 % current down to −2.5 °C |
| USB-24 | With the charger's register reset values, does charging stop above 45 °C? | no: it stops at the HOT threshold, 58.2–61.9 °C; from 45 to 60 °C it charges at full current, VREG 200 mV lower (TS ratio at 45 °C 0.4469 [0.4405 … 0.4534]) | stop by 45 °C (ratio ≤ 0.339); the cell allows charging at 0–45 °C | BQ25628 (SLUSEG4C) p13, p54; Cowon item 4.14 | FAIL — stands (finding F2): set in GO firmware |
| USB-25 | With TS_ISET_WARM = 00b alone (suspend in the warm band, which starts at 45 °C), does charging stop by 45 °C? | stops at 43.3–46.5 °C (same ratio as USB-24) | stop by 45 °C (ratio ≤ 0.443) | BQ25628 (SLUSEG4C) p13, p54 | FAIL — stands (finding F2): add TS_TH4_TH5_TH6 = 000b; then 38.4–41.4 °C (USB-26 passes) |
| USB-26 | TH5 40 °C (000b) + TS_ISET_WARM=00b | same | ≤ 0.479 | SLUSEG4C p13, p55 | PASS |
| USB-27 | TS_BIAS current, NTC shorted | 0.994 mA | ≤ 2.5 mA | SLUSEG4C p14, p27 | PASS |
| USB-28 | SW copper against coil DCR | 1.85 mΩ = 5 % | looked at | SLUSEG4C §11.1 item 5 | PASS |
| USB-29/30 | SW vias at U5.16 / L1.1, count per amp | 2.47 / 1.77 | ≥ 1 | PWR-52; SLUSEG4C §11.1 | PASS |
| USB-31 | Foreign nets in the SW island; SDA/SCL distance | see `done` | looked at | SLUSEG4C §11.1 items 5, 8 | PASS |
| USB-32 | Is Q1's gate voltage (−4.89 to −5.19 V on the boost) inside Q1's rating? | — | SiA445EDJ VGS rating: not known | SiA445EDJ datasheet not on file | GAP: needs the SiA445EDJ datasheet |
| USB-33 | On battery, does PMID stay above the boost's overload level when Q1 connects C20, C47 and the SPS30? | 1.75 V lowest (sweep 1.31–2.93) | ≥ 3.4 V; below it the boost stops and retries (hiccup) | BQ25628 (SLUSEG4C) p14, p35 | FAIL — now GAP until measured (review R-09): Q1 and the boost loop are assumed; measure PMID, +5V, VBUS and PMID_GD on a v2 board |
| USB-34 | With USB in, does the VBUS current spike stay below U5's input over-current level when Q1 switches on? | 7.52 A peak (4.46–8.78) | ≤ 2.28 A (ILIM pin over 0.9 V); above it PMID_GD may drop and power-cycle the SPS30 | BQ25628 (SLUSEG4C) p23, p35 | FAIL — now GAP until measured (review R-09): the same scope measurement as USB-33; see also review R-06 |
| USB-35 | With USB in, does VBUS stay above the poor-source level when Q1 switches on? | 3.358 V lowest (2.75–4.02) | ≥ 3.75 V; below it U5 treats the source as removed | BQ25628 (SLUSEG4C) p9, p34 | FAIL — now GAP until measured (review R-09): the same scope measurement as USB-33 |
| USB-36 | With USB in, can PMID reach a voltage the SPS30 is not rated for while Q1 is still on? | up to 6.0 V: Q1 opens only above VPMID_OVP, 5.5/5.75/6.0 V | ≤ 5.5 V, the SPS30's absolute maximum | BQ25628 (SLUSEG4C) p9; SPS30 Table 3 | FAIL — stands as a note (finding F6) |
| USB-37 | VOTG 5.04 V ±3 % against the SPS30's range | 4.889 … 5.191 V | 4.5 … 5.5 V | SLUSEG4C p14, p47; SPS30 Table 2 | PASS |
| USB-38 | Charging at the input limit from a weak source that sags to VINDPM, does the SPS30 still get 4.5 V? | 4.523 V [4.33 … 4.715] | ≥ 4.5 V, the SPS30's minimum; below it the SPS30 may flag fan or laser errors and drift | BQ25628 (SLUSEG4C) p11, p14; SPS30 Table 2 | FAIL — stands as a note (finding F7) |
| USB-39 | SPS30 fan-start current against the OTG rating | 80 mA | ≤ 2 A | SPS30 Table 2; SLUSEG4C p3 | PASS |

The standards (USB 2.0, Type-C, IEC 61000-4-2) are not in `documents/`; their figures are quoted by clause.

## 3. Findings, most severe first

No `stop` findings. 4 `fix`, 10 `note`. After the review: 2 `fix` (F2, F3), F1 unproven until measured, 11 `note`.

| ID | Assertion or pin | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F1 | USB-33/34/35 (Q1, C20, R16) | Q1 connects C20 47 µF + C47 + SPS30 to PMID in about 20 µs. OTG: PMID 1.75 V (1.31–2.93) against VOTG_UVP 3.4 V. USB in: 7.5 A (4.5–8.8) against the 2.28 A ILIM over-current level, and VBUS 3.36 V (2.75–4.02) against VPOORSRC 3.6–3.75 V. Every sweep corner fails at least two of the three checks | **On battery:** each OTG enable for the SPS30 hiccups the boost. The SPS30 then comes up after one or more retries (C20 keeps the charge of each attempt), or the charger clears EN_OTG. **With USB in:** about 250 ms after plug-in, PMID_GD may drop and the charger may restart its plug-in sequence, power-cycling the SPS30. With an empty cell, SYS would sag at each restart (not simulated). This is v2's circuit unchanged | fix → **unproven, GAP until measured** (review R-09: Q1 and the boost loop are assumed; v2, with the same circuit, is in production) | Measure first on a v2 board: PMID, +5V, VBUS and PMID_GD. If GO firmware lowers IINDPM (finding F3), the input over-current trip falls to 108 % of it and the USB-in case gets worse (review R-06). A 22 nF gate-drain capacitor with R16 100K fixes the switch-on (PMID ≥ 5.03 V, VBUS ≥ 4.66 V), but then Q1 turns on at plug-in (+5V reaches 4.56 V, 46 µF equivalent). Options:<br>- C20 down to ≤ 4.7 µF or not fitted, if the SPS30's own input capacitance is small. With C20 out: PMID ≥ 4.16 V, VBUS ≥ 4.39 V.<br>- A load switch with controlled rise time, switched by PMID_GD.<br>- A Miller capacitor plus a strong gate hold while PMID_GD is low.<br>Re-run all three benches on whichever is chosen |
| F2 | USB-24/25 (TS) | With reset values, charging stops at TH6 (58.2–61.9 °C). Between 45 and 60 °C, ICHG stays unchanged (TS_ISET_WARM=11b, p54) and VREG drops by 200 mV. The cell allows charging at 0–45 °C (Cowon p4, item 4.14). TS_ISET_WARM=00b alone cuts at 43.3–46.5 °C | A warm unit charges at 2 A above the cell's rated temperature: faster ageing, swelling | fix (the review confirms it) | GO firmware (charger registers): TS_TH4_TH5_TH6=000b and TS_ISET_WARM=00b, which cuts at 38.4–41.4 °C. Add to requirements.md "Firmware impact" |
| F3 | USB-08 (R21, CC) | Input limit 2.03–2.53 A; the 2 A charge draws 1.89 A. Limit is 500 mA for an unidentified source (USB 2.0 §7.2.1). R7/R11 go only to GND, and the BQ25628 has no D± detection | On a PC port or a 500 mA adapter, the port's current limit trips (the port drops out and re-enumerates, or the laptop warns), or VBUS sags to VINDPM | fix (the review confirms it as a product decision) | GO firmware: start IINDPM at 500 mA; raise it only when no USB host enumerates the board and while VBUS_ADC stays above about 4.6 V, or make 2 A a user setting. Before choosing (review R-06): U5's input over-current trip is 108 % of IINDPM, 0.54 A at 500 mA, and Q1's switch-on and TX bursts must stay under it; re-run `pmid_usb.cir` at each proposed IINDPM and do the R-V3-19 bench test on a v2 board. Next revision: CC1/CC2 to ADC inputs |
| F4 | USB-14 (fuse F1 (USB input), USB input) | At the input limit fuse F1 (USB input) runs at 93 % of its 60 °C hold current (2.45 A), and at 103 % at the corner (2750 A·Ω / 1089 Ω = 2.53 A) | On a hot day fuse F1 (USB input) can slowly trip during a charge at the input limit. Charging throttles and resumes when the fuse cools. No damage | fix → **note** (review: the input limit is reached only during peaks and a PTC responds over minutes; the sustained 1.89 A is 77–86 % of the hold) | If wanted: GO firmware IINDPM = 2.2 A, since the input current is the lower of the ILIM pin and IINDPM (p23); that puts the over-current trip at 2.38 A (review R-06). Or R21 1.2K |
| F5 | USB-04/05 | 16.3 µF at plug-in (9.2–25.3 µF); 20 µF equivalent in the bench (15–41 µF), against 10 µF (§7.2.4.1) | Plug-in peaks of 8–23 A; neighbouring ports on a bus-powered hub can dip; a USB-IF inrush test fails. v2 is the same, and no USB compliance requirement is stated | note | Only if compliance becomes a requirement: an inrush-limited input switch |
| F6 | USB-36 | PMID_GD drops only above VPMID_OVP, 5.5/5.75/6.0 V (p9). The SPS30's absolute maximum is 5.5 V | A source at 5.5–6.0 V runs the SPS30 at or over its absolute maximum | note | A clamp at +5V if it matters |
| F7 | USB-38 | PMID = VINDPM − 2.27 A × 34 mΩ = 4.52 V typical, 4.33 V at the corner, against the SPS30's 4.5 V minimum | While charging from a weak source, the SPS30 may set fan or laser status bits and drift | note | A trade-off with finding F8. Raising VINDPM to 4.76 V keeps PMID ≥ 4.5 V, but U5 then cuts its input current sooner on a weak source, so even fewer low-end sources give the 2 A charge. Lowering IINDPM only while the SPS30 measures avoids that and costs charge time instead |
| F8 | USB-22 | With a 4.75 V source and no cable, U5 sees 4.58–4.61 V, against VINDPM up to 4.784 V | The 2 A charge is not reached on low-end sources | note | Accept. Raising VINDPM for finding F7 would make this worse |
| F9 | USB-23 | The COLD threshold lands between −2.5 and +2.0 °C | At the worst corner the charger keeps charging at 20 % ICHG (TS_COOL) down to −2.5 °C | note | TH1 cannot be set above 0 °C. TS_ISET_COOL=00b loses the 0–10 °C band; or accept |
| F10 | USB-17 | Fuse F1 (USB input) trips at 7 A; USB1 is rated 3 A | Fuse F1 (USB input) does not protect the connector. Already known (R-V3-16: 2 A charge from USB); R-V3-50 raised the trip from 5.2 A to 7 A | note | eFuse in a later revision |
| F11 | USB-10/11 | Clamp is 10 V at 1 A and about 23 V at 16 A. The residual through R28 is 0.85 A at 16 A and about 1.36 A at the 30 A first peak, against the 1.33 A peak of a 2 kV HBM pulse. **The 16 A point (USB-11) is the governing case:** the HBM pulse U4 is rated for rises in a few ns and decays over about 150 ns, like the body of the IEC pulse around 30 ns; the 30 A first peak lasts only about 1 ns, and there the estimate is 2 % over | Estimate only. A failure would show as a dead or leaky USB port after a discharge | note (its row USB-10 is withdrawn, review R-08) | IEC 61000-4-2 test on the prototype |
| F12 | USB-02 | The PMID step couples through Q1's Cgd, held only by 35 kΩ. +5V rises to 0.42 V typical, and 2.8–3.7 V with a high Cgd and low threshold | The SPS30 sees a brown-out level at plug-in | note | Covered by finding F1's fix |
| F13 | USB-28–31 | Via counts pass. The busiest vias carry 1.11 A (0.35 mm drill) and 1.09 A (0.4 mm). A /QON via sits inside the In2 SW island. SDA and CHG_INT are 0.25 mm from SW copper, SCL 0.35 mm | Nothing expected | note | None |
| F14 | C31/C32 (DNP) | 1 nF each on D±, against the 100 pF limit (Table 7-7) | If fitted, USB stops working | note | Keep them unfitted |

## 4. Against the earlier results

- **Switch node** (sw-node-2026-11-23, board 3.0 before/after that day's change, now 3.1):
  - Copper resistance 9.40 → 4.38 → **1.85 mΩ**, i.e. 27 → 13 → 5 % of the coil's DCR.
  - Vias at U5.16: 2 → **7**; the busiest via 1.96 → **1.11 A**.
  - Vias at L1: 3 → **5**; the busiest via 1.79 → **1.09 A**.
  - In2 island: outline 10.6 → 14.2 mm², copper 9.5 → 12.3 mm².
  - Foreign vias in the island: GND only → GND plus one /QON.
  - Distance to SW copper: SDA 0.11 → 0.25 mm, SCL 0.77 → 0.35 mm, CHG_INT 0.17 → 0.25 mm.
  - Why: re-layout C (R-V3-47 to R-V3-59: the re-layout steps of 2026-11-23 to 11-27).
  - The ported script keeps its old per-via test, so it still prints FAIL. The assertions use PWR-52's via count and pass.
- **VBUS rows:** USB1 → fuse F1 (USB input) went 1.8 → **1.76 mΩ**; fuse F1 (USB input) → U5 went 6.5 → **6.60 mΩ** (15.0 mV at 2.27 A). Practically unchanged.
- **Fuse F1 (USB input) at 60 °C:** 93 % at typical KILIM, as before; 103 % at the tolerance corner (new). The earlier 108 % at 70 °C used a figure that requirements.md does not cite, so it is now GAP USB-16.

## 5. What could not be settled, and what would settle it

- **USB-32 and the Q1 spread:** needs the SiA445EDJ datasheet.
- **Finding F1: does the charger act on 20–40 µs excursions?** The datasheet gives no deglitch times, and p23 contradicts p35 on PMID_GD (p35 was used). Settled by scoping a v2 board.
- **Review R-06, IINDPM and the input over-current trip:** re-run `pmid_usb.cir` with IVBUS_OCP = 1.08 × IINDPM for each proposed IINDPM, and do the R-V3-19 TX-burst test on a v2 board (with R35 lifted).
- **The SPS30's input capacitance:** settled by a current probe at CN1.1 during switch-on.
- **USB-16:** needs the BSMD1206L datasheet, or the temperature of fuse F1 (USB input) measured during a 2 A charge at 45 °C.
- **USB-18:** needs TI's answer, or a bench measurement of the ILIM ripple.
- **USB-04's exact value:** needs the makers' DC-bias curves. It fails at the nominal factor and passes only at the most-derated corner.

## 6. How to re-run

From the repository root:

```
S=<ee-review>/scripts KPY=<KiCad python3> sh design/airgradient-go-main/simulation/usb-input/run.sh
```

What `run.sh` does:
1. Copies the project to a temporary folder. The rules come from `design/airgradient-go-main/layout/project_rules.dru` if the `.kicad_dru` is missing.
2. Dumps the board with `dump.py`, using the saved fills. On this snapshot the dump is byte-identical to `IN/board.json`.
3. Runs `sw_check.py`, `vbus_copper.py`, `ts_thresholds.py`, `assert_check.py` (with `--blocks design/airgradient-go-main/blocks`) and `sweep.py`.

The netlist facts come from:

```
kicad-cli sch export netlist --format kicadxml PCB/airgradient-go-main/airgradient-go-main.kicad_sch
```

*Written by the `usb-input` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![VBUS hot-plug: overshoot at the charger input.](hotplug.png)

*VBUS hot-plug: overshoot at the charger input.*

![PMID → Q1 → SPS30 switch-on, with the battery boost and with USB in.](pmid_switchon.png)

*PMID → Q1 → SPS30 switch-on, with the battery boost and with USB in.*

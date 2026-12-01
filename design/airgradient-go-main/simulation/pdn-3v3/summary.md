# +3.3V PDN and DC power path, GO main board 3.1 (area `pdn-3v3`)

Design: branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, from the shared snapshot `IN/`. A fresh `dump.py --fill` of a copy of `IN/project` gives zone fills identical to `IN/board.json` on every zone and layer. Jumpers: JP1–JP8 are `SolderJumper-3_P0.9mm_Bridged12` (pads 1-2 joined). JP1–JP6 put SGP41, SHT4x, SPL07, S12, TAU1113 VCC and CN3 on VDD_SW behind U25; JP7 and JP8 put U17 and U14 on +3.3V. That is the configuration simulated. Not-fitted parts (CO read-out, C42, C71, C25, R35, R46, …) are in no model. Tally: 23 PASS, 1 FAIL, 2 GAP, 0 PENDING.


## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

**Status:** the +3.3V rail still passes everything. Two new items: the GNSS backup supply below its main supply (PDN-28), and reverse current into U9 when the cell is pulled (PDN-31, already true with the old U9). **Corrected by the review:** PDN-28's typical gap is −6 mV, and the review rates it a decision, not a fix (R-14).

Board sha1 `842d8600`, root schematic sha1 `abdac7e8` (working tree; D9, R79, R80, U27, C91 added, U9 TPS7A0233P, sensors on +3.3V). Rows 26 → 33: 28 PASS, 3 FAIL, 2 GAP; with PDN-07 still withdrawn by the review, 2 FAILs stand (PDN-28, PDN-31, both new). New bench `pdn_tx_gps.cir` with `pdn_tx_gps_sweep.py` → `pdn_tx_gps_sweep.txt`. The DC power path comes from the solver run on the new board (every +3.3V row equal to the old board; VDD_SW U25 → JP5 61.0 → 61.4 mΩ).

- **Decide:** the 3.3 V U9 does not settle review R-02 [PDN-28, battery BAT-81]. VDD_BAK is 5–28 mV below VDD_GPS on a nominal unit even with a full cell, and −216…+157 mV over tolerances. Below a cell of about 3.20 V U9 is in dropout and every unit is below. Options in finding F2.
- **Firmware:** nothing new; an optional mitigation is in F2.
- **Measure:** only if U9 stays: scope Pack+ and VDD_BAK while pulling the cell during a TX burst [F3, PDN-31].
- **Fine:**
  - The S12 now runs from +3.3V and gains 3 mV (3.114 V); U4 holds 3.112 V during the burst.
  - U9's output, 3.25–3.35 V, is inside the GNSS backup range; VDD_GPS, 3.20–3.46 V, is inside the GNSS main range.
  - The +3.3V budget is unchanged. R80 adds 0.065 mA, 0.007 % of the 929 mA budget.
- **Stand unchanged:** PDN-01, 02, 06, 08–12, 14, 21, 24–26 (same U8, L2, capacitors and total load); PDN-13 (the same ~96 µF, only where it sits changed); PDN-15 (VDD_BAK has the same members); PDN-16 (U9 is in dropout at the cut-off with either part; 310 mV at 200 mA also bounds the 3.3 V part up to 125 °C, SBVS277C p6); PDN-18 (15 µA is the datasheet's figure at AVDD_BAK 3.3 V); PDN-19, 20 (C29, C35 unchanged). Re-run on the new topology, all standing: PDN-03 3.113 → 3.112 V; PDN-05 1.694 → 1.692 V; PDN-07 1.085 → 1.089 (still withdrawn, R-07); PDN-17 2.057 V; PDN-22 2.394 → 2.401 A; PDN-23 1.957 → 1.956 V. The change alone moves U4 by −0.2 mV; the rest is the capacitor count (pdn_tx.cir had counted C50 twice). PDN-04 is superseded by PDN-32.

| ID | Claim | Result vs limit (source) | Status |
|---|---|---|---|
| PDN-27 | U9 TPS7A0233P output while regulating | 3.300 V [3.246…3.355] vs 1.8–3.63 V (TAU1113 Table 8 PDF p19; SBVS277C p6 ±1.5 %, line 5 mV) | PASS |
| PDN-28 | VDD_BAK ≥ VDD_GPS, cell high | −27.8 mV (−4.8 mV with IFB 5 nA typ) [−215.6…+156.7 mV] vs ≥ 0 V (TAU1113 PDF p22 §5.1); 54–73 % of units below at a full cell (uniform tolerances assumed) | FAIL |
| PDN-29 | VDD_GPS at U18 (+3.3V − U25 − 61.4 − 46.2 mΩ) | 3.328 V [3.198…3.461] vs 2.0–3.63 V (TAU1113 Table 8) | PASS |
| PDN-30 | U9 P-version discharge when Pack+ goes away | signed (finding N6) | PASS |
| PDN-31 | Reverse current from C29 + C64 into U9 when Pack+ is cut at the 1.28 A system peak | 64 mA [42.7…96] vs ≤ 10 mA, 5 % of 200 mA (SBVS277C §7.3.2 p19) | FAIL |
| PDN-32 | S12 VBB in the burst, now on +3.3V via JP4 | 3.114 V vs ≥ 3.05 V (PSP15871 p5) | PASS |
| PDN-33 | U4 in the burst, new topology | 3.112 V vs ≥ 3.0 V (MINI-1 T6-2 p32) | PASS |

| ID | Row | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F2 | PDN-28, BAT-81 | Gap −216…+157 mV at a full cell; every unit below once the cell reads under 3.20 V; at 2.90 V the gap is −0.30…−0.56 V (with the 2.8 V part it was −0.36…−0.70 V everywhere) | The datasheet does not say. R-02's question stands: possibly lost backup data and slow fixes | fix (decide) | (1) Ask Allystar. (2) Feed AVDD_BAK from +3.3V ahead of U25 (ECO, U9 out): ≥ VDD_GPS by construction, +2…+4 mV while the GNSS runs, 3.21–3.46 V; backup survives GNSS off-periods but not ship mode, and F3 goes away. (3) Tie it to VDD_GPS (the datasheet note): backup lost at every U25 off. (4) Firmware: GNSS off below a 3.50 V gauge reading; covers the dropout part only. A higher LDO does not work: the DQN family stops at 3.3 V, 3.6 V + 1.5 % = 3.654 V > 3.63 V, and any LDO from Pack+ drops out anyway |
| F3 | PDN-31 | 10 mA is reached already at 0.2 A system current; 53 µs and 3.4 µC per event at 1.28 A | Each cell pull (or U3 cut) under load pushes 4–10 × TI's guidance back through U9; TI: "can cause damage". A damaged U9 would show as a dead or leaky VDD_BAK. Same with the TPS7A0228 | fix (low priority) | Measure first. C64 → 0.1 µF gives ≈ 35 mA (C29 alone still meets PDN-19). A Schottky from VDD_BAK to Pack+ also works (no datasheet on file). Gone with F2 option 2 |
| N6 | PDN-30 | EN = IN = Pack+, so the 60 Ω pull-down acts only below UVLO (1.0–1.41 V); above that VDD_BAK follows Pack+ through U9 | The backup is lost whenever Pack+ goes away, as before; the discharge (≈ 0.1 ms) helps the TAU1113 need for < 0.3 V before re-power (PDF p23). SBVS277C contradicts itself on non-P discharge (§7.3.2 vs Table 9-1 p29) | note | — |
| N2, N5 | PDN-32; PDN-18 | S12 margin now 64 mV; U9 draw from Pack+ 15.2 µA = 0.133 Ah a year, 5.1 % of 2600 mAh | as before | note | — |

Assumed: R from U8 to JP4 on the +3.3V plane 20 mΩ (a 5–50 mΩ sweep moves the S12 result 0.9 mV); average cell current with the GNSS on 0–0.3 A; uniform tolerances, IFB 5 nA or uniform 0–100 nA; bias factors k_10u 0.6, k_22u_in 0.65, k_1u 0.85. The datasheets do not give: TPS7A02 load regulation below 1 mA; line regulation between VOUT + VDO and VOUT + 0.5 V; whether the 60 Ω pull-down works with VIN near 0 V; the GNSS backup current below 3.3 V or while VDD is on; the effect of breaking the backup ≥ main rule. U27 and R79 on VDD_GPS ignored (no datasheets; ≤ 0.3 % of 21 mA).

## Bottom line (after the review)

- **Decide:** nothing in this area.
- **Set in GO firmware or gauge data flash:** keep the gauge's UV Prot Threshold at 2.80 V or more (its default, 1 s delay) and keep GO firmware's ship mode below 2.9 V; together they stop the cell before the cut-off, where U8 runs short of current [finding F1, PDN-07].
- **Measure on the first boards:** scope +3.3V at U4 pad 3 during a Wi-Fi TX burst with the buzzer on, at a 2.8 V cell through 0.15 Ω (review R-07, which withdrew PDN-07); the same capture shows how U8 recovers, which stands in for its unknown phase margin [finding F1, PDN-13].
- **Changed by the review:** PDN-07: withdrawn — the corner had the SPS30 on and UVP sensed wrongly; corrected 0.940×, unreachable anyway (review R-07) [finding F1].
- **Fine:** the +3.3V set point, the supply at the ESP32 and the S12 during the burst, U8's input and capacitors, loop stability by TI's table, impedance at U4, the GNSS backup supply from U9, U8 temperature, U19, copper and vias [PDN-01 to PDN-06, PDN-09 to PDN-23, PDN-25, PDN-26].
- **Count after the review:** 0 FAIL rows stand (= 0 problems), 2 GAP (no datasheet on file for L2 or R32: get them). The tally in the design line above is from before the review [PDN-08, PDN-24].

## 1. Models and what each cannot tell

- **DC copper** (`pp_copper.py`, `pp_run.py`, port of power-path-2026-11-24): a resistor network built from the six layers of fills, tracks and vias at each net's design current. It holds no part resistances and no AC.
- **PDN copper** (`pdn_extract.py`): two-terminal resistances from the same solver. Plane inductance uses the plane-pair formula (In2 over In1, 0.130 mm): 0.24 nH, rounded up to 1 nH for vias and swept to 5 nH.
- **U8 model** (`pdn_fit.*`):
  - An ideal source behind Rr + (Lr ∥ Rd), fitted to TPS63802 Fig 10-21 p25: 139.41 mV for 0.1→1 A at VI 2.5 V with MODE low (U8's MODE pin is on GND).
  - The dip is scaled by k_vin = 1.18 for U8's 1.9 V input, extrapolated through Fig 10-22 (106.35 mV at VI 3.3 V).
  - Model B (damped, ζ 0.7, Lr 1.75 µH, Rd 0.285 Ω) is used, because the scope trace in the figure does not ring. Model A (series R-L, as on 2026-11-06) is in the sweep.
  - It cannot show dynamics below VI 2.5 V, current limit or phase margin. The source does not sag when capability runs out; PDN-07 checks that instead (current asked against Fig 10-2).
- **Transient** (`pdn_tx.cir`):
  - Source side: the cell terminal at the UVP low corner (2.408 V) before the burst, behind 45 mΩ and 50 nH. Fuse F2 (battery), Q6, R8, Q3, the BATFET, U19 and R32 at their worst, with the routed copper. All input-side capacitors are included. U8's input is constant power Vout·Iout/η with a 0.5 µs lag.
  - Output side: capacitors at −20 % with assumed DC-bias, ESR and ESL. U4 and U16 each have their own ground copper.
  - Load at t = 100 µs: U4 27→426 mA in 1 µs (MINI-1 v1.4 Tables 6-8, 6-5), S12 +20 mA (PSP15871 p3), buzzer 0.25 A at half duty, 2.7 kHz (analog-discretes `buzzer_sweep.txt` worst corner). Everything else draws DC.
  - Not modelled: the module's internal decoupling, the real burst shape and length, the S12 pulse shape.
- **Impedance** (`pdn_zu4.cir`): 1 A AC into U4 pad 3.
- **DC at the cut-off:** calc rows using a closed form for a constant-power load.
- **Sweep:** `pdn_sweep.txt` (23 cases); `pdn_tx.png` shows the waveforms.
- **Heat:** `pp_heat.py` plate model, copper loss only, h = 10 W/m²K.

## 2. Results

**Terms in this file**
- Each row is one question about the circuit, with its result, the limit, and the datasheet that gives the limit.
- Result = simulated or calculated, not measured on a board.
- **Cut-off (hardware UVP, undervoltage protection):** the lowest cell voltage before the gauge (U3) disconnects the battery, about 2.44 V; the moment the supply is weakest while the unit still runs. The gauge's default UV setting (2.80 V, 1 s delay) and GO firmware's ship mode (below 2.9 V) act first, so the cut-off is the last backstop.
- **UVP low corner:** the cut-off at the low end of its tolerance, 2.408 V at the cell (2.438 V − 30 mV); the transient starts there.
- **Corner:** every tolerance pushed the bad way at the same time.
- **Burst:** Wi-Fi transmitting at 5 GHz, the S12 measuring CO2 and the buzzer sounding, all three at once at the cut-off; the heaviest moment for the 3.3 V rail.
- **"×":** what is used divided by what the part can take; it must not exceed 1×.
- **OTG exit:** the cell voltage, 2.7–2.9 V, below which the charger U5 stops the boost (OTG) that makes the SPS30's 5 V from the cell.
- Values in [ ] are the lowest to highest with every part tolerance taken into account.

**Parts in this file**
- U8 (TPS63802DLAR): buck-boost converter that makes +3.3V from the cell.
- L2 (XGL4020-471MEC, 0.47 µH): U8's coil.
- U4 (ESP32-C5-MINI-1): the Wi-Fi module, the main processor.
- U16 (Senseair S12): CO2 sensor, on VDD_SW behind load switch U25 (TPS27081ADDCR).
- U9 (TPS7A0228DQNR): LDO that makes 2.8 V for the GNSS backup supply (VDD_BAK) of U18 (TAU1113).
- U19 (LM66200DRLR): switch that chooses battery or USB ahead of U8.
- R32 (50 mΩ 0805, LCSC C247602): resistor between U19 and U8.
- U3 (BQ27742YZFR-G1): gauge and protector; it makes the cut-off.
- U5 (BQ25628RYKR): charger; its OTG boost feeds the SPS30.

| ID | Check | Result (sim/calc) | Limit | Status | Source of the limit |
|---|---|---|---|---|---|
| PDN-01 | What does U8's +3.3V really come out at, with the tolerances of R22, R24 and the IC? | 3.333 V [3.207…3.463] | 3.05…3.6 V, the range every part on this rail accepts | PASS | TPS63802 (SLVSEU9D) p6, p7, T10-5; S12 (PSP15871) p5; ESP32-C5-MINI-1 T6-2 |
| PDN-02 | Is R24, the lower resistor of the feedback divider, within TI's bound? | 91 kΩ | ≤ 100 kΩ | PASS | TPS63802 §10.2.2.5 |
| PDN-03 | Is the supply at the ESP32 (U4) still enough during the burst? | 3.113 V | ≥ 3.0 V; below this the ESP32 may reset | PASS | ESP32-C5-MINI-1 T6-2 p32 |
| PDN-04 | The supply at the S12 (U16) at the same moment, which also passes through load switch U25 | 3.111 V | ≥ 3.05 V | PASS | S12 (PSP15871) p3, p5 |
| PDN-05 | Does U8's input, at its lowest in the burst, stay above the point where U8 shuts down? | 1.694 V | ≥ 1.3 V (U8 shuts down at 1.29 V) | PASS | TPS63802 T8.3 p5, p6 |
| PDN-06 | The same as PDN-05, calculated as DC with every load at its peak at once and all the time | 1.945 V [1.890…1.997] | ≥ 1.3 V | PASS | as PDN-05 |
| PDN-07 | Does U8 supply enough current during the burst: how many times what U8 can deliver, at its input voltage of that instant, does the load ask? | 1.085×: 1.09 A asked, but U8's input has fallen to 1.69 V, where U8 delivers about 1.0 A (the 2 A rating on the datasheet's first page holds for VI ≥ 2.3 V) | ≤ 1× (no more than U8 can deliver); past it +3.3V sags and the ESP32 may reset | FAIL — withdrawn by the review (R-07): the corner had the SPS30 on below the OTG exit and the UVP at the wrong sense point; corrected, 0.940× (REV-03, the review's re-run of this bench). With the gauge cutting at 2.80 V it is 0.51–0.61×, and GO firmware (ESP32) already requests ship mode at 2.9 V (`go_power.h:427`), so this point is reached only if that firmware is not running | TPS63802 Fig 10-2 (a typical curve) |
| PDN-26 | The same as PDN-07, calculated as DC: the ESP32 asks 0.6 A plus the peaks of the other loads | 0.744× [0.701…0.795] | ≤ 1× | PASS | ESP32-C5-MINI-1 T6-2; TPS63802 Fig 10-2 |
| PDN-08 | Does L2 carry the highest current without saturating (TI asks for 1.2 times the peak)? | unknown: no L2 (XGL4020-471) datasheet | Isat ≥ 3.16 A; past it L2 loses inductance and U8 can reach its current limit | GAP | TPS63802 Eq 2 p18 |
| PDN-09 | Does the peak current in L2 reach U8's 4 A current limit? If it does, U8 delivers less | 2.38 A [2.18…2.64] of 4 A, 0.594× [0.544…0.659] | ≤ 4 A (1×) | PASS | TPS63802 p6, Eq 2, T10-1 |
| PDN-10 | How much capacitance does U8's input capacitor (C38) keep after the loss at 4.4 V? | 11 µF [8.8…13.2] | ≥ 4 µF | PASS | TPS63802 T8.3 |
| PDN-11 | How much capacitance do U8's output capacitors beside it (C36 + C37) keep at 3.3 V? | 24.2 µF [19.4…29.0] | ≥ 7 µF | PASS | TPS63802 T8.3 |
| PDN-12 | Is L2, with its tolerance, inside the range TI allows? | 376…564 nH | 370…570 nH | PASS (only 6 nH to spare at each end) | TPS63802 T8.3 |
| PDN-13 | Does U8 regulate steadily, without oscillating, with L2 and these capacitors (checked against TI's table)? | the values are in table T10-1 (0.47 µH; capacitors nominal ~72 µF on +3.3V, ~96 µF in total) | must be in the table | PASS (looked at and signed) | TPS63802 T8.3, T10-1, §10.2.2.3 |
| PDN-14 | Is the 3.3 V rail at the ESP32 stiff enough: peak impedance from 1 kHz to 1 MHz? The lower it is, the less the supply dips on a current step | 0.278 Ω at 19.5 kHz | ≤ 0.70 Ω (a dip of at most 0.3 V when the ESP32 draws 0.426 A) | PASS | calculated from ESP32-C5-MINI-1 T6-2 |
| PDN-15 | What does U9 feed on the board as assembled? | the GNSS backup supply (U18) with C29 and C64 only; the CO read-out wired to it (U22, U23, C76, C79, R72) is not fitted | — | PASS (looked at) | netlist, BOM |
| PDN-16 | The GNSS backup supply (VDD_BAK) at the cut-off, where U9's input is too low to make 2.8 V | 2.229 V [2.190…2.268] | ≥ 1.8 V, the GNSS minimum | PASS | TAU1113 p8; TPS7A02 (SBVS277C) p6 |
| PDN-17 | The same as PDN-16, during the burst | 2.057 V | ≥ 1.8 V | PASS | TAU1113 p8 |
| PDN-18 | The current U9 must supply, against what it can | 15.06 µA | ≤ 200 mA | PASS | TAU1113 p8; TPS7A02 |
| PDN-19 | Is U9's output capacitor (C29), at its real value, inside TI's range? | 0.85 µF [0.68…1.02] | 0.5…22 µF | PASS | TPS7A02 p5 |
| PDN-20 | Does U9's input capacitor (C35) reach TI's recommended minimum? | 1 µF | ≥ 1 µF | PASS | TPS7A02 p5 |
| PDN-21 | U8's chip temperature at the highest continuous load, in a 60 °C room | 93.9 °C | ≤ 125 °C | PASS | TPS63802 p5 |
| PDN-22 | Peak current through U19 during the burst | 2.394 A | ≤ 2.5 A | PASS (close, see N1) | LM66200 (SLVSG04) T6.1 |
| PDN-23 | Is U19's battery-side input (VIN2), at its lowest in the burst, still enough for U19 to work? | 1.957 V | ≥ 1.6 V | PASS | LM66200 T6.3 |
| PDN-24 | How hot does R32 get at the cut-off, against the watts it can take? | 179 mW | unknown: no R32 datasheet (C247602) on file; the LCSC listing gives 250 mW | GAP | — |
| PDN-25 | The power via that carries the most current on the board, against the rule of 1 A per 0.3 mm drill | 1.155 A in a 0.35 mm drill = 0.99× | ≤ 1× | PASS (close, see N3) | layout rule PWR-52 (1 A per 0.3 mm drill, TI 2015; pcb-layout-rules) |

## 3. Findings

- **F1 (note; was fix, review R-07), PDN-07.**
  - After the review: withdrawn as a FAIL. Review R-07 found the corner worse than the board can reach. The SPS30 was on, although the charger's OTG boost that feeds it stops below 2.7–2.9 V (the OTG exit), and the UVP was applied at the cell terminal instead of the gauge's sense point. Corrected: 0.940× (REV-03), with U19 at 2.30 A. With the gauge's default UV of 2.80 V the corner is not reached at all. The margin at the corrected corner is thin and rests on a typical curve; the SHT4x heater would take back about 0.09 (review R-12).
  - Evidence before the review: at the UVP low corner, with the worst series parts (about 0.26 Ω) and the buzzer at 0.25 A, U8's input reaches 1.69 V. The typical capability there is about 1.0 A against 1.09 A asked, 1.085×.
  - Sweep: 1.58× with a 0.10 Ω cell; 3.1× with 0.15 Ω; 1.86× with the UVP at its 2.340 V option; 0.91× with the buzzer at 0.198 A; 0.84× with R32 at 0 Ω; 0.51–0.61× at the gauge's UV threshold of 2.80 V (BQ27742 technical reference SLUUAX0C p66).
  - What it would do: +3.3V browns out during a beep plus a TX burst near empty, and the ESP32 resets; the user sees the unit restart with an almost empty battery. It can happen only if the gauge data flash lowers or disables UV Prot Threshold and GO firmware's ship mode is not running.
  - What to do: keep UV Prot Threshold at 2.8 V or more in the gauge data flash (its default). Optional: no beeping during TX near empty in GO firmware; R32 → 0 Ω if its purpose allows. Bench check: scope +3.3V at U4 during TX plus buzzer through 0.15 Ω, at a 2.4 V cell as the area proposed, or at 2.8 V, the lowest the review expects the unit to reach.
  - GO firmware (ESP32), 2026-12-01: it already requests ship mode when the cell reads below 2.9 V on battery for 3 polls in a row (`firmware-core-go` branch `go/test/hw-v3.x` 9d546d93, `products/go/main/go_power.h:427`, `go_power.cpp:233`). The gauge's own UV (default 2.80 V, 1 s delay; SLUUAX0C p60) stays behind it. The cut-off is then reached only if that firmware is not running; the hardware UVP at 2.44 V is the last backstop.
- **N1 (note), PDN-22.** U19 carries 2.39 A of its 2.5 A absolute maximum (2.30 A at the review's corrected corner, REV-03). With a 0.10–0.15 Ω cell it reaches 2.54–2.71 A, which only the 4 A rating for 1 ms at 2 % duty covers. The gauge UV setting of finding F1 removes it.
- **N2 (note), PDN-04.** The S12 has 61 mV of margin (45 mV in the case with every assumption adverse). U25 alone drops 4.3 mV. Nothing to do.
- **N3 (note), PDN-25.** The SW via under U5 runs at 0.99× PWR-52 (0.95× with a 132 mA buzzer), about 4 K of IPC rise. PWR-52 is a rule of thumb, not a rating. Nothing to do.
- **N4 (note), PDN-12.** L2 clears the effective range by 6 nH at each end, before current derating.
- **N5 (note), PDN-15/18.** U9 is enabled from Pack+, which sits before the BATFET, so the GNSS backup draws 15 µA from the cell even in ship mode: about 0.13 Ah, or 5 % of the 2600 mAh cell, per year. A unit stored in ship mode loses that much charge.

## 4. Against the earlier results (2026-11-25 on board 4e7d0954 → now)

- USB/VBUS: 1.8 / 6.5 → 1.8 / 6.6 mΩ.
- SW: 1.8 mΩ, unchanged. Its hottest via went from 1.06 A in a 0.4 mm drill to 1.155 A in a 0.35 mm drill, because the coil current rose from 2.83 to 2.95 A with the 0.25 A buzzer.
- Pack+: 11.6 → 12.7 mΩ.
- CELL-: 6.0 → 0.7 mΩ (R-V3-57 moved Q6 beside fuse F2 (battery)).
- PMID: 26.4 → 28.4 mΩ.
- +3.3V to all loads: 811 mA at 6.3 mV (7.8 mΩ) → 929 mA at 5.1 mV (5.5 mΩ). U8 to U4 alone: 4.7 → 4.9 mΩ.
- VDD_SW to JP5: 53.5 → 39.4 (the starting figure recorded with R-V3-62, not solved here) → 61.0 mΩ after R-V3-62 (power planes moved 1 mm back from the GNSS antenna). That is 1.3 mV, immaterial.
- VDD_SPL: 48 → 6.2 mΩ. VDD_S12: 24.5 → 8.4 mΩ. VDD_BAK: 346 → 382 mΩ.
- Buzzer and GND are now routed: GND 1.8 mΩ on battery, 2.2 mΩ while charging.
- Copper loss while charging: 186 → 193 mW (GND included); highest copper rise 4.4 → 4.7 K at (156.4, 116.2).
- U8 input at a 3.0 V cell: 2.64 → 2.58 V.
- Parts budget: substantially unchanged. New cut-off line: U8 input 1.89 A at 1.89 V, U19 217 mW (+24 K), R32 178 mW.
- Load step, against droop_3v3 of 2026-11-06 (re-run in `droop_3v3_2026-11-06.txt`): U4 went from 3.162 V to 3.113 V, and S12 from 3.166 V to 3.111 V; the dip grew from 39 mV to 92 mV. The reasons:
  - the TX, buzzer and S12 steps now happen at the same instant;
  - the damped model B replaces the series model (model A on the 3.1 board gives 71 mV);
  - k_vin 1.18 accounts for the low input;
  - the capacitors carry −20 % and DC-bias, including C21's 22 µF/10 V 0402 at U4;
  - the copper is the routed board's.

## 5. Not settled

- XGL4020-471 datasheet: Isat ≥ 3.16 A needed, and the inductance at 2.6 A.
- R32 rating.
- Capacitor bias curves for CL21A226MAYNNNE, CGA0402X5R226M100GT, C96446, C6119795 and C7500380. The sweep moves U4 between 3.107 and 3.125 V.
- TPS63802 below VI 2.5 V. Fig 10-2 is a typical curve only; a bench capture at U4 would settle it.
- Cell resistance at end of discharge and cold.
- bq27742 settings (gauge data flash; the battery area).
- TX burst shape and length; the hardware UVP waits 31.25 ms before opening.
- S12 pulse shape.
- U8 phase margin.
- U25's on-resistance at VGS −2.9 V (85 mΩ used).

Assumed values and the ranges swept:
- R_cell 45 mΩ (0.10, 0.15 Ω); L_cell 50 nH (200 nH)
- R_Q3 35 and R_Q6 27 mΩ (typical 24.5 and 18.5); η 0.88 (0.90); η_otg 0.85; P_sps 0.4 W (also off)
- k_vin 1.18 (1.0, 1.3); k_fit 0.5 (0.6); all bias factors (low and high sets); C_tol 0.8 (1.0); ESR/ESL (ESL ×2)
- L_33 1 nH (5 nH); R_far, L_far, R_sw_caps
- I_U4_pre 27 mA (110 mA); I_buz 0.25 A (0.198, 0.132, 0)
- f_sw ±20 %; k_reg ±0.4 %; Ta_max 60 °C
- NAND, ePaper and U20 loads carried over from pp_run (2026-11-06)

## 6. Re-run (from the repository root)

```
cd design/airgradient-go-main/simulation/pdn-3v3
mkdir -p work/proj
cp ../../../../PCB/airgradient-go-main/airgradient-go-main.kicad_pcb ../../../../PCB/airgradient-go-main/airgradient-go-main.kicad_pro ../../../../PCB/airgradient-go-main/*.kicad_sch ../../../../PCB/airgradient-go-main/*-lib-table work/proj/
cp ../../layout/project_rules.dru work/proj/airgradient-go-main.kicad_dru
sh run.sh work/proj/airgradient-go-main.kicad_pcb    # or: sh run.sh --json IN/board.json
```

`run.sh` runs: dump.py --fill → pp_run → pdn_extract → pp_plot → pp_heat → parts_budget → pdn_fit → assert_check → pdn_sweep. Large files go to `$WORK` (default `./work`); keep `work/` out of git. For the review rows: `kicad-cli sch export netlist` and `kicad-cli sch export bom` (fields Reference, Value, Footprint, DNP, LCSC).

*Written by the `pdn-3v3` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![+3.3V during a Wi-Fi TX burst with the S12 and the buzzer at their peaks.](pdn_tx.png)

*+3.3V during a Wi-Fi TX burst with the S12 and the buzzer at their peaks.*

![DC current density, each power net at its largest design current.](power-heat-overview.png)

*DC current density, each power net at its largest design current.*

![Copper heating estimated from the DC current density.](power-heat-thermal.png)

*Copper heating estimated from the DC current density.*

![Charger U5 next to USB1 (numbers: amps in a via).](zoom-charger.png)

*Charger U5 next to USB1 (numbers: amps in a via).*

![BMS: R8, Q3, U3.](zoom-bms.png)

*BMS: R8, Q3, U3.*

![Cell minus path: F2, Q6, NT1.](zoom-cell-minus.png)

*Cell minus path: F2, Q6, NT1.*

![ORing and DC/DC: U19, R32, U8, L2.](zoom-dcdc.png)

*ORing and DC/DC: U19, R32, U8, L2.*

![+3.3V into U25, VDD_SW to JP4, VDD_S12 to U16 (on this board JP4 still took VDD_SW).](zoom-switched.png)

*+3.3V into U25, VDD_SW to JP4, VDD_S12 to U16 (on this board JP4 still took VDD_SW).*

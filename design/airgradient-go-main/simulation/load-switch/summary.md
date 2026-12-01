# Load switch U25 and the switched rail VDD_SW: simulation, revision 3.1

Design: branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic sha1 `1039b1a5`. Inputs are the snapshot of that commit: `sch.net`, `bom.csv`, `board.json`, `parasitics.json`. Area: U25 TPS27081A, VDD_SW, JP1 to JP8, and what reaches parts on VDD_SW while it is off. Assertion file `load-switch.json` (written by `make_json.py`), checker output `assert_check.txt`, waveforms `lsw_waves.png`.


## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

**Status:** R-01 is closed: with the rail off the board draws only 7.3 µA more. Two decisions are left: the GNSS backup supply below its main supply, and R80 51K or 10K. **Corrected by the review:** the typical backup-minus-main gap is −6 mV, not −31 mV; the low-cell point to judge is the 2.80 V UV cut (−0.40 to −0.66 V), not 2.438 V, which the default data flash never reaches; the review recommends R80 10K (R-15).

Board sha1 `842d8600`, root schematic sha1 `abdac7e8` (working tree of `v3-fixed-parts`). JP1–JP4 and JP6 were turned, so the sensors run from +3.3V. Only the GNSS (U18 through JP5, net VDD_GPS) and R80 51K sit behind U25. D9 and R79 are on the TX line, U27 on the RX line, and U9 is now TPS7A0233P. Rows 42 → 64: 35 superseded (kept with claim, limit, bench and last result, not evaluated; the checker prints them as PASS "looked at") and 29 live: 21 PASS, 2 FAIL, 6 GAP. New benches: `lsw_on_g.cir`, `lsw_on_g_enlow.cir`, `lsw_off_g.cir`, `lsw_off_g_pd.cir`, `lsw_bf_g.cir`, with the includes `lsw_switch_g.inc`, `lsw_gps_loads.inc`, `lsw_gps_lines.inc`. Sweep: `gps_off_sweep.py` → `gps_off_sweep.txt` (28 variants plus bisections). Waveforms: `lsw_gps_waves.png`. `backfeed_nets.py` now reads the jumpers from the netlist, follows diodes and marks Ioff parts. The first run is kept as `assert_check_2026-11-30.txt`, `backfeed_nets_2026-11-30.txt`, `load-switch_2026-11-30.json`. **Review R-01 is closed.**

![Re-run 2026-12-01, board 842d8600. Top left: switch-on with only the GNSS behind U25 (EN_SW released at 1 ms; U25 current ×20). Top right: +3.3V at U4 during switch-on, change in mV. Bottom: VDD_GPS and U18 RXD1 after switch-off, while tracking (left) and after the power-down command with worst-case capacitors (right); red dotted line = Tuya's 0.3 V limit (PDF p23), dash-dot line = the 4 s firmware off time.](lsw_gps_waves.png)

*Re-run 2026-12-01, board 842d8600. Top left: switch-on with only the GNSS behind U25 (EN_SW released at 1 ms; U25 current ×20). Top right: +3.3V at U4 during switch-on, change in mV. Bottom: VDD_GPS and U18 RXD1 after switch-off, while tracking (left) and after the power-down command with worst-case capacitors (right); red dotted line = Tuya's 0.3 V limit (PDF p23), dash-dot line = the 4 s firmware off time.*


- **Decide:**
  - U9 at 3.3 V does not settle review R-02 [F5; LSW-61, LSW-62]. With a charged cell the GNSS backup supply VDD_BAK sits −210 to +146 mV from the main supply VDD_GPS (−31 mV nominal); at the 2.438 V cut-off it is 0.74–1.05 V below. pdn-3v3 PDN-28 gets the same within 11 mV. The fix that meets the rule at every corner: feed AVDD_BAK from +3.3V ahead of U25 and remove U9 (pdn-3v3 F2, option 2).
  - R80 51K or 10K [F6]. With 51K, VDD_GPS and RXD1 fall below 0.3 V only while the summed leakage stays under about 2–3 µA, which no datasheet on file gives; at the values assumed here they settle at 0.19 V and 0.24 V. With 10K they settle at 0.04 V and 0.09 V and reach 0.3 V in 0.4 s; the cost is 0.33 mA more while the GNSS runs (2 % of its 16 mA).
- **GO firmware:**
  - Power cycle of the GNSS: send the power-down command, wait 500 ms, take EN_SW low, keep it low for at least 4 s with R80 51K (at least 1 s with 10K), then switch on [N9].
  - While the GNSS is off, make U0TXD an input with its pull-down, as Tuya PDF p25 asks: RXD1 then settles at 88 mV instead of 239 mV, and 0.3 V comes at 1.0 s instead of 2.7 s [F6].
  - Never leave U0RXD floating while the GNSS is off: keep its pull-up on [N11].
  - After a cold start (cell inserted), power-cycle the GNSS once [N10].
  - Do not leave the rail on with the GNSS in software standby; switch U25 off instead [N12].
  - Dropped: "U0TXD low before switch-off" and "no pull on IO9 while the rail is off".
- **Measure on the first boards:** VDD_GPS and RXD1 with the rail off, at 60 °C and at room temperature, with U0TXD high; the time from EN_SW low until both are below 0.3 V; the VDD_SW rise time [F6, N1; LSW-38, 48, 49, 53].
- **Fine:**
  - Switch-on: 50.7 mA inrush, 2.39 V/ms, a 0.68 mV dip at U4.
  - Switch-off: no negative spike; 31 mW peak in U25.
  - VDD_GPS is 3.16 V at 200 mA and the lowest +3.3V; U25 reaches 60.4 °C.
  - With the rail off, +3.3V supplies 7.3 µA more (was 1.84 mA), against the 16 mA saved; the off rail sits at 0.19 V (was 1.70 V).
  - VDD_BAK stays at or below 3.35 V, and VDD_BAK cannot feed VDD inside the module (Tuya p27).
  - With the GNSS on, D9 sees a reverse voltage of only a few mV.
  - Back-feed: no path conducts any more; two paths only leak (D9, U27).
- **One change beyond the design change:** LSW-11's limit is replaced by the −2.5 V row, as review R-08 asked (FAIL → PASS).

| ID | Claim | Result vs limit (source) | Status |
|---|---|---|---|
| LSW-02…10, 12…15, 19…37, 39, 41, 42 | 35 rows for the sensors on VDD_SW, case b, and U9 at 2.8 V | superseded 2026-12-01; claim, limit, bench and last result kept; each row names its replacement | superseded |
| LSW-11 | U25 gate voltage (VGS) at the lowest +3.3V | 2.995 V [2.91…3.08] vs ≥ 2.5 V, the RQ1(on) row at −2.5 V (TPS27081A p5); limit replaced per review R-08 | FAIL → PASS |
| LSW-18 | Rail state after a U4 reset | unchanged: a GNSS switched off stays off until firmware writes P6 | PASS |
| LSW-40 | PRRSTX held 10 ms after both supplies come up | pin 9 still not connected (user decision); covered in firmware (N10) | GAP |
| LSW-43 | VDD_GPS 4 s after EN_SW low; power-down command first; worst-case capacitors | 0.199 V vs ≤ 0.3 V (Tuya PDF p23 §5.2.2); crosses 0.3 V at 2.31 s | PASS |
| LSW-64 | Same, at U18 RXD1 | 0.249 V vs ≤ 0.3 V; crosses at 2.71 s | PASS |
| LSW-44 | VDD_GPS 4 s after EN_SW low, switched off while tracking | 0.191 V vs ≤ 0.3 V; crosses at 1.60 s (RXD1 at 1.95 s) | PASS |
| LSW-45 | VDD_GPS settled, rail off, U0TXD high | 0.189 V vs ≤ 0.3 V (p23), at the assumed leakages | PASS |
| LSW-46 | U18 RXD1 settled, rail off | 0.239 V vs ≤ 0.3 V (p23; p25) | PASS |
| LSW-47 | Extra +3.3V current, rail off | 7.3 µA (U25 2, R33 3.3, D9 1, U27 1 µA) vs ≤ 16 mA saved (Tuya p21) | PASS |
| LSW-48 | D9 reverse leakage at 3.46 V and 60 °C ≤ 1.7 µA (3.3 µA if nothing else leaks) | no RB751V40 datasheet | GAP |
| LSW-49 | U27 Ioff ≤ 2.5 µA (7.4 µA if nothing else leaks) | no SN74AUP1G34 datasheet | GAP |
| LSW-50 | VDD_BAK cannot hold up VDD_GPS | Tuya PDF p27: "no diode between AVDD_BAK and VDD"; any leakage must stay < 1.3 µA (6.1 µA if nothing else leaks) | PASS (looked at) |
| LSW-51 | U25 peak current at switch-on | 50.7 mA vs ≤ 3 A (TPS27081A p3) | PASS |
| LSW-52 | +3.3V at U4 during switch-on, low corner | 3.205 V vs ≥ 3.0 V (MINI-1 T6-2) | PASS |
| LSW-53 | VDD_SW rise, 10–90 % | 1.12 ms (EN_SW 3.31 V), 1.70 ms (EN_SW 2.2 V) vs 1.44–2.16 ms (R-V3-39); the model is outside its fit (review R-09) | GAP until measured |
| LSW-54 / 56 | U25 PFET peak power, switch-on / switch-off | 92.8 mW / 31.3 mW vs ≤ 857 mW (p3, p4) | PASS |
| LSW-55 | Negative spike at turn-off | none: VOUT − R2 ≥ +0.19 V vs ≥ −0.1 V (p3) | PASS |
| LSW-57 | U25 junction temperature at the GNSS maximum, 200 mA | 60.4 °C vs ≤ 105 °C (p4; Tuya p19) | PASS |
| LSW-58 | VDD_GPS at the lowest +3.3V and 200 mA | 3.164 V vs ≥ 2.0 V (Tuya p19) | PASS |
| LSW-59 | R80 draws 65 µA (62–69 µA) whenever the rail is on | no standby budget exists (review REV-17) | GAP |
| LSW-60 | R80 power | 0.238 mW vs 62.5 mW (1/16 W assumed) | PASS |
| LSW-61 | VDD_BAK ≥ VDD_GPS, charged cell | −30.5 mV [−210…+146 mV] vs ≥ 0 V (Tuya PDF p22 §5.1) | FAIL |
| LSW-62 | Same at the 2.438 V cut-off, U9 in dropout | −0.89 V [−1.05…−0.74] vs ≥ 0 V (TPS7A02 p6: VDO 270 mV at 200 mA) | FAIL |
| LSW-63 | VDD_BAK at its highest | 3.35 V vs ≤ 3.63 V (Tuya p16, p19) | PASS |

| ID | Row | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F5 | LSW-61, 62 | −210…+146 mV with a charged cell; once Pack+ is below 3.20–3.46 V, U9 is in dropout and every unit is below; at 2.9 V (ship mode) −0.30…−0.56 V | The datasheet does not say. Possibly lost backup data, so slow fixes after each power cycle | fix (decide); review R-02 stays open | Ask Allystar. AVDD_BAK from +3.3V ahead of U25, U9 out: main = backup − 2–4 mV; the backup survives GNSS off periods but not ship mode. Firmware alone (GNSS off below a 3.5 V cell) covers only the low-cell part |
| F6 | LSW-43–46, 64; GAP 38, 48, 49 | Settled 0.19 V (VDD_GPS) and 0.24 V (RXD1); the margin is gone at U25 3.3 µA, D9 1.7 µA, U27 2.5 µA, or 1.3 µA from AVDD_BAK. TPS27081A p5: 2 µA typ at 85 °C and 5 V | A warm unit may never get under 0.3 V. Tuya p23: residual voltage can upset the next power-on, and a power cycle is now the only reset | note (thin margin on assumed inputs) | Measure warm. U0TXD as input with pull-down while off. Or R80 → 10K |
| N1 | LSW-53 | 1.12 / 1.70 ms vs 1.44–2.16 ms | Inrush 50.7 mA, harmless | note | Measure tRISE |
| N9 | LSW-43, 44, 64 | 0.3 V reached at 2.31 s (VDD_GPS) and 2.71 s (RXD1); up to 3.71 s across the sweep | Switching on sooner restarts the receiver from a residual voltage | note (firmware) | Keep EN_SW low ≥ 4 s |
| N10 | LSW-40 | At cell insertion both supplies rise together; PRRSTX is not connected (p22 §5.2.1 asks > 10 ms) | The receiver may start badly after a cold start | note (firmware) | One power cycle after a cold start |
| N11 | backfeed_nets (U27) | With VDD_GPS off, U27's output is high impedance; MCU_RX (76 mm of trace) is held only by U0RXD's 45 kΩ pull-up | Without the pull-up the input floats: noise bytes | note (firmware) | Keep a pull on U0RXD |
| N12 | LSW-59 | 65 µA through R80 whenever U25 is on | 1.6 mAh a day if the rail stays on with the GNSS idle | note (firmware) | Switch U25 off |
| closed | F1–F4, N5 (R-01) | No I2C part on VDD_SW; D9 blocks U0TXD; rail-off extra current 7.3 µA (was 1.84 mA); off rail 0.19 V (was 1.70 V) | — | — | — |

Assumed or not checked: D9 reverse leakage 1 µA at 3.3 V and 60 °C (forward 0.26 V at 1 mA, not used off); U27 Ioff 1 µA into VCC; TAU1113 VDD current after the power-down command 0 (slowest fall), unpowered leakage 1 MΩ, stop voltage 1.7 V (swept 1.5–1.95 V), internal capacitance 2.2 µF (swept 0–4.7 µF), AVDD_BAK → VDD current 0 (swept to 15 µA); "IO power below 0.3 V" (p23) read as the pin levels too; U25 off leakage 2 µA (typical at 85 °C and 5 V, no maximum at 3.3 V and 60 °C, LSW-38 GAP); C65 without a DC-bias curve (nominal for inrush, +20 % for the decay); resistors 1/16 W assumed; parasitic resistances summed over all segments (upper bounds). ESP32 chip datasheet v1.5 conflict: Table 2-1 p20 gives U0TXD "IE, OE" after reset, Appendix Table 7-1 p90 "WPU"; U0TXD is high either way. UART levels and edges belong to buses-levels; reverse current into U9 to pdn-3v3 (PDN-31).

## Bottom line (after the review)

- **Decide:** the switched rail VDD_SW cannot really be switched off. With U25 off, the I2C pull-ups and U0TXD feed it to 1.45–2.72 V through the parts' pins. This is the one "stop" decision of the board (review R-01: the rail is back-fed, the parts stay half powered). Choose (a) isolate the bus from the switched parts, add a discharge resistor and take U0TXD low before switching off, or (b) GO firmware never switches VDD_SW off [findings F1–F4]. Also decide the GNSS backup supply, which sits below its main supply: ask Allystar, then probably tie the backup to the main supply (review R-02: backup must be at or above main) [finding F5].
- **Set in GO firmware or gauge data flash:** U0TXD low or an input before any switch-off; no pull on IO9 while the rail is off; no pull-down on IO27 in sleep; write U17 P6 or pulse EXP_RST at boot [findings F2, N4, N5].
- **Measure on the first boards:** with the rail off, VDD_SW, SDA, SCL and the +3.3V current awake and asleep, with U0TXD high and low, and whether the S12 answers after off-on cycles of 1 s and 30 s; the VDD_SW rise time; U25's leakage into VIN when off [findings F1, N1; LSW-02, LSW-38].
- **Changed by the review:**
  - LSW-11: withdrawn — TPS27081A p5 gives 85 mΩ at VGS −2.5 V; the review's check REV-02 passes (review R-08: wrong limits) [finding N2].
  - LSW-23: withdrawn — S12 "VBB + 0.3 V" is a recommended condition; its absolute limit, ±15 mA, is met (review R-08) [finding F3].
  - LSW-02: now GAP until measured — the U25 model is outside its fit; measure the VDD_SW rise (review R-09: model-driven results) [finding N1].
  - LSW-19, 34, 36, 37: jumper setup not built — case b; JP7 and JP8 are bridged 1-2 on the board (review R-11) [findings F1–F3, N3].
- **Fine:** switch-on (slew, 81 mA inrush, the S12 supply ramp), +3.3V at the ESP32 during switch-on, the S12 supply with every switched load at peak, U25 temperature and dissipation, the EN_SW levels, and no negative spike at turn-off [LSW-01, LSW-03 to LSW-10, LSW-12 to LSW-18, LSW-26, LSW-28, LSW-35, LSW-41, LSW-42].
- **Count after the review:** 9 FAIL rows stand (= 2 problems: review R-01 with 8 rows, review R-02 with LSW-39), 6 GAP. The tally line in §2 below is from before the review.

**Jumpers as read from the board.** All eight are `SolderJumper-3_P0.9mm_Bridged12_Pad0.6x1.0mm`. Each has the footprint's copper bridge, a polygon from x −0.7 to −0.2 mm on F.Cu (B.Cu for JP1), joining pad 1 (x −0.9) and pad 2 (x 0). On all eight, pads 1-2 are joined, none is cut, and no copper reaches pad 3.
- **Case a (simulated, as built):** JP1 to JP6 on VDD_SW (U10 SGP41, U12 SHT4x, U13 SPL07, U16 S12, U18 TAU1113 VCC, CN3 pin 5); JP7 and JP8 on +3.3V (U17 TCA6408A, U14 LIS2DH12).
- **Case b (hypothetical, not built):** all eight on VDD_SW (JP7 and JP8 cut 1-2 and bridged 2-3).

## 1. What was simulated, on which model, and what each model cannot tell

- **U25 itself** (`tps27081a.lib`, `cal_fit.py`, `lsw_calib.cir`).
  - U25's Q1 (the datasheet's PFET pass switch inside U25): level-1 model fitted to RQ1(on) typ (TPS27081A SLVSBE9E p5, 44 mΩ at −3 V and 155 mΩ at −1.2 V). It then gives 84 mΩ at −1.8 V (82 typ) and 55 mΩ at −2.5 V (50 typ).
  - U25's Q2 (the datasheet's NMOS inside U25 that drives Q1's gate): level-1 model fitted to Table 2 p11 at VIN 1.2 V and 5 V (the datasheet's R1 10k, R2 1k, C1 1 µF). The 3.3 V entry is held out: the model gives 1.694 ms against 1.89 ms, −10 % (LSW-01).
  - Cgs and Cgd are assumed at 500 pF and 100 pF. The rise time moves less than 0.5 % between 100/30 pF and 1.5 nF/400 pF.
  - Cannot tell: U25's Q2 VGS at a tenth of Table 2's current is an extrapolation. A Q2 model with a 1.0 V threshold fitted to the 3.3 V entry alone gives 1.37 ms instead of 1.10 ms for the GO values. No temperature. The off-state leakage is a parameter, because the datasheet does not give it for the datasheet's R1 = 100k (R76).
- **+3.3V at U4** (`lsw_rail.inc`, `fit_u8.py`).
  - U8 is a 3.308 V source behind 5 mΩ and L_u8 = 300 nH. L_u8 is fitted to Figure 10-21 p25: MODE low as on GO, a 0.1 → 1 A step in 1 µs gives −139.41 mV, with one 22 µF at 12 µF effective (assumed).
  - Board capacitors are 26 µF effective at U8 and 10 µF at U4 (assumed); U4 draws 0.1 A (assumed).
  - Cannot tell: the model has no control loop and no PFM bursts, so it shows the first droop only. The detailed +3.3V model is pdn-3v3's.
- **Switch-on** (`lsw_on_a.cir`, `lsw_on_b.cir`, `lsw_on_a_enlow.cir`).
  - Parts: U25 model, R76, R77, C89, C90; R33 1M with 25 pF on EN_SW (assumed).
  - Every node capacitor has its ESR, and each node its trace resistance from `parasitics.json`. R_path_sw is 89.7 mΩ, an upper bound because the In3 pour is in parallel; its inductance is 20 nH (assumed).
  - Each part starts drawing at its start voltage:
    - SGP41: 105 µA from 1.7 V.
    - SHT4x: 50 µA from 1.08 V.
    - S12: 20 mA from 2.5 V. 20 mA is its peak (p3); the start voltage is assumed.
    - TAU1113: 21 mA from 2.0 V.
    - SPL07: 1 mA from 1.5 V (assumed; no datasheet).
    - GNSS internal capacitance: 2.2 µF (assumed).
  - Cannot tell: capacitors are at nominal values with no DC-bias loss, so the inrush is an upper bound.
- **Switch-off** (`lsw_off_a.cir`, `lsw_off_idle.cir`).
  - `lsw_off_a.cir` runs with the SHT4x heater at 100 mA.
  - `lsw_off_idle.cir` holds all lines low; U25's leakage is a resistance from VIN and the unpowered parts are R_leak_sw.
  - Cannot tell: the fall is set by leakages no datasheet gives; they are swept in `bf_sweep.txt`.
- **Board power-up** (`lsw_powerup.cir`).
  - +3.3V ramps in 0.5 ms (assumed) while U17 is still in its power-on reset.
- **Rail off, back-feed** (`lsw_bf_a_*.cir`, `lsw_bf_b_*.cir`, `lsw_bf_a.inc`, `lsw_bf_b_extra.inc`, `bf_sweep.py`). U25 is off. The sources are every net `backfeed_nets.py` found:
  - SDA (R26) and SCL (R30) into the ESD diodes of U10, U12, U13 and U16; in case b also U14 on both lines and U17 SDA.
  - U0TXD high through R74 into U18 RXD1 while awake; released in deep sleep (assumed).
  - The U0RXD weak pull-up (45 kΩ, module Table 6-3; on from reset, chip v1.5 Table 2-1) through R75.
  - Case b only: IO27 through R60 straight into VDD_EXP.
  - ESD diodes are assumed (IS 1e-14, RS 10 Ω).
  - Below their start voltage the unpowered parts are R_leak_sw = 1 MΩ (assumed). Above it: SGP41 34 µA from 1.7 V, SHT4x 1 µA, S12 34 µA from 2.4 V (assumed), and TAU1113 21 mA from 2.0 V, stopping below 1.7 V (assumed).
  - Cannot tell: how unpowered ICs behave below their operating voltage. The values are swept one at a time in `bf_sweep.txt`. The conclusions hold across the sweep; the exact numbers do not.

Each assumed value is named in `load-switch.json`, with its origin under `sources`.

## 2. Results

`assert_check.py`: 22 PASS, 16 FAIL, 5 GAP, 0 PENDING (42 assertions plus the check that the values match the drawn block).

**Terms in this file**
- Result = simulated or calculated, not measured on a board.
- **Rail off:** U25 switched off, EN_SW low (U17 P6 driving it low). "Awake": the ESP32 running; "deep sleep": the ESP32 in deep sleep.
- **Case a / case b:** case a is the board as built (JP1–JP6 on VDD_SW, JP7 and JP8 on +3.3V); case b is all eight jumpers on VDD_SW, a jumper setup that is not built.
- **Back-feed:** current that reaches an unpowered part through its signal pins (I2C, UART) and the ESD diodes inside it, from pin to supply; it lifts the switched-off rail.
- **Corner:** every tolerance pushed the bad way at the same time. "Low static corner": +3.3V at its lowest steady value, 3.207 V.
- **SDV:** the S12's supply-drop voltage: its supply must fall below 0.2 V (for 10 ms, PSINT) for its power-on reset (POR) to run.
- **tRISE:** VDD_SW's rise time from 10 % to 90 %. **Inrush:** the current that charges the rail's capacitors at switch-on.
- **VIH:** the lowest voltage an input reads as high.
- **Hot start:** a GNSS fix that reuses the time and orbit data the backup supply keeps alive.
- **HP core / LP core:** the ESP32's main core, and its low-power core, which runs while the main core is in deep sleep.
- Values in [ ] are the lowest to highest over the tolerance corners.

**Parts in this file**
- U25 (TPS27081ADDCR): load switch from +3.3V to VDD_SW. Inside it, the datasheet's Q1 is the PFET pass switch and Q2 the NMOS that drives Q1's gate; they are not the board's Q1 (SIA445EDJ) and Q2 (ZVN4106F).
- R76 (100K), R77 (10K), C89 (0.1 µF): U25's slew network, which the datasheet calls R1, R2 and C1.
- C90 (0.1 µF): bypass capacitor at U25's output.
- R33 (1M): pull-up that holds EN_SW high, rail on, unless U17 P6 drives it low.
- U17 (TCA6408ARGT): I2C GPIO expander; P6 drives EN_SW; P0 and P7 are unconnected.
- U4 (ESP32-C5-MINI-1): the main module; U0TXD, U0RXD, IO9 and IO27 (EXP_RST, U17's reset line) are its pins.
- U8 (TPS63802DLAR): buck-boost converter that makes +3.3V.
- On VDD_SW in case a: U10 (SGP41-D-R4, VOC and NOx gas sensor), U12 (SHT4x, temperature and humidity), U13 (SPL07-003, pressure), U16 (Senseair S12, CO2), U18 (TAU1113, GNSS receiver, its VCC), CN3 pin 5.
- U14 (LIS2DH12TR): accelerometer, on +3.3V through JP8.
- U9 (TPS7A0228DQNR): 2.8 V LDO for the GNSS backup supply, VDD_BAK.
- R26, R30 (4.7K): I2C pull-ups on +3.3V.
- R74, R75 (499R): series resistors on the UART between U4 and U18.
- R44 (100K): ties the S12's EN pin to its own supply.
- R60 (100K): pull-up from EXP_RST (IO27) to VDD_EXP, U17's supply.
- JP1–JP8: three-pad solder jumpers that choose each part's rail.

| ID | Check | Result (sim/calc) | Limit | Source | Status |
|---|---|---|---|---|---|
| LSW-01 | U25 model against the held-out Table 2 entry (3.3 V) | 1.694 ms | 1.512 … 2.268 ms | SLVSBE9E Table 2, Eq. 3 note p11 | PASS |
| LSW-02 | Does VDD_SW rise as slowly as R-V3-39 intends (the switched rail through U25, slew set by R76, R77, C89), 10–90 %, with EN_SW at 3.31 V, case a? | 1.133 ms | 1.44 … 2.16 ms (1.8 ms ± 20 %); faster only means more inrush, here 81 mA | R-V3-39; TPS27081A (SLVSBE9E) Eq. 3 p11 | FAIL — now GAP until measured (review R-09): the U25 model is outside its fit; measure the VDD_SW rise on the first board |
| LSW-03 | Rise with EN_SW at its lowest high level (P6 leakage 1 µA) | 1.716 ms | 1.44 … 2.16 ms | R-V3-39; TCA6408A p7 | PASS |
| LSW-04 | Slew at switch-on | 2.38 V/ms | ≤ 20 V/ms | SHT4x v7.3 Table 4 p9 | PASS |
| LSW-05 | S12 supply, 0.2 → 3.05 V at switch-on | 1.221 ms | 1 µs … 10 ms | S12 PSP15871 p5 | PASS |
| LSW-06 | Peak U25 current, case a | 81.4 mA | ≤ 3 A | SLVSBE9E p3 | PASS |
| LSW-07 | Peak U25 current, case b | 105.7 mA | ≤ 3 A | SLVSBE9E p3 | PASS |
| LSW-08 | +3.3V at U4 from the low static corner, case a | 3.205 V | ≥ 3.0 V | module v1.4 Table 6-2 p32 | PASS |
| LSW-09 | Same, case b | 3.205 V | ≥ 3.0 V | same | PASS |
| LSW-10 | S12 supply rise at board power-up | 0.374 ms | 1 µs … 10 ms | S12 p5 | PASS |
| LSW-11 | Is U25's pass switch (the datasheet's Q1) driven hard enough at the lowest +3.3V: its gate voltage VGS? | 2.995 V [2.91 … 3.08] | ≥ 3.0 V, the VGS of the on-resistance row R-V3-39 quotes (44 mΩ typ, 77 mΩ max) | TPS27081A (SLVSBE9E) p5, Eq. 1; TPS63802 (SLVSEU9D) p6, p7 | FAIL — withdrawn by the review (R-08): TPS27081A p5 gives RQ1(on) 85 mΩ max at VGS −2.5 V, which covers 2.91 V; REV-02 passes |
| LSW-12 | U25 junction temperature at the summed peak load, case a | 60.2 °C | ≤ 105 °C | SLVSBE9E p4 | PASS |
| LSW-13 | Same, case b | 60.2 °C | ≤ 105 °C | same | PASS |
| LSW-14 | S12 supply at the lowest +3.3V, every switched load at peak | 3.261 V [3.174 … 3.351] | ≥ 3.05 V | S12 p3, p5 | PASS |
| LSW-15 | Negative spike at turn-off | none (VOUT stays at +0.95 V) | ≥ −0.1 V | SLVSBE9E p3 | PASS |
| LSW-16 | EN_SW high while P6 is an input (margin over VIH(on)) | 0.895 V [0.80 … 0.99] | ≥ 0 | Eq. 5 p12; TCA6408A p7 | PASS |
| LSW-17 | EN_SW low when P6 drives low | 83 µV | ≤ 0.2 V | Eq. 6 p12 | PASS |
| LSW-18 | Rail state at power-up, in reset, before GO firmware runs, in sleep | looked at and signed | — | TCA6408A p1, p21; chip v1.5 Table 2-1 | PASS |
| LSW-19 | Case b only: can U17 hold the rail off when U17 itself sits on VDD_SW? | EN_SW 2.29 V | ≤ 0.2 V, U25's off level; above it U25 stays on | TPS27081A Eq. 6 p12; TCA6408A Fig 8-2; R-V3-52 (EN_SW moved to U17 P6) | FAIL — jumper setup not built (case b): JP7 and JP8 are bridged 1-2 (+3.3V) on the board |
| LSW-20 | Case a, awake: does VDD_SW fall below 0.2 V when switched off, so that the S12 resets? | 1.705 V | ≤ 0.2 V (S12 SDV); above it the S12 may skip its power-on reset | S12 (PSP15871) p5 SDV | FAIL, stands (review R-01) |
| LSW-21 | Case a, awake: does VDD_SW fall below 0.3 V, the GNSS power-off level? | 1.705 V | ≤ 0.3 V; above it the GNSS is not truly off | TAU1113 (Tuya) p23 | FAIL, stands (review R-01) |
| LSW-22 | Case a, rail off: how far above its own supply do the SHT4x I2C pins sit? | 0.581 V above its VDD | ≤ VDD + 0.3 V (absolute maximum) | SHT4x v7.3 Table 6 p10 | FAIL, stands (review R-01) |
| LSW-23 | Case a, rail off: how far above its own supply do the S12 I2C pins sit? | 0.581 V above its VBB | ≤ VBB + 0.3 V | S12 (PSP15871) p5 | FAIL — withdrawn by the review (R-08): "VBB + 0.3 V" is a recommended condition; the absolute limit is ±15 mA input current, met at about 50 µA; the functional problem stays under R-01 |
| LSW-24 | Case a, rail off: is the current into the SGP41 I2C pins within its rating? | 55 µA a pin | unknown: the SGP41 gives no pin rating (only 100 mA latch-up) | SGP41 Table 5 | GAP |
| LSW-25 | Case a, rail off: is the current into the SPL07 I2C pins within its rating? | 56 µA a pin | unknown: no SPL07 datasheet on file | — | GAP |
| LSW-26 | GNSS RXD1/TXD1 pin voltage | 2.67 V | ≤ 3.6 V | Tuya p16 | PASS |
| LSW-27 | Case a, rail off: is the current from U0TXD through R74 into the GNSS RXD1 pin within its rating? | 1.45 mA avg, 1.72 mA peak | unknown: the TAU1113 gives no input current rating with VDD off | TAU1113 (Tuya) p16–18 | GAP |
| LSW-28 | EEPA to IO9 | looked at and signed | — | chip v1.5 Table 2-1 | PASS |
| LSW-29 | Case a, awake: does switching off save current? Extra +3.3V current with the rail off, against the idle current it saves | 1.84 mA extra | ≤ 68 µA saved (SGP41 34 + SHT4x 0.08 + S12 34 µA); above it switching off costs more than it saves | SGP41 p5; SHT4x p9; S12 (PSP15871) p3 | FAIL, stands (review R-01) |
| LSW-30 | Same, deep sleep | 391 µA extra | ≤ 68 µA saved | same | FAIL, stands (review R-01) |
| LSW-31 | Case a, deep sleep: does VDD_SW fall below 0.2 V when switched off? | 1.702 V | ≤ 0.2 V (S12 SDV); above it the S12 may skip its power-on reset | S12 (PSP15871) p5 | FAIL, stands (review R-01) |
| LSW-32 | Case a, awake, rail off: is the I2C high level still above what U4 reads as high? | SDA 2.29 V: −0.196 V against U4's VIH | ≥ U4's VIH (0.75 × VDD = 2.48 V); below it I2C to every part on the bus is unreliable | ESP32-C5-MINI-1 v1.4 Table 6-3 | FAIL, stands (review R-01) |
| LSW-33 | Same, deep sleep | −0.198 V against U4's VIH | ≥ U4's VIH (2.48 V) | same | FAIL, stands (review R-01) |
| LSW-34 | Case b only: how far above its Vdd_IO do the LIS2DH12 pins sit? | 0.575 V above Vdd_IO | ≤ Vdd_IO + 0.3 V | LIS2DH12 Table 9 | FAIL — jumper setup not built (case b): JP7 and JP8 are bridged 1-2 (+3.3V) on the board |
| LSW-35 | Case b: current into U17's SDA clamp | 37 µA | ≤ 20 mA | TCA6408A p5 | PASS |
| LSW-36 | Case b only: extra current awake with the rail off | 1.86 mA extra | ≤ 71 µA saved (as LSW-29, plus U17 and U14) | as LSW-29; TCA6408A p7; LIS2DH12 Table 12 | FAIL — jumper setup not built (case b) |
| LSW-37 | Case b only: does VDD_SW fall below 0.2 V when switched off? | 1.702 V | ≤ 0.2 V (S12 SDV) | S12 (PSP15871) p5 | FAIL — jumper setup not built (case b) |
| LSW-38 | How much does U25 leak when off, with the datasheet's R1 (R76) at 100k? | — (a parameter, not simulated) | unknown: the datasheet gives leakage only with R1 = 10k | TPS27081A (SLVSBE9E) p5 note 1 | GAP |
| LSW-39 | Is the GNSS backup supply (VDD_BAK, from U9) at or above its main supply (VDD_GPS) while the rail is on? | −0.51 V [−0.64 … −0.38]: VDD_BAK below VDD_GPS | ≥ 0 V (backup ≥ main); below it hot starts may fail | TAU1113 (Tuya) p22 | FAIL, stands (review R-02) |
| LSW-40 | Is the GNSS reset (PRRSTX) held 10 ms after both supplies come up at first power-on? | — (PRRSTX, U18 pin 9, not connected) | held > 10 ms; unresolved | TAU1113 (Tuya) p22 5.2.1 | GAP |
| LSW-41 | PFET dissipation during the switch-on ramp, case b | 194 mW | ≤ 857 mW | SLVSBE9E p3, p4 | PASS |
| LSW-42 | PFET dissipation at switch-off with the heater on | 211 mW (4.5 mJ) | ≤ 857 mW | p3, p4, p12 | PASS |

**Inrush by node** at 2.38 V/ms:

| Node and capacitors | From the capacitors | Added by the part itself |
|---|---|---|
| C90 | 0.24 mA | — |
| VDD_SGP (C46, C44) | 4.8 mA | — |
| VDD_SHT (C39) | 0.24 mA | — |
| VDD_SPL (C52, C57) | 0.48 mA | — |
| VDD_S12 (C50) | 2.4 mA | S12 up to 20 mA |
| VDD_GPS (C65) | 23.8 mA | 5.2 mA into the assumed internal 2.2 µF; 21 mA once the receiver runs |
| VDD_CN3 (C40) | 2.4 mA | — |
| Case b only: VDD_EXP (C63, C70) | 0.48 mA | — |
| Case b only: VDD_ACC (C56, C60, C74) | 24.3 mA | — |

Totals: case a has 14.4 µF and peaks at 81.4 mA; case b has 24.8 µF and peaks at 105.7 mA. The dip at U4 is 0.49 mV in case a and 0.59 mV in case b.

**Sweep of the assumed values, case a** (`bf_sweep.txt`):
- VDD_SW floats at 1.45–2.72 V awake and 1.45–2.62 V asleep.
- Extra current is 73 µA to 2.7 mA awake and 73–571 µA asleep.
- The SDA idle level is 2.03–3.23 V, and the SHT4x pins sit 0.46–0.64 V above its VDD.
- The ends at 73 µA, 2.7 V and 3.2 V are the case where the GNSS receiver never starts.
- With every line held low (no back-feed), the rail takes 8–10 s to reach 1 V and settles at 0.04–1.66 V (0.36 V with the nominal guesses).

## 3. Findings

| ID | Assertion | Evidence | What it does to the board | Severity (after the review) | Fix |
|---|---|---|---|---|---|
| F1 | LSW-20, 21, 31 (LSW-37: case b, not built) | Simulated: with the rail off and I2C idle, VDD_SW floats at 1.70–2.00 V (1.45–2.72 V across the sweep). Limits: the S12 resets only below 0.2 V (SDV, p5), the GNSS is off only below 0.3 V (Tuya p23). The rail is fed by R26/R30 through the ESD diodes and by U0TXD through R74 (1.45 mA while awake). With every line held low it still settles at 0.04–1.66 V: there is no discharge path and U25's leakage is unknown. Review R-01 confirmed it; the buses-levels bench agrees within 30 mV (§4b). | Switching the rail off does not switch the parts off; they sit half powered. The S12 may skip its power-on reset (p5 note 3). Its EN pin is tied to its own supply through R44, so it has no other reset; the datasheet prefers the PDN pin to the POR (p5 note 1). What a user would see: an S12 that has hung or started wrongly stays that way, so the CO2 reading stops or freezes, and switching the rail off and on does not bring it back; only removing all power does (ship mode, or the cell out). In the model the GNSS starts and stops about 330 times a second awake and 70 asleep (stop voltage assumed), so it cannot be truly power-cycled either. | **stop** (review R-01; the area said fix): decide before fab. It stops the switch-off feature of R-V3-39 and R-V3-52, not the board: the board works if GO firmware never switches VDD_SW off. | Choose one. **(a) Make "off" really off:** isolate the I2C bus from the switched parts with a second TMUX121 with EN on EN_SW (CHANGES-v3 §6); add a discharge resistor on VDD_SW, sized once U25's leakage is measured; GO firmware (ESP32) drives U0TXD low or makes it an input before switching off. **(b) Never switch it off:** GO firmware never drives EN_SW low. Cost: the 68 µA sleep saving (about 0.6 Ah a year of the 2600 mAh cell), and GO firmware can no longer power-cycle the switched sensors to recover one; the LP-core reason for R-V3-52 lapses. Findings F2–F4 go away with either. With either option, S12 EN on a free U17 pin (P0 or P7) gives GO firmware a reset for the S12 that does not need its power removed. |
| F2 | LSW-29, 30 (LSW-36: case b, not built) | Simulated extra +3.3V current with the rail off: 1.84 mA awake (R74 1.45 mA, R26 and R30 0.19 mA each, R75 20 µA) and 0.39 mA asleep, against the 68 µA switching off is meant to save. The sweep gives 73 µA to 2.7 mA. | Switching off costs battery instead of saving it. In deep sleep the rail-off state draws about 0.39 mA, about 9.4 mAh a day, where leaving the rail on draws 68 µA, about 1.6 mAh a day: about 7.7 mAh a day more, 2.8 Ah a year, more than the whole 2600 mAh cell. Assumptions: the rail stays off through all of deep sleep, the nominal sweep point, U8's conversion loss ignored; across the sweep (73–571 µA asleep) it is 1.8–13.7 mAh a day. GO firmware cannot remove the pull-ups' share. | under review R-01 (stop; the area said fix) | Goes away with either option of finding F1. Until then GO firmware drives U0TXD low or makes it an input before switching off, which removes R74's 1.45 mA while awake. |
| F3 | LSW-22 (LSW-23 withdrawn by the review; LSW-34: case b, not built; GAP 24, 25, 27) | SHT4x pins 0.58 V above its VDD against its VDD + 0.3 V absolute maximum. S12 pins 0.58 V above VBB: review R-08 withdrew that row, because "VBB + 0.3 V" is a recommended condition and the S12's absolute limit, ±15 mA input current, is met at about 50 µA. LIS2DH12 likewise in case b. About 40–60 µA flows into each pin. | The SHT4x sits outside its absolute maximum and is powered through its pins. Its 100 mA latch-up rating suggests no immediate damage, but nothing guarantees it. The S12's functional problem stays under finding F1. | under review R-01 (stop; the area said fix) | As finding F1. |
| F4 | LSW-32, 33 | Simulated: SDA and SCL idle at 2.28 V (2.03–2.53 V) against U4's VIH of 2.48 V, and also under U17's 2.32 V. The bus is not held low; it sits 0.58 V above the floating rail. | While the rail is off, I2C to the charger, the gauge, the expander, the LED driver and the touch pad is unreliable: reads can fail or come back wrong. The LP core may not reach U17 to switch the rail back on, which was the reason for R-V3-52; only the HP core can recover, through EXP_RST on IO27. LP-core offline mode (R-LP-01: the LP core reads the sensors over I2C on IO2/IO3 while the main core sleeps) and "rail off" cannot coexist. | under review R-01 (stop; the area said fix) | As finding F1. |
| F5 | LSW-39 (GAP LSW-40) | VDD_BAK (2.8 V ±1.5 %) sits 0.38–0.64 V below VDD_GPS whenever the rail is on. Tuya p22: a separately supplied backup must be at or above the main voltage. R-V3-49 (one always-on 2.8 V LDO, U9, for the GNSS backup) checked only the 1.8–3.63 V range. PRRSTX (U18 pin 9) is not connected, though p22 asks for it to be held more than 10 ms after both supplies come up (LSW-40). | Hot starts may fail: the receiver may lose its backup data and need a full search for a fix after each switch-on. GO firmware has no way to reset the receiver: PRRSTX is open and the rail cannot truly switch off. The datasheet does not say what breaks; current from VCC into V_BCKP and into U9's output is also possible. | fix (review R-02 agrees; new, not in the requirements) | Ask Allystar what the rule protects. If it binds: tie AVDD_BAK to the GNSS main supply, as the datasheet note allows (the backup is then lost while the rail is off), or feed it from an always-on source that stays at or above the main supply at every corner, up to 3.46 V. A 3.3 V part in U9's place, as first proposed, falls short at the high corner, and moving JP5 to +3.3V alone does not meet the rule: VDD_BAK stays at 2.8 V, below +3.3V. Route PRRSTX to a free U17 pin (P0 or P7). |
| N1 | LSW-02, 03 | tRISE is 1.13 ms at EN_SW 3.31 V and 1.72 ms at 2.2 V (simulated); the model spread is 1.10–1.37 ms. Table 2 is characterized at the datasheet's R2 = 1k; at R2 = 10k (R77), U25's Q2 runs at a tenth of the current. Review R-09: the Q2 fit gives about 255 Ω at VGS 3 V against RQ2(on) 2.3 Ω typ, 6.2 Ω max, so neither 1.10 ms nor 1.37 ms is supported. | Inrush is 81 mA, not the 24 mA part.md estimates. Harmless either way: 2.4 V/ms against the SHT4x's 20 V/ms. | note; LSW-02 now GAP until measured (review R-09) | Measure tRISE on the first board, then update R-V3-39. |
| N2 | LSW-11 | VGS falls to 2.91 V at the low corner. | On-resistance can reach 85 mΩ (the −2.5 V row). The S12 still gets 3.17 V. | note; LSW-11 withdrawn by the review (R-08): the −2.5 V row covers 2.91 V, REV-02 passes | Quote 85 mΩ in R-V3-39. |
| N3 | LSW-19 | In case b, U17 cannot hold the rail off, and R60 feeds VDD_EXP from IO27 (14 µA). | None as built: JP7 and JP8 are bridged 1-2 to +3.3V on the board (review R-11). Already known from R-V3-52. | note; jumper setup not built (case b) | Keep JP7 on 1-2. |
| N4 | LSW-18 | U4 resets, the watchdog included, do not reset U17. | A rail switched off stays off until GO firmware acts: after a crash and restart, the switched sensors stay unpowered until GO firmware turns them on. A pull-down on IO27 in sleep would put EXP_RST at 1.02 V, at U17's VIL. | note | GO firmware writes P6 or pulses EXP_RST at boot. No pull-down on IO27 in sleep. |
| N5 | LSW-28 | IO9 has no pull after reset. | With IO9's pull-up on, about 20 µA flows into S12 pin 6 while the rail is off. | note | GO firmware: no pull on IO9 while the rail is off. |
| N6 | LSW-10 | At board power-up, C89 holds the gate at VOUT, so the slew control does nothing. | VDD_SW follows +3.3V (0.37 ms); the bank charges inside U8's soft start. | note | None. |
| N7 | LSW-15, 42 | At turn-off the rail holds for 19.7 ms, then U25's Q1 stays linear for about 35 ms at up to 0.21 W. No negative excursion. | C90 plays no part at turn-off. | note | None. |
| N8 | LSW-08, 09 | The dip is under 1 mV in the model; scaling Figure 10-21 gives at most about 13 mV. | U4 stays above 3.19 V. | note | None. |

**Cross-check with the kicad-happy runs:**
- It reads R76 and C89 as a 16 Hz RC filter. That is the gate network; what it sets is the turn-off delay (2 × R1 × C1 in the datasheet's names, R76 and C89 = 20 ms; simulated 19.7 ms).
- Its VDD_SW decoupling row sees C90 alone, because the jumpers split the nets. The bank behind the jumpers is 14.4 µF in case a and 24.8 µF in case b.
- The routed parasitics move nothing here: 0.12 Ω from U25 to the S12 is about 20 mV at 164 mA, already in LSW-14.

## 4. Against earlier results

There was no earlier simulation; `load-switch-2026-11-26/` holds placement pictures only. Against the hand figures in R-V3-39, R-V3-52, part.md and CHANGES §6:
- **tRISE:** 1.8 ms becomes 1.13 ms (1.10–1.72 ms across the model spread and the EN_SW level).
- **Inrush:** 24 mA becomes 81 mA. The slew is 2.38 V/ms instead of 1.47, the drawn capacitance is 14.4 µF, and the S12 and GNSS start currents count.
- **VGS:** 3.0 V becomes 2.91–3.08 V over the corners.
- **EN_SW high:** at least 2.31 V becomes at least 2.1 V, still above the 1.3 V it needs.
- **I2C with the rail off:** "held low, 0.70 mA a line" becomes an idle level of 2.0–2.5 V at 0.19 mA a line.
- **Current into the GNSS through R74:** unresolved before; now 1.45 mA.

### 4b. Cross-check with buses-levels (`i2c_vddsw_off.cir`, `vddsw_off_sweep.txt`)

My bench `lsw_bf_a_sleep.cir` was re-run at the buses-levels agent's loads:

| Their load | Their rail / SDA | This bench rail / SDA |
|---|---|---|
| 20.6 kΩ | 2.485 / 3.031 V | 2.493 / 3.039 V |
| 4.2 kΩ | 1.757 / 2.336 V | 1.785 / 2.363 V |
| 125 Ω (GNSS running) | 0.137 / 0.741 V | 0.143 / 0.749 V |

The two models agree within 30 mV. Both find SDA ≈ the off rail + 0.58 V, with about 50 µA into each part's pin. They differ in the off rail's load:
- buses-levels uses a fixed resistance, giving 2.49 V with no part started and 0.14 V with the GNSS running. Here each part starts at its own voltage and the GNSS has hysteresis.
- With the GNSS fitted, neither static state can last: the module starts above 2.0 V and cannot run at 0.14 V. The rail cycles in the module's start/stop band, so the bus sits at 2.0–2.6 V. 0.74 V is the floor only if the module keeps drawing current below its operating range.
- Both models fail the bus high level, and both say the LP core cannot count on reaching U17.
- BUS-20's "11×" takes VDD_SHT = 0 V, which the rail never reaches after turn-off. On the board the SHT4x pins sit 0.46–0.64 V above VDD against a 0.3 V limit. It fails in both models.
- The deep-sleep cost with the rail off rises to about 0.53 mA once buses-levels finding F3 is added (LIS2DH12 SA0 against its internal pull-up, 143 µA).

Command (from the `load-switch` folder): `python3 -c "import bf_sweep as b; print(b.run('lsw_bf_a_sleep.cir', {'I_gnss':1e-9,'I_sgp_bf':1e-12,'I_s12_bf':1e-12,'R_leak_sw':20.6e3,'I_u25_off':2e-6}))"`. Use `R_leak_sw` 4217 and 125 for the other two rows.

## 5. Not settled, and what would settle it

- **Unpowered-part behavior** decides where the rail floats. On the first 3.1 board with the rail off, measure VDD_SW, the +3.3V current awake and asleep, and SDA/SCL on a scope. Check whether the S12 answers after an off-on cycle of 1 s and of 30 s.
- **U25 leakage at the datasheet's R1 = 100k (R76):** measure the current into VIN with ON/OFF low and 1 MΩ on VDD_SW, at room temperature and warm.
- **Injection ratings of the SGP41, SPL07 and TAU1113:** ask the makers. There is no SPL07 datasheet in `documents/`.
- **TAU1113 backup supply and PRRSTX:** ask Allystar.
- **tRISE:** measure it on the board.
- No independent reviewer subagent was dispatched for this area. The cross-area reviewer later checked this area: see [`../review/summary.md`](../review/summary.md).

## 6. How to re-run

`S` is the ee-review skill's scripts folder. From the repository root:

```bash
kicad-cli sch export netlist --format kicadsexpr -o /tmp/sch.net PCB/airgradient-go-main/airgradient-go-main.kicad_sch
python3 design/airgradient-go-main/simulation/load-switch/backfeed_nets.py /tmp/sch.net --out design/airgradient-go-main/simulation/load-switch/backfeed_nets.txt
python3 design/airgradient-go-main/simulation/load-switch/make_json.py
python3 $S/assert_check.py design/airgradient-go-main/simulation/load-switch/load-switch.json --blocks design/airgradient-go-main/blocks
python3 design/airgradient-go-main/simulation/load-switch/cal_fit.py > design/airgradient-go-main/simulation/load-switch/cal_fit.txt
python3 design/airgradient-go-main/simulation/load-switch/fit_u8.py > design/airgradient-go-main/simulation/load-switch/fit_u8.txt
python3 design/airgradient-go-main/simulation/load-switch/bf_sweep.py > design/airgradient-go-main/simulation/load-switch/bf_sweep.txt
python3 design/airgradient-go-main/simulation/load-switch/plot_waves.py
```

The trace resistances in `make_json.py` and the `.inc` files come from `parasitics.json`, made by kicad-happy `analyze_pcb.py --full` followed by `extract_parasitics.py` on a copy of the project. The jumpers were read from the board's footprints, as described at the top.

*Written by the `load-switch` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![U25 switch-on and switch-off with the sensors on VDD_SW (case a), and the rail while off.](lsw_waves.png)

*U25 switch-on and switch-off with the sensors on VDD_SW (case a), and the rail while off.*

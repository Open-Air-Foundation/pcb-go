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


## Decisions of 2026-12-01 built (board 25e1d57f)

The user decided R-14 (option b: V_BCKP from +3.3V, U9 out), R-15 (R80 10K) and R-17 (R33 to GND). R33 went in as 100K, not 1M: REV-41/42. Rows added to `review.json`, output in [`assert_check_2026-12-01b.txt`](assert_check_2026-12-01b.txt) (42 rows: 24 PASS, 6 FAIL, 1 WARN, 11 GAP; the six FAILs are first-run or 842d8600 rows, labelled so):

| Row | What | Result |
|---|---|---|
| REV-38 | V_BCKP − VDD_GPS, GNSS 21 mA, every +3.3V load at peak, U25 typical (DC solver on 25e1d57f: plane at U18 1.51 mV below U25's input) | +1.70 mV, PASS (≥ 0) |
| REV-39 | The same with the GNSS below 9.9 mA | down to −1.51 mV; open for acceptance |
| REV-40 | VDD_GPS off level, R80 10K, U25 20 µA max | 0.20 V, PASS (≤ 0.3 V) |
| REV-41 | EN_SW low, R33 100K, U17 P-port 1 µA max | 0.10 V, PASS (≤ 0.2 V at 85 °C) |
| REV-42 | The same with the old 1M | 1.0 V, WARN (why 100K) |
| REV-43 | Power-up order: V_BCKP is +3.3V, VDD_GPS waits for firmware | PASS (REV-25's −0.40 ms does not arise) |

REV-28 and REV-35 are closed by the decision (no U9). REV-23, REV-24 and REV-26 keep their 842d8600 results and say so in their claims.

## Re-run review 2026-12-01 (board 842d8600)

Design: working tree of `v3-fixed-parts`, board sha1 `842d8600`, root schematic `abdac7e8`. Change: only the GNSS behind U25 (JP1–JP4 and JP6 turned to +3.3V), U9 TPS7A0233P (3.3 V), D9 and R79 on the TX line, U27 on the RX line, R80 51K discharge, U17 P7 drives S12_EN. Reviewer: an agent that did none of the re-run. All results are simulated or calculated, not measured. New rows REV-23 to REV-37 in `review.json` (added by `rev_rerun1201_rows.py`), bench `rev_gnss_order.cir`, checker output `assert_check_2026-12-01.txt`. The orchestrator re-opened the three datasheet lines behind the main corrections (TPS63802 IFB 5 nA typ, 100 nA max, SLVSEU9D; TPS7A02 tSTR 1200 µs typ, 1600 µs max for 3.0 V < VOUT ≤ 5.0 V, SBVS277C p7; TPS27081A VIN-pin leakage 20 µA max at 85 °C, SLVSBE9E p5) and they read as stated.

**Reproduced.** assert_check on copies of the areas gives the printed totals exactly: load-switch 65 rows (57 PASS, 2 FAIL, 6 GAP; the 65th is the checker's own value comparison), buses-levels 100 (77 PASS, 6 FAIL, 2 WARN, 15 GAP), pdn-3v3 33 (28/3/2), battery 45 (35/9/1), boot-clocks 46 (38 PASS, 2 FAIL, 1 WARN, 5 GAP), si-fast 57 (47/10/0). auto-sweep: 50 subcircuits, 47 pass, 2 warn, 1 skip. review.json now has 36 rows: 18 PASS, 6 FAIL, 12 GAP.

**What stands.**
- R-01 is closed. No I2C part is on VDD_SW (only JP5 pad 1 is). D9 blocks U0TXD's high level and U27 isolates the RX line. With the GNSS off, the LP core still reaches U17.
- The cited pages say what the areas say: TAU1113 §5.1, §5.2.1, §5.2.2, Fig. 4, Tables 7, 8, 10, §8.3; TPS7A02 accuracy, dropout, §7.3.2, Table 9-1; TPS27081A RQ1 and ILOAD rows; PSP15871 EN levels and timing; TCA6408A defaults; ESP32-C5 Table 2-1 p20 and Table 7-1 p90 (U0TXD is high after reset in both).
- LSW-11's new limit, the RQ1 row at VGS −2.5 V, is right.

**What changes.**
- Backup at or above main (R-02, now R-14). The typical unit is 6 mV below, not 28 or 31 mV: the TPS63802 IFB is 5 nA typical. With a full cell the range is −216 to +157 mV. At the gauge's 2.80 V UV cut it is −0.40 to −0.66 V; LSW-62's −0.89 V is at the 2.438 V UVP, which the default data flash never reaches. Tuya's own minimal design (PDF p27, Fig. 8) feeds AVDD_BAK from VDD through a diode, and the module has no diode between AVDD_BAK and VDD. No current flows back into U9; the open question is functional only. Rated decide, not fix.
- R80 51K reaches 0.3 V only on typical leakage. U25's only maximum, 20 µA (SLVSBE9E p5), gives 1.02 V with 51K and 0.20 V with 10K. Fix: R80 to 10K (R-15).
- GNSS off time: at least 4 s with 51K (load-switch's sweep contains boot-clocks' corner), not 2.5 s; at least 1 s with 10K (R-16).
- BOOT-33's slow corner used the tSTR row of the 1.5–3.0 V output. With the 3.3 V row (1600 µs max) it is −0.40 ms, not −0.26 ms. Same firmware fix (R-17).
- U0TXD while the GNSS is off: input with pull-down (Tuya PDF p25), or output low; not plain high-Z; held through sleep (R-18).
- SIF-57's 0.5 mm via rule comes from a blog marked low confidence and should not FAIL (R-19).

**Decide.**
1. Accept the backup gap on Tuya p27 and Fig. 8 and ask Allystar, or feed AVDD_BAK from +3.3V ahead of U25 with U9 out (a 0R from VDD_BAK to +3.3V beside U9 would keep both options).
2. R80 to 10K.
3. R33 to GND (GNSS off until firmware enables it), or a firmware GNSS power cycle after every power-on reset.

| ID | Row / area | Evidence (source page) | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| R-14 | LSW-61/62, PDN-28, BAT-81, BOOT-31; REV-23, 24, 28 | Typical −6 mV (SLVSEU9D IFB 5 nA typ); full cell −216…+157 mV; at the 2.80 V UV cut −0.40…−0.66 V (SLUUAX0C T5-3 p60). Tuya p22 §5.1 asks ≥ 0; p27 §8.1 "no diode between AVDD_BAK and VDD inside the module… can be powered by VDD through an external diode"; Fig. 8 draws a diode from VDD plus a cell through 1K | Nothing flows back into U9. What is left is an undocumented functional effect (backup data, hot start); at full cell the gap is inside a diode drop, at the UV cut about one silicon diode drop | note (decide) | Accept on p27/Fig. 8 and ask Allystar; or AVDD_BAK on +3.3V ahead of U25 with U9 DNP |
| R-15 | R80; LSW-38/43–46/64, BOOT-36/38; REV-26, 27 | U25 ILOAD max 20 µA (VIN 8 V, 85 °C, RR1 10 kΩ; SLVSBE9E p5): 1.02 V with 51K, 0.20 V with 10K, vs ≤ 0.3 V (Tuya p23 §5.2.2). BOOT-36 passes only on 2 µA typical at 5 V. R76 is 100 kΩ, outside the 10 kΩ test condition | A warm unit may never get below 0.3 V while off; the power cycle is the GNSS's only reset (PRRSTX not connected), so it can restart from residual voltage | fix | R80 → 10K 1 % 0402, same land: 0.3 V in about 0.4 s, 0.33 mA while the rail is on (2 % of 16 mA); firmware switches U25 off rather than leaving the GNSS in standby |
| R-16 | BOOT-38 vs LSW-43/44/64 | boot-clocks 2.13 s at its slow corner (module ≤ 2.2 µF, no D9/U27 leakage); load-switch sweep up to 4.7 µF with leakage, worst 3.71 s | With 2.5 s off, a slow unit re-powers above 0.3 V | note (firmware) | ≥ 4 s with 51K, ≥ 1 s with 10K; the EXP_RST rule in BOOT-43 uses the same figure |
| R-17 | BOOT-33; REV-25 | tSTR for 3.0–5.0 V is 1600 µs max (SBVS277C 6.6 p7), not 1200 µs; with 1.98 V/ms the bench gives −398 µs. BOOT-32's nominal 4.3 V/ms is right (Fig. 6-50/6-54 p16) | At some cell insertions the main supply comes up first and no reset follows | note (firmware) | GNSS power cycle after every power-on reset, or R33 to GND (TPS27081A p3 itself suggests a pull-down on ON/OFF when the driver is high-Z) |
| R-18 | U0TXD with the GNSS off; BUS-80/F5 vs LSW F6; REV-29 | Tuya PDF p25: "input mode or high impedance state with a pull-down resistor" | Plain high-Z leaves MCU_TX floating; output high leaks through D9 (IR not on file) | fix (firmware) | Input with pull-down, or output low, whenever EN_SW is low; hold it through light and deep sleep |
| R-19 | SIF-57; REV-33 | GEN-02's source is a JLCPCB blog marked low confidence | None at 115200 baud | note | Severity warn, or a review row |
| R-20 | Tallies, all areas | Superseded rows are handled three different ways; PDN-07 and BUS-73/74 are still FAIL although the first review withdrew them | The printed TOTAL lines overstate PASS and FAIL; only load-switch and buses-levels give counts of rows in force | note (process) | Move superseded rows into the dated copies; set withdrawn rows to severity warn |
| R-21 | analog-discretes not re-run; ANA-CO-01/04/08/10; REV-30, 31 | Values still say VDD_BAK 2.8 V; REV-30: 3.25–3.35 V is inside 2.7–3.6 V (PASS) | None on 3.1 (the CO read-out is not fitted). If fitted: U9 in dropout below a ~3.3 V cell, so Pack+ dips reach the CO reference (about 1.5 ppm peak, 0.01 ppm averaged); ANA-CO-10 0.34 → 0.40 ppm at 1 GΩ | note | Re-run the CO rows when the block is fitted (auto-sweep triage line corrected) |
| R-22 | S12_EN; REV-32 | PSP15871 p3 says only "Low = Shutdown mode"; TDE15933 says nothing about EN; neither gives SDA/SCL in shutdown | If the S12 loads the bus while EN is low, U17 (which holds P7) cannot be reached; recovery only by EXP_RST through R44 | note (bench) | At bring-up: drive P7 low, then read U17 and one other part |
| R-23 | EEPA; REV-37 | PCN16844 gives no polarity or timing | boot-clocks' "check that EEPA is low" may be inverted | note (firmware) | "No write in progress, polarity to confirm with Senseair"; nRDY as fallback (PSP15871 p5, p7) |
| R-24 | PDN-31; REV-35 | 64 mA [43–96] vs 10 mA (SBVS277C §7.3.2 p19); also breaks VOUT ≤ VIN + 0.3 V (6.1 p4) for about 50 µs. Pre-existing with TPS7A0228 | About 11 µJ per cell pull (or protector cut) under load; TI: "can cause damage" | note (measure) | Scope Pack+ and VDD_BAK during a cell pull at bring-up; C64 DNP halves the charge |
| R-25 | TAU1113 §8.3; REV-34 | Pin 8 fed by 2.08 mm of 0.3 mm and 1.05 mm of 0.25 mm track vs > 0.5 mm (PDF p28); same copper on 8c3e6696 | 0.1 mV DC at 21 mA; a little more supply inductance | note | Accept, or widen at the next layout touch |
| R-26 | requirements (buses-levels N15) | No R-V3 row for D9/R79/R80/U27/C91, U9 at 3.3 V, or P7 → S12_EN; R-V3-54 still says P7 is unused | The change is not finished by CLAUDE.md rule 2 | note (process) | Add the rows |
| R-27 | USB only, no cell; REV-36 | Not computed by any area | VDD_BAK follows the charger's BAT pin; behaviour unknown | note | Decide whether GO must run with no cell; if yes, scope it |

**Verdicts on the contradictions.**

| Topic | Numbers seen | Use | Why |
|---|---|---|---|
| Gap, nominal | boot −8, pdn −28 (−4.8 at typ IFB), lsw −31 mV | −6 mV (REV-23) | IFB is 5 nA typ; pdn and lsw carried 50 nA as nominal |
| Gap, full-cell range | boot −157…+141, pdn −216…+157, lsw −210…+146 mV | pdn, −216…+157 mV | boot uses R-V3-13's 3.21–3.41 V, narrower than PDN-01's 3.207–3.463 V |
| Gap, low cell | lsw −0.89 V at 2.438 V; pdn −0.30…−0.56 V at 2.9 V | −0.40…−0.66 V at the 2.80 V UV cut (REV-24); ship mode as pdn | 2.438 V cannot be reached on the default data flash |
| Cell where the gap turns negative | boot 3.31 V, pdn 3.20 V, BAT-81 3.337 [3.198…3.476] V | BAT-81 | Uses the gauge reading and the drops |
| GNSS off time | boot ≥ 2.5 s, lsw ≥ 4 s | ≥ 4 s (51K) / ≥ 1 s (10K) | load-switch's sweep contains boot-clocks' corner |
| VDD_GPS off level | BOOT-36 0.10 V, LSW-45 0.19 V, LSW-38 GAP | GAP with 51K; PASS on the datasheet max only with 10K | Both 0.10 and 0.19 V rest on typical or assumed leakage |
| U0TXD while off | lsw input + pull-down; bus low or high-Z | Input with pull-down, or output low; held in sleep | Tuya PDF p25 |
| R80 | 51K as built, 10K offered | 10K | REV-26/27 |
| U9 slow start | 2.45 V/ms | 1.98 V/ms | The 3.0–5.0 V tSTR row |
| ESP32 U0TXD after reset | Table 2-1 p20 "IE, OE"; Table 7-1 p90 "WPU" | High either way | No board effect |

**Not covered by any area:** S12 SDA/SCL while EN is low; EEPA polarity; a USB-only start with no cell; the CO read-out rows (not fitted) still at 2.8 V. Could not check (no datasheet on file): RB751V40 IR against temperature, Vf, Cj; SN74AUP1G34 Ioff, VIH/VIL and power-up behaviour; TPS27081A leakage at R1 = 100 kΩ, 3.3 V, 60 °C; the TAU1113's internal capacitance and its current after the power-down command (both decide the off time).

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

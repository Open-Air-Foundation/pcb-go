# Slow buses and logic levels, GO main 3.1 (`buses-levels`)

Design: branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic `1039b1a5` (snapshot of 2026-11-30).


## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

**Status:** the I²C bus no longer suffers when VDD_SW is off (F2 closed). The new UART and S12_EN rows all pass, but several rest on assumed D9 and U27 figures. **Corrected by the review:** while the GNSS is off, U0TXD must be an input with pull-down or an output low, never plain high-Z (R-18); counted the first review's way, 4 FAIL rows stand (BUS-05/06/09/10), not 6.

Board sha1 `842d8600`, root schematic `abdac7e8` (working tree of `v3-fixed-parts`).
- **The change:** JP1–JP4, JP6 turned (the sensors and CN3 now run from +3.3V); D9 and R79 sit in the TX line, U27 and C91 in the RX line; R80 discharges VDD_SW; U17 P7 drives S12_EN; U9 is now the 3.3 V TPS7A0233P.
- **Count:** rows 74 → 100. As printed by assert_check.py: 77 PASS, 6 FAIL, 2 WARN, 15 GAP. Rows in force (superseded rows left out): 66 PASS, 6 FAIL, 13 GAP. The 6 FAILs are the same rows as before: BUS-05/06/09/10 (F1) and BUS-73/74 (F4, GAP by the review's decision).
- **New files:** bench `uart_gnss_d9_u27.cir`; coupling solve `xtalk_fd.py` → `xtalk_fd.txt`; neighbour list `nbr.py` → `nbr.txt`. The first run's outputs are kept as `assert_check_2026-11-30.txt` and `bus_calc_2026-11-30.txt`.

- **Decide:** nothing new here. The jumper turn settles review R-01 for the bus: no I2C part is on VDD_SW any more. **F2 is closed** (BUS-17 and BUS-20 superseded, BUS-98 PASS).
- **GO firmware:**
  - With the GNSS off, make U0TXD an input with pull-down or an output low (F5, BUS-80; review R-18: not plain high-Z).
  - With the GNSS on, U0TXD idles high, also in sleep (N11).
  - S12 reset through P7: wait until EEPA/nRDY show no EEPROM write in progress, hold EN low for at least 10 ms (assumed), then wait 30 ms before talking to the S12. Keep bit 7 of U17's Output Port at 1 whenever other U17 pins are written (F6, BUS-93/94).
  - Discard GNSS UART bytes after each GNSS power-on (N13).
  - Keep the GNSS UART at 230400 baud or below (N10).
- **Measure on the first boards:** RXD1 low level on a cold board with the GNSS on (BUS-75); U0RXD at GNSS power-on (BUS-87); RXD1 and VDD_GPS with the GNSS off and U0TXD high, on a warm board (BUS-80).
- **Add to `documents/`:** the RB751V40 and SN74AUP1G34 datasheets. The new UART rows rest on assumed figures for both parts (BUS-81/82).
- **Fine:**
  - I2C: copper, pins, Cb, rise times and levels are identical to the first run (the SDA/SCL ladders came out byte for byte the same). F1 and F4 stand as written.
  - UART levels: RXD1 high is 3.14 V against a VIH of 2.17 V; U0RXD high is 3.14 V against 2.53 V. U27 settles old note N1.
  - Edges: TX rising edge 0.84 µs against a 2.17 µs limit; RX 14 ns.
  - S12_EN: levels pass and the S12 is on by default.
  - Coupling stays at 3 % or less of the margin on the high-impedance nodes.

| ID | Claim | Result vs limit (source) | Status |
|---|---|---|---|
| BUS-16/17/18/20/21/22 | I2C with VDD_SW off; switched parts unpowered | No I2C part is on VDD_SW any more (BUS-98) | superseded (17, 20 now WARN; 22 closed) |
| BUS-29–32, 34–36 | Direct UART path | Replaced by BUS-75 to 87 | superseded |
| BUS-69/70 | Sleep sums | Replaced by BUS-99/100 | superseded |
| BUS-75 | RXD1 low through D9, GNSS on | 0.68 V nominal, 0.82 V worst vs VIL 0.27 VDD = 0.88 V (TAU1113 Table 7 printed p16), with the full ESP32 VOL of 0.1 VDD and an assumed D9 Vf of 0.20–0.45 V. Bench: 0.33 V typical, 0.48 V cold | PASS (thin, N9) |
| BUS-76 | RXD1 high through R79 | ≥ 3.14 V vs VIH 2.17 V (same table) | PASS |
| BUS-77/78/79 | TX edge at RXD1: R79 51K into 1.3 pF copper + 10 pF pin + 6 pF Cj | Rise 0.84 µs (0.48 µs typical) vs 2.17 µs = 1/4 bit at 115200, and vs 26 µs at 9600 (the TAU1113 starts at 9600, Table 10 printed p23). Fall 33 ns | PASS |
| BUS-80 | GNSS off: RXD1 and VDD_GPS stay under 0.3 V (TAU1113 §5.2.2 printed p21) | Needs D9 IR ≤ 2.7 µA (RXD1) and ≤ 5.4 µA (VDD_GPS) with U0TXD high; IR not on file. 0 µA from D9 if U0TXD is low or high-Z | GAP |
| BUS-81/82 | RB751V40 and SN74AUP1G34 figures | No datasheet on file. U18 TXD1 2.64 V / 0.4 V vs an assumed AUP VIH 2.0 V / VIL 0.9 V; a UART tool on U0RXD would drive 6.6 mA into U27 | GAP |
| BUS-83/84 | U27 drives U0RXD | High ≥ 3.14 V vs VIH 2.53 V; low ≤ 64 mV against the 45 kΩ pull-up vs VIL 0.83 V (ESP32-C5-MINI-1 v1.4 Table 6-3 p32) | PASS |
| BUS-85 | RX delay through U27 and R75 | 14 ns rise, 15 ns fall vs 2.17 µs (0.16 % of a bit) | PASS |
| BUS-86 | GNSS off: U0RXD idles high against U27 Ioff | ≥ 3.21 V vs VIH 2.43 V: no false start bit | PASS |
| BUS-87 | U27 while VDD_GPS ramps; GNSS_TXD has no pull | Not settled without the datasheet | GAP |
| BUS-88/89/90/91 | S12_EN levels | Through R44 ≥ 3.04 V vs VIH 2.27 V; P7 low 1 mV vs VIL 0.97 V; P7 high 3.24 V vs 2.36 V; peak ≤ 0.95 × (VBB + 0.3 V) (PSP15871 Rev 4 §4.3 p6, §4.1 p5) | PASS |
| BUS-92 | S12 runs at power-up and after EXP_RST | U17 ports are inputs after reset (SCPS192E Table 8-8 p26), so R44 holds EN high; Output Port default is 1 | PASS |
| BUS-93 | Minimum EN low pulse for a reset | Not in PSP15871. Nearest figures: PSINT 10 ms (p5); 30 ms after EN goes high (p7) | GAP |
| BUS-94 | EN low only when no EEPROM write is running | GO firmware rule (PSP15871 p5 note 5, p7; PCN16844) | GAP |
| BUS-95 | S12_EN held only by R44: coupled spike | 13 mV vs 0.77 V margin above VIH. Aggressors: U0TXD (8.4 mm at 0.46 mm), ePaper MOSI (9.9 mm), EXP_INT. The In3 part is shielded | PASS |
| BUS-96 | RXD1 node vs the ePaper boost switch node Net-(Q5-D), 22 V, 0.55 mm away | 31 mV vs 0.97 V (envelope case) | PASS |
| BUS-97 | MCU_RX edges → MCU_TX → through D9's Cj → RXD1 | 96 mV vs 0.97 V (Cm 0.56 pF over 41 mm) | PASS |
| BUS-98 | VDD_SW off as built | No I2C pin on VDD_SW; the bus idles at 2.91 V or more (BUS-15) | PASS |
| BUS-99/100 | Sleep current, GNSS on / off | 238 µA (143 µA SA0 + 30 µA R76/R77 + 65 µA R80) / 147 µA; no budget to judge against | GAP |

| ID | Row | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F2 | BUS-17/20 → BUS-98 | The jumper turn: every I2C part is on +3.3V | The bus works with the GNSS off; no sensor is fed through its pins | closed | — |
| F5 | BUS-80/81 | With U0TXD high and the GNSS off, D9 leakage reaches RXD1/VDD_GPS; keeping them under 0.3 V needs IR ≤ 2.7 µA; small Schottky diodes leak µA when hot (assumed) | On a warm board the GNSS may not reset cleanly at re-power. PRRSTX is not connected, so the power cycle is its only reset | fix (GO firmware) | U0TXD low or high-Z while the GNSS is off. No hardware change |
| F6 | BUS-93/94 | No EN low time is given; EEPROM writes take up to 180 ms and are not protected against power loss (PSP15871 p5, p7) | A reset pulse that is too short does nothing; one that lands during a write can corrupt the S12's EEPROM settings | fix (GO firmware) | Check EEPA/nRDY, hold EN low ≥ 10 ms (assumed), wait 30 ms, keep Output Port bit 7 = 1. Ask Senseair for the real figure |
| N9 | BUS-75 | 0.82 V vs 0.88 V (7 % margin) at the cold Vf corner | None expected; the margin rests on D9's assumed cold Vf | note | Confirm Vf (BUS-81); scope RXD1 cold |
| N10 | BUS-77 | Rise 0.84 µs = 39 % of a bit at 460800 baud | Misread bits if the GNSS UART is run faster | note | Stay at 230400 baud or below |
| N11 | D9, R79 | U0TXD low with the GNSS on draws 59 µA; a 45 kΩ pull-down on it draws 31 µA | Higher standby current; RXD1 held in a break | note | U0TXD idle high, also in sleep |
| N12 | R44 | 33 µA flows while EN is held low; the S12 averages 34 µA (PSP15871 p3) | Holding EN low saves no power | note | Use EN for resets only |
| N13 | BUS-87 | U27's output is undefined while VDD_GPS ramps | A garbage byte or framing error at each GNSS power-on | note | Firmware discards the bytes |
| N14 | BUS-99 | R80 draws 65 µA whenever VDD_SW is on | Standby sum 238 µA instead of 173 µA if the GNSS stays on in sleep | note | GNSS off in sleep, or accept |
| N15 | requirements | No R-V3 row yet for D9/R79/R80/U27/C91, P7 → S12_EN or U9 3.3 V; R-V3-54 still says P7 is unused | The change is not finished by CLAUDE.md rule 2 | note | Add the rows |

Old notes: N1 is settled by U27; N4 now concerns U27 (BUS-82); N8 is moot (the S12 is on +3.3V). Assumed figures: D9 Vf 0.29 V typical, 0.45 V cold at 50 µA (calc range 0.20–0.45 V), Cj 2–6 pF, leakage 1 µA at ≤ 0.13 V reverse, IR against temperature unknown; U27 VOH ≥ VCC − 0.1 V, output resistance 100 Ω, Ioff 0.5 µA, tpd 5 ns, VIH 2.0 V / VIL 0.9 V; ESP32 pull-up 45 kΩ ±30 % (U0RXD weak pull-up and U0TXD high-Z at reset: chip datasheet v1.5 Table 2-1 p20, chip only); TAU1113 pin capacitance 5–10 pF; S12 EN leakage 1 µA, 5 pF; ePaper boost node 22 V (SSD1680 VGH ≤ 20.5 V p41); the 1/4-bit criterion (a 16× receiver samples at 7/16 of a bit, about 2 % left for clock error over 9.5 bits). Rails that are one physical rail are taken at independent ±2 % corners (conservative). Not run: `vddsw_off_sweep.py` (its rows are superseded).

Re-run, after the existing `dump.py` step: `python3 bus_geom.py BOARD.json xsec.json; python3 bus_calc.py > bus_calc.txt; python3 xtalk_fd.py > xtalk_fd.txt; python3 nbr.py BOARD.json /S12_EN 'Net-(D9-A)' /GNSS/GNSS_TXD /MCU_TX /MCU_RX > nbr.txt; python3 $S/assert_check.py buses-levels.json --blocks ../../blocks > assert_check.txt`.

## Bottom line (after the review)

- **Decide:** whether VDD_SW is ever switched off. With it off, the I2C bus sits below the level the parts read as high, and the switched sensors run on current fed through their pins. Before fab: isolate the switched parts from the bus (a second TMUX121), or GO firmware never switches VDD_SW off. This is the review's one "stop" on the board (finding F2; BUS-17, BUS-20; review R-01).
- **Set in GO firmware or gauge data flash:** GO firmware (ESP32) writes 0x90 to the accelerometer's CTRL_REG0 at start-up, or standby current is 143 µA higher (finding F3, BUS-68); no pull on IO9 while VDD_SW is off (N8); U0TXD low before VDD_SW is switched off (finding F2).
- **Measure on the first boards:** the I2C rise time at U3 and CN2, with gauge and touch reads through a cold soak (finding F1; BUS-05/06/09/10; review R-13: the 300 ns limit is valid, test it on the bench); the SCL high time at 100 kHz (finding F4, BUS-73/74); SDA, SCL and VDD_SW with the rail off (finding F2); a 256 µs charger pulse as a deep-sleep wake (BUS-43); the standby current (BUS-69/70).
- **Changed by the review:** BUS-73/74: now GAP until measured — the master timing was assumed; v3.0 bench shows the clock is synchronised (review R-09, finding F4).
- **Fine:** bus capacitance and Standard-mode rise time, the pull-up limits, the logic levels between every pair of ICs with the rail on, the UART0 edges, the interrupt lines and the address map (the PASS rows, BUS-01 to BUS-66).
- **Count after the review:** 6 FAIL rows stand (= 2 problems: the rise time against 300 ns, 4 rows, finding F1; VDD_SW off, 2 rows, finding F2), 10 GAP. The tally line below is from before the review.

Jumpers as on the board: JP1 to JP8 are all `SolderJumper-3_P0.9mm_Bridged12` (pads 1-2 joined), so JP1 to JP6 put the SGP41,
SHT4x, SPL07, S12, GNSS VCC and CN3 on `VDD_SW`, and JP7, JP8 keep the TCA6408A and the LIS2DH12 on `+3.3V`. Not fitted and
counted only as their pads' copper: U22, U23 (and the rest of the CO block). CN3 carries no device in the product (SPEC-SHEET.md
section 10). Tally: **74 assertions, 8 FAIL, 8 GAP, 0 PENDING, 58 PASS** (`assert_check.txt`).

## 1. What was simulated, on which model, and what each model cannot tell

| Question | Model | Basis | Cannot tell |
|---|---|---|---|
| Copper capacitance of every routed piece (`xsec_fd.py`) | 2-D finite-difference Laplace solve of each cross-section, energy method, 5 um grid | stack-up JLC06081H-2116 (R-V3-41, the six-layer 0.8 mm stack-up); er 4.16 (low) to 4.6 (high); mask 15 um er 3.8 (assumed); In2/In3 pieces with their pour 0.25 mm away (high) or without (low); F/B have no general pour (board.json) | 3-D fields at pads and vias; coupling to the neighbouring line, taken as +10 % at the high end (assumed) |
| Bus capacitance and rise time (`bus_geom.py`, `bus_calc.py`, calc rows) | copper + vias (1.41 er T D1/(D2 - D1), x1 to x2) + pad metal (0.05-0.15 pF) + each fitted pin + touch pad board (its own routed copper, `touch_geom.py`) + cables + SPS30 behind U15 | datasheet pin figures where given (ESP32 2 pF, TCA6408A 6-8 pF, TMUX121 1.7 pF, CAP1203 5 pF); UM10204 Table 9's 10 pF for the 8 parts that give none | real pin capacitance of those 8 parts; cable capacitance (assumed 30-80 pF/m) |
| Rise time on the routed tree (`i2c_scl_ladder.cir`, `i2c_sda_ladder.cir`) | every track piece of /SDA and /SCL as R (copper 1.72e-8 ohm m) with its C, vias, pads, pins at their pads (`ladder_*_hi.inc`); release from 0 V | board.json geometry, high corner | driver slew, clock stretching, transmission-line effects (the trace R is under 1 ohm: the tree behaves as one node, as the sim shows) |
| I2C with `VDD_SW` off (`i2c_vddsw_off.cir`, `vddsw_off_sweep.py`) | pull-ups, one ESD diode per switched part and line into the off rail (generic Si, 0.6 V at 100 uA, assumed), U0TXD through R74 into the GNSS RXD clamp, U25 leakage 2 uA, the rail as C plus a load resistance | load from datasheet standby figures (160 uA, 20.6 kOhm) or the GNSS module running (16 mA at 2.0 V, 125 ohm): both assumed | whether the rail settles or cycles as parts start and brown out; whether the GNSS RXD really has a diode to VDD (its document is silent) |
| Charger pulse through the expander (`int_chg_pulse.cir`) | BQ25628 INT as a 60 ohm switch for 256 us; TCA6408A as a threshold at 0.5 VCCP, a 4 us delay (tiv) and a 133 ohm open drain that follows the input | SLUSEG4C p15, p31; SCPS192E p7, p9, p20 | the ESP32's EXT1 deep-sleep wake on a 256 us low (no figure in the module datasheet) |
| UART0 edges (`uart_rc.cir`) | lumped RC: driver resistance, routed copper + pin, 499R, routed copper + pin | ESP32 35 ohm (assumed default drive), TAU1113 125 ohm from VOH at 5.3 mA | line reflections (0.5 ns lines, irrelevant at UART rates) |
| Levels between ICs (calc rows) | driver VOH/VOL against receiver VIH/VIL and ratings, at +-2 % rail corners, 1 % resistors, datasheet leakages | the datasheets in `documents/` | values the documents do not give (listed in 5) |

The kicad-happy routed sweep (`sim-routed.json`) holds one subcircuit near this area, R31/C33 on EN: that RC is the reset
delay and belongs to agent `boot-clocks`. Its schematic analysis flags nine nets as needing a level shifter (EXP_RST, EN_PM1,
CHG_INT, ACC_INT, EN_SW, EXP_INT, SCL, SDA, EEPA) from their rail names alone; with the jumpers as built, BUS-24 to BUS-63
settle every one of them, except the `VDD_SW`-off case (finding F2) and EEPA (GAP, BUS-65). It estimates the bus at 65 pF; the routed
figure is 100-181 pF.

## 2. Results

**Terms in this file**
- **Result:** simulated or calculated, not measured on a board.
- **Corner:** every tolerance pushed the bad way at once. Low corner: 100 pF bus, SPS30 switched out. High corner: 181 pF, SPS30 switched in, pull-ups +1 %.
- **Cb:** the total capacitance on one I2C line: copper, vias, pads, every pin, the cables.
- **Rise time (t_r):** how long a line takes to go from 30 % to 70 % of the rail after it is released; 0.8473·Rp·Cb (UM10204, the NXP I2C specification).
- **Ladder:** the routed track cut into pieces, each one an R and a C, simulated in ngspice.
- **tHIGH:** how long SCL stays above the receiver's threshold in each clock period.
- **Standard-mode (Sm):** I2C at up to 100 kHz, the bus speed R-V3-51 (I2C pull-ups 4.7K, Standard-mode bus) sets.
- **VIH / VIL:** the lowest voltage a receiver reads as high, the highest it reads as low. **VOH / VOL:** what a driver puts out high and low.
- **Abs max:** absolute maximum rating; past it the part may be damaged.
- **Back-feed:** a powered line feeding an unpowered part's rail through that part's pin (its ESD diode).
- **LP core / HP core:** the ESP32-C5's low-power core (runs in deep sleep, reaches only LP GPIO 0-6 and the I2C on IO2/IO3) and its main core.
- **EXT1:** the ESP32's wake from deep sleep on a GPIO level.
- **Bare number against "≥ 1" or "≤ 1" (PASS rows only):** one side of the check divided by the other. Example: BUS-11's 4.845 means R26 is 4.8 times the smallest allowed pull-up.
- **[ ]:** lowest to highest over all tolerances.

**Parts in this file**
- U4 ESP32-C5-MINI-1: the module; I2C master on IO2/IO3, UART0 to the GNSS.
- U3 BQ27742-G1 (BQ27742YZFR-G1): battery fuel gauge and protector.
- U5 BQ25628 (BQ25628RYKR): battery charger; its INT and QON pins.
- U7 TPL5010 (TPL5010DDCR): watchdog timer (DONE in, RSTn out to EN).
- U9 TPS7A0228 (TPS7A0228DQNR): 2.8 V LDO that makes VDD_BAK.
- U10 SGP41: VOC/NOx gas sensor, on VDD_SW.
- U12 SHT4x (SHT40-AD1B): temperature and humidity sensor, on VDD_SW.
- U13 SPL07-003: pressure sensor, on VDD_SW.
- U14 LIS2DH12 (LIS2DH12TR): accelerometer, on +3.3V.
- U15 TMUX121 (TMUX121NKGR): switch that connects the SPS30 particle sensor (CN1) to the bus.
- U16 S12 (Senseair): CO2 sensor, on VDD_SW.
- U17 TCA6408A (TCA6408ARGT): I2C I/O expander; collects the interrupts, drives EN_SW and the ePaper RES.
- U18 TAU1113: GNSS receiver; VCC on VDD_SW, backup supply on VDD_BAK.
- U20 LP5036: LED driver.
- U25 TPS27081A (TPS27081ADDCR): load switch that makes VDD_SW from +3.3V; EN_SW turns it on and off.
- Q7 SI1308EDL: small N-MOSFET that passes IO5 to the charger's QON pin.
- CAP1203: touch IC on the touch pad board, through CN2. SPS30: particle sensor on CN1, behind U15. SSD1680: ePaper controller on the display, through FPC1.
- R26 / R30 4.7K: SDA / SCL pull-ups to +3.3V. R74 / R75 499R: UART0 series resistors. R33 1M: EN_SW pull-up. R60 100K: EXP_RST pull-up. R31 100K: EN pull-up.
- U22 LMP91002, U23 ADS1115: CO read-out, not fitted.

| ID | Check | Result (sim/calc) | Limit | Source | Status |
|---|---|---|---|---|---|
| BUS-01 | SCL bus capacitance, worst case, SPS30 switched in | 180.8 pF | ≤ 400 pF | NXP UM10204 rev 6 Table 10 (Cb <= 400 pF); BQ25628 SLUSEG4C p15 CBUS 400 pF; CAP1203 p8 CLOAD 400 pF | PASS |
| BUS-02 | SDA bus capacitance, worst case, SPS30 switched in | 180.7 pF | ≤ 400 pF | NXP UM10204 rev 6 Table 10 (Cb <= 400 pF); BQ25628 SLUSEG4C p15 CBUS 400 pF; CAP1203 p8 CLOAD 400 pF | PASS |
| BUS-03 | SCL rise time against Standard-mode: 0.8473 × pull-up R30 × bus capacitance Cb, the 30-70 % rise of an RC | 720.2 ns [713 ns … 727.4 ns] | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode, the bus speed R-V3-51 sets) | PASS |
| BUS-04 | SDA rise time against Standard-mode: 0.8473 × pull-up R26 × bus capacitance Cb | 719.6 ns [712.4 ns … 726.8 ns] | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode, the bus speed R-V3-51 sets) | PASS |
| BUS-05 | Does SCL rise fast enough for the fuel gauge (U3) and the touch IC (CAP1203)? Calculated, worst-case bus | 720.2 ns [713 ns … 727.4 ns], 30-70 % of the rail | ≤ 300 ns, the only rise-time figure either part gives; past it, reads may fail now and then (NACK, wrong byte) | BQ27742-G1 gauge (SLUSBV9D) 6.21 p11 (tR <= 300 ns, its only timing table); CAP1203 touch IC (DS00001572B) Table 2-2 p8 (tRISE <= 300 ns, 10-400 kHz) | FAIL — kept by the review as a bench gate (review R-13); one problem with BUS-06/09/10 (finding F1) |
| BUS-06 | Same as BUS-05 for SDA | 719.6 ns [712.4 ns … 726.8 ns] | ≤ 300 ns, as BUS-05 | BQ27742-G1 gauge (SLUSBV9D) 6.21 p11; CAP1203 touch IC (DS00001572B) Table 2-2 p8 | FAIL — kept by the review as a bench gate (review R-13); finding F1 |
| BUS-07 | SCL rise on the routed RC ladder, worst receiver, Sm limit | 720.2 ns | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode, the bus speed R-V3-51 sets) | PASS |
| BUS-08 | SDA rise on the routed RC ladder, worst receiver, Sm limit | 719.7 ns | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode, the bus speed R-V3-51 sets) | PASS |
| BUS-09 | Same as BUS-05, simulated on the routed SCL track (ladder), slowest receiver | 720.2 ns | ≤ 300 ns, as BUS-05 | BQ27742-G1 gauge (SLUSBV9D) 6.21 p11; CAP1203 touch IC (DS00001572B) Table 2-2 p8 | FAIL — kept by the review as a bench gate (review R-13); finding F1 |
| BUS-10 | Same as BUS-09 for SDA | 719.7 ns | ≤ 300 ns, as BUS-05 | BQ27742-G1 gauge (SLUSBV9D) 6.21 p11; CAP1203 touch IC (DS00001572B) Table 2-2 p8 | FAIL — kept by the review as a bench gate (review R-13); finding F1 |
| BUS-11 | R26 at or above Rp(min) = (VDD - 0.4 V) / 3 mA | 4.845 [4.69 … 5.008] | ≥ 1 | NXP UM10204 rev 6 7.1 (VOL 0.4 V at IOL 3 mA) | PASS |
| BUS-12 | R30 at or above Rp(min) = (VDD - 0.4 V) / 3 mA | 4.845 [4.69 … 5.008] | ≥ 1 | NXP UM10204 rev 6 7.1 (VOL 0.4 V at IOL 3 mA) | PASS |
| BUS-13 | R26 keeps the gauge's sink inside its spec point (1 mA) | 1.615 [1.563 … 1.669] | ≥ 1 | BQ27742-G1 SLUSBV9D 6.3 p7 (VOL 0.4 V at IOL 1 mA, the only point given) | PASS |
| BUS-14 | SDA low from the weakest sink under the lowest VIL | 259.6 mV [252.1 mV … 267.3 mV] | ≤ 400 mV | LP5036 SLVSEH1B 7.5 p8 (VIL 0.4 V, the lowest on the bus; BQ25628 p15 0.42 V next); BQ27742 p7 (0.4 V at 1 mA) | PASS |
| BUS-15 | Idle high with all datasheet leakage over the top VIH | 1.127 [1.123 … 1.13] | ≥ 1 | LIS2DH12 DocID025056 Rev 6 Table 6 p12 (VIH 0.8 Vdd_IO, the highest on the bus); leakages: see value_sources | PASS |
| BUS-16 | VDD_SW off: bus idle high, unpowered parts not started | 3.031 V | ≥ 2.64 V | LIS2DH12 Rev 6 Table 6 p12 (VIH 0.8 Vdd_IO = 2.65 V at 3.31 V); TCA6408A p5 0.7 VCCI | PASS |
| BUS-17 | With VDD_SW off, once the GNSS receiver (U18) starts on the back-fed rail, does the bus still idle high enough to read as high? | 740.6 mV (simulated, GNSS drawing 16 mA). The load-switch model gives 2.28 V [2.03 … 2.53 V], also under U4's VIH of 2.48 V | ≥ 2.64 V (the accelerometer's VIH, the highest on the bus); below it I2C stops for every part | LIS2DH12 accelerometer Rev 6 Table 6 p12 (VIH 0.8 Vdd_IO); TAU1113 GNSS (Tuya printed p6: operates from 2.0 V, 16 mA) | FAIL — stands: review R-01, the board's one "stop", decide before fab (finding F2) |
| BUS-18 | VDD_SW off: SDA rise to 0.7 VDD, parts not started | 732.9 ns | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode, the bus speed R-V3-51 sets) | PASS |
| BUS-19 | SHT4x pin under VDD + 0.3 V with VDD_SW on | 0.9169 [0.8824 … 0.9527] | ≤ 1 | SHT4x datasheet v7.3 Table 6 p10 (any pin VSS - 0.3 ... VDD + 0.3 V) | PASS |
| BUS-20 | With VDD_SW off, do the pins of the humidity sensor (U12, SHT4x) stay within its VDD + 0.3 V? | Calculated with the rail at 0 V: pins at 3.31 V against 0.3 V allowed (11.03 [10.81 … 11.25] times). The rail never gets to 0 V (review C-05): at 1.70-2.00 V, with the bus at about 2.28 V, the pins sit 0.46-0.64 V over VDD (load-switch LSW-22) | ≤ VDD + 0.3 V (abs max); past it the sensor is fed through its pins, latch-up risk | SHT4x humidity sensor (datasheet v7.3) Table 6 p10 (any pin VSS - 0.3 ... VDD + 0.3 V); requirements.md Load switch ECO Open 'I2C with VDD_SW off' | FAIL — stands in volts too (review R-01, C-05); part of finding F2 |
| BUS-21 | S12 SDA/SCL injection current with VBB off | 704.3 µA [683.3 µA … 725.6 µA] | ≤ 15 mA | Senseair S12 PSP15871 Rev 4 4.4 p6 (input current +-15 mA); 4.1 p5 lists VBB + 0.3 V as the operating range | PASS |
| BUS-22 | Are the SDA/SCL pins of the gas sensor (U10, SGP41) safe while it is unpowered and the bus is high? | not judged: no pin rating in the datasheet | a pin rating while unpowered (none given) | SGP41 gas sensor (Sensirion datasheet v1.0) Table 5 p7 lists supply ratings only | GAP — ask Sensirion |
| BUS-23 | Pressure sensor (U13, SPL07-003): pin capacitance, levels, ratings, SDO/CSB | not judged: datasheet not on file | the figures of its datasheet | SPL07-003 pressure sensor (Goermicro datasheet v1.0) is not in documents/ (documents/README.md section 3: confidential) | GAP — needs the datasheet |
| BUS-24 | Bus high under BQ27742 SDA/SCL abs max (also in shutdown) | 3.31 V [3.244 V … 3.376 V] | ≤ 5.5 V | BQ27742-G1 SLUSBV9D 6.1 p6 (open-drain IO -0.3 ... 5.5 V, not supply-relative) | PASS |
| BUS-25 | Bus high under BQ25628 SDA/SCL/INT abs max | 3.31 V [3.244 V … 3.376 V] | ≤ 6 V | BQ25628 SLUSEG4C 7.1 p7 (CE, STAT, SCL, SDA, INT, REGN, QON -0.3 ... 6 V) | PASS |
| BUS-26 | Bus high under SPS30 and TMUX121 pin limits (unpowered too) | 3.31 V [3.244 V … 3.376 V] | ≤ 5.5 V | SPS30 v2.0 p3 (I/O -0.3 ... 5.5 V); TMUX121 SCDS381 6.1 p4 (VS, VD -0.5 ... 5.5 V, power-off protected) | PASS |
| BUS-27 | Bus high over BQ27742 VIH(OD) 1.2 V with full leakage | 2.486 [2.428 … 2.544] | ≥ 1 | BQ27742-G1 SLUSBV9D p7 (VIH(OD) 1.2 V) | PASS |
| BUS-28 | ESP32 low on SDA/SCL under the lowest VIL (LP5036) | 343.5 mV [336.5 mV … 350.5 mV] | ≤ 400 mV | ESP32-C5-MINI-1 v1.4 Table 6-3 p32 (VOL 0.1 VDD, 28 mA at 0.495 V); LP5036 SLVSEH1B p8 (VIL 0.4 V) | PASS |
| BUS-29 | UART ESP32 TXD high over TAU1113 VIH | 1.194 [1.147 … 1.243] | ≥ 1 | ESP32-C5-MINI-1 v1.4 Table 6-3 p32 (VOH 0.8 VDD); TAU1113 Table 7 printed p16 (VIH 0.67 VDD) | PASS |
| BUS-30 | UART ESP32 TXD low under TAU1113 VIL | 0.3709 [0.3564 … 0.3861] | ≤ 1 | ESP32 v1.4 p32 (VOL 0.1 VDD); TAU1113 Table 7 printed p16 (VIL 0.27 VDD) | PASS |
| BUS-31 | UART TAU1113 TXD high over ESP32 VIH | 1.063 [1.043 … 1.085] | ≥ 1 | TAU1113 Table 7 printed p17 (VOH 2.64 V at 5.3 mA, VDD 3.3 V); ESP32 v1.4 p32 (VIH 0.75 VDD) | PASS |
| BUS-32 | UART TAU1113 TXD low under ESP32 VIL | 0.4834 [0.4739 … 0.4933] | ≤ 1 | TAU1113 Table 7 printed p17 (VOL 0.4 V at 3.9 mA); ESP32 v1.4 p32 (VIL 0.25 VDD) | PASS |
| BUS-33 | UART TXD high under TAU1113 VImax (VDD on or off) | 0.9194 [0.9011 … 0.9378] | ≤ 1 | TAU1113 Table 5 printed p14 (digital I/O input -0.5 ... 3.6 V, not tied to VDD) | PASS |
| BUS-34 | UART edge at U18 RXD1 through R74, 10-90 % | 24.96 ns | ≤ 543 ns | assumed criterion: one 16x oversampling period at 115200 baud (8.68 us / 16); neither the module nor the TAU1113 document gives an edge limit; TAU1113 default 9600 baud (Tuya printed p23) | PASS |
| BUS-35 | UART edge at U4 RXD0 through R75, 10-90 % | 17.83 ns | ≤ 543 ns | assumed criterion: one 16x oversampling period at 115200 baud; no document gives an edge limit | PASS |
| BUS-36 | R75 contention current and the GNSS output rating | 6.6 mA (3.31 V / 499 Ω) if a UART tool drives U0RXD against the GNSS TXD1: above the 3.9-5.3 mA the TAU1113 is characterised at, but it gives no output rating, so no breach; in normal use both ends are inputs (1 µA) | checked by eye (netlist) | R-V3-25 (499R series resistors on UART0); TAU1113 Table 7 printed p17 (output characterised at 5.3 mA high, 3.9 mA low; no output current rating) | PASS |
| BUS-37 | EXP_INT high at IO6 over ESP32 VIH | 1.291 [1.29 … 1.292] | ≥ 1 | ESP32 v1.4 p32 (VIH 0.75 VDD); TCA6408A p3 (INT open drain, pull-up); R-V3-06 (EXP_INT 100K pull-up, deep-sleep wake source) | PASS |
| BUS-38 | EXP_INT low at IO6 under ESP32 VIL | 0.00532 [0.005267 … 0.005374] | ≤ 1 | TCA6408A p7 (INT IOL 3 mA at 0.4 V); ESP32 v1.4 p32 (VIL 0.25 VDD) | PASS |
| BUS-39 | CHG_INT high at U17 P3 over 0.7 VCCP | 1.342 [1.287 … 1.4] | ≥ 1 | TCA6408A p5 (VIH 0.7 VCCP); BQ25628 p15 (INT leakage 1 uA); R-V3-08 (CHG_INT pull-up R62, pin moved later) | PASS |
| BUS-40 | CHG_INT low at U17 P3 under 0.3 VCCP | 0.3021 [0.2962 … 0.3083] | ≤ 1 | BQ25628 p15 (INT VOL 0.3 V at 5 mA); TCA6408A p5 (VIL 0.3 VCCP) | PASS |
| BUS-41 | CHG_INT rise to 0.7 VCCP short against the 256 us pulse | 0.01515 [0.015 … 0.01531] | ≤ 0.05 | BQ25628 SLUSEG4C 8.3.8.3 p31 (256 us pulse); TCA6408A p5 (VIH 0.7 VCCP: ln(1/0.3) = 1.2 time constants); criterion: within 5 % of the pulse | PASS |
| BUS-42 | EXP_INT low at IO6 for one charger pulse, width | 259.7 µs | ≥ 252 µs | BQ25628 8.3.8.3 p31 (256 us); TCA6408A 6.8 p9 (tiv 4 us) and 8.3.3 p20 (INT follows the port, not latched) | PASS |
| BUS-43 | Does a 256 µs low on IO6 (the charger's interrupt, passed on by the expander U17) wake the ESP32 from deep sleep (EXT1)? | not judged: the module datasheet gives no minimum wake pulse | a minimum EXT1 wake pulse (none given); if 256 µs is too short, a USB plug-in or a charge event is missed while asleep | R-V3-30 (CHG_INT moved to expander P3), open bench check; ESP32-C5-MINI-1 v1.4 gives no minimum EXT1 wake pulse; TCA6408A expander 8.3.3 p20 (INT released when P3 returns) | GAP — bench test |
| BUS-44 | Touch INT high at U17 P4 over 0.7 VCCP | 1.17 [1.116 … 1.225] | ≥ 1 | CAP1203 p8 (leakage +-5 uA); TCA6408A p5, p7; touch pad board R38 100K | PASS |
| BUS-45 | Touch INT low at U17 P4 under 0.3 VCCP | 0.4028 [0.3949 … 0.411] | ≤ 1 | CAP1203 p8 (VOL 0.4 V at 8 mA); TCA6408A p5 (VIL 0.3 VCCP) | PASS |
| BUS-46 | ACC_INT high (LIS2DH12 push-pull) over 0.7 VCCP | 1.286 [1.235 … 1.338] | ≥ 1 | LIS2DH12 Rev 6 Table 6 p12 (VOH 0.9 Vdd_IO); TCA6408A p5 (VIH 0.7 VCCP) | PASS |
| BUS-47 | ACC_INT low under 0.3 VCCP | 0.3333 [0.3203 … 0.3469] | ≤ 1 | LIS2DH12 p12 (VOL 0.1 Vdd_IO); TCA6408A p5 | PASS |
| BUS-48 | WD_RST: ESP32 high over TPL5010 DONE VIH | 1.143 [1.098 … 1.19] | ≥ 1 | ESP32 v1.4 p32 (VOH 0.8 VDD); TPL5010 SNAS651A p6 (VIH 0.7 VDD) | PASS |
| BUS-49 | WD_RST: ESP32 low under TPL5010 DONE VIL | 0.3333 [0.3203 … 0.3469] | ≤ 1 | ESP32 v1.4 p32 (VOL 0.1 VDD); TPL5010 p6 (VIL 0.3 VDD) | PASS |
| BUS-50 | EN: TPL5010 RSTn low under ESP32 VIL_nRST | 0.3625 [0.3554 … 0.3699] | ≤ 1 | TPL5010 p6 (VOLRSTn 0.3 V at 1 mA); ESP32 v1.4 p32-33 (VIL_nRST 0.25 VDD) | PASS |
| BUS-51 | EN high through R31 over ESP32 VIH_nRST | 1.331 [1.331 … 1.331] | ≥ 1 | TPL5010 p6 (IOHRSTn 1 nA); ESP32 v1.4 p32 (VIH_nRST 0.75 VDD) | PASS |
| BUS-52 | EN_SW high (U17 P6 input, R33) over TPS27081A VIH | 2.31 [2.234 … 2.386] | ≥ 1 | TPS27081A SLVSBE9E p5 (VIH 1 V); TCA6408A p7 (P-port IIH 1 uA); R-V3-52 (EN_SW moved to expander, IO27 resets U17) | PASS |
| BUS-53 | EN_SW low (U17 P6 driven) under TPS27081A VIL at 85 C | 5.172e-4 [5.018e-4 … 5.329e-4] | ≤ 1 | TPS27081A p5 (VIL 0.2 V at 85 C); TCA6408A p7 (VOL 0.25 V at 8 mA) | PASS |
| BUS-54 | EN_PM1 high (P1 input or high, R38) over TMUX121 VIH | 2.221 [2.173 … 2.27] | ≥ 1 | TMUX121 SCDS381 p5 (VIH 1.4 V, EN IIH 1 uA); TCA6408A p7 | PASS |
| BUS-55 | EN_PM1 low (P1 driven) under TMUX121 VIL | 0.002586 [0.002509 … 0.002664] | ≤ 1 | TMUX121 p5 (VIL 0.4 V); TCA6408A p7 | PASS |
| BUS-56 | ePaper RES high (U17 P2) over SSD1680 VIH 0.8 VDDIO | 1.25 [1.201 … 1.301] | ≥ 1 | SSD1680 Rev 0.14 Table 11-1 p40 (VIH 0.8 VDDIO; VDDIO = VCI = +3.3V at FPC1 15/16); TCA6408A p7 | PASS |
| BUS-57 | ePaper RES low under SSD1680 VIL 0.2 VDDIO | 0.3776 [0.3702 … 0.3854] | ≤ 1 | SSD1680 p40 (VIL 0.2 VDDIO); TCA6408A p7 (VOL 0.25 V at 8 mA, VCCP 3 V) | PASS |
| BUS-58 | ePaper RES high under SSD1680 VIN max VDDIO + 0.5 V | 0.8688 [0.8369 … 0.9018] | ≤ 1 | SSD1680 Rev 0.14 Table 10-1 p40 (VIN -0.5 ... VDDIO + 0.5 V) | PASS |
| BUS-59 | EXP_RST: ESP32 high over U17 RESET VIH 0.7 VCCI | 1.143 [1.098 … 1.19] | ≥ 1 | ESP32 v1.4 p32 (VOH 0.8 VDD); TCA6408A p5 (RESET VIH 0.7 VCCI); R-V3-52 | PASS |
| BUS-60 | EXP_RST: ESP32 low under U17 RESET VIL 0.3 VCCI | 0.3333 [0.3203 … 0.3469] | ≤ 1 | ESP32 v1.4 p32; TCA6408A p5 | PASS |
| BUS-61 | EXP_RST idle (IO27 input at reset) over VIH via R60 | 1.422 [1.422 … 1.422] | ≥ 1 | TCA6408A p7 (RESET II 0.1 uA), p5 (VIH 0.7 VCCI); ESP32 p32 | PASS |
| BUS-62 | QON low through Q7 under BQ25628 VIL_QON | 331 mV [324.4 mV … 337.6 mV] | ≤ 400 mV | BQ25628 SLUSEG4C p16 (VIL_QON 0.4 V; QON pulled up to 5.0 V via 250 kOhm); ESP32 v1.4 p32 (VOL 0.1 VDD) | PASS |
| BUS-63 | QON high with the charger unpowered (Q7 body diode) | 2.008 [1.957 … 2.059] | ≥ 1 | BQ25628 p15 (VIH_QON 1.3 V) | PASS |
| BUS-64 | Q7 keeps QON's internal 5 V off IO5 | With QON at 5 V and IO5 high, Q7's VGS is 0: Q7 is off and its body diode reverse biased, so IO5 sees at most +3.3V | checked by eye (netlist) | BQ25628 p16 (QON internal pull-up 5.0 V); ESP32 v1.4 p32 (input up to VDD + 0.3 V) | PASS |
| BUS-65 | Does the EEPA output of the CO2 sensor (U16 pin 6) give levels that U4 IO9 can read? | not judged: no level or polarity in Senseair's documents | EEPA's output levels against the ESP32's VIH/VIL (not given) | S12 CO2 sensor: Senseair PCN16844 and PSP15871 Rev 4 give neither level nor polarity for EEPA (documents/README.md; CHANGES-v3.md section 6) | GAP — ask Senseair |
| BUS-66 | No two devices share an address; address pins tied | No clash among fitted parts: 0x18 LIS2DH12, 0x20 TCA6408A, 0x28 CAP1203, 0x33 LP5036 (broadcast 0x1C), 0x44 SHT40-AD1B, 0x55 BQ27742, 0x59 SGP41, 0x68 S12, 0x6A BQ25628, 0x76 or 0x77 SPL07-003 (BUS-67); 0x69 SPS30 behind U15; not fitted: 0x48 LMP91002, 0x49 ADS1115 | checked by eye (netlist and board) | LIS2DH12 p25; TCA6408A p3; CAP1203 p9; LP5036 p21 Table 2; SHT4x p1 (SHT40-AD1B, SPEC-SHEET.md section 2); BQ27742 p22; SGP41 p12; S12 TDE15933 p3; SPS30 p16; BQ25628 p39; R-V3-33 (accelerometer SA0 strapped to ground) | PASS |
| BUS-67 | Which address does the pressure sensor (U13, SPL07-003) answer at, with SDO (U13.5) and CSB (U13.6) left open? | not judged: its internal pulls are unknown | 0x77 in I2C mode needs pull-ups inside the part (datasheet not on file); the produced v2 has them open too (note N6) | SPL07-003 pressure sensor (Goermicro datasheet v1.0) is not in documents/ | GAP — needs the datasheet |
| BUS-68 | Does GO firmware (ESP32) switch off the accelerometer's (U14) SA0 pull-up by writing 0x90 to CTRL_REG0? | not done: no requirement asks for the write; until it is written 143 µA flows | the write at start-up; without it every unit draws 143 µA more in standby | LIS2DH12 accelerometer Rev 6 Table 3 p9, Table 13 note 1 p21, Table 26 p33: SA0 internal pull-up 20-54 kOhm on by default; SA0 is grounded (R-V3-33) | GAP — a GO firmware setting (finding F3) |
| BUS-69 | How much current flows in deep sleep through the paths that are always connected, VDD_SW on? | 173 µA (143 µA of it the SA0 pull-up) | no standby budget exists to judge it against | no standby budget in requirements.md or SPEC-SHEET.md (section 6: battery life not specified); paths in finding F3 | GAP — a standby budget is needed |
| BUS-70 | Same as BUS-69, VDD_SW off | 147 µA (143 µA of it the SA0 pull-up) | no standby budget exists | no standby budget in requirements.md or SPEC-SHEET.md; paths in finding F3 | GAP — a standby budget is needed |
| BUS-71 | U17 reset by EXP_RST frees a held bus; JP7 on +3.3V | JP7 puts U17 on +3.3V; a low of ≥ 4 ns on EXP_RST (IO27, R60 100K pull-up) resets U17: its ports become inputs and R33 turns VDD_SW on; the ePaper RES floats until GO firmware drives P2 again (known, R-V3-52) | checked by eye (netlist) | R-V3-52; TCA6408A 6.7 p8 (tW 4 ns), 8.3.4 p20; netlist | PASS |
| BUS-72 | Digital nets on U9's 2.8 V rail (VDD_BAK) | VDD_BAK feeds only the GNSS backup supply pin (U18 V_BCKP) and the not-fitted CO read-out; no fitted digital net runs between it and another rail. If U22/U23 are fitted, the ADS1115's pins take 5.5 V whatever its VDD (LMP91002: no rating on file) | checked by eye (netlist) | netlist IN/sch.net; design/parts/ADS1115IDGSR/part.md (digital pins -0.3 ... 5.5 V, independent of VDD, p4) | PASS |
| BUS-73 | Does SCL stay high long enough at 100 kHz (counted at 0.7 VDD), worst-case bus? | 3.977 µs [3.966 µs … 3.987 µs], calculated with equal 5 µs halves counted from the master's release (assumed) | ≥ 4 µs; a shorter high can make a part misread a bit | NXP I2C specification UM10204 rev 6 Table 10 (tHIGH >= 4.0 us, Standard-mode); S12 CO2 sensor TDE15933 Table 2.1 p5; TCA6408A expander 6.6 p8 (tsch 4 us) | FAIL — now GAP until measured (review R-09): the master timing was assumed; bench evidence from v3.0 shows the C5 master synchronises the clock, about 4.9-5.2 µs estimated for 3.1 (finding F4); confirm on a 3.1 board |
| BUS-74 | Same as BUS-73, counted at the accelerometer's 0.8 Vdd_IO | 3.632 µs [3.619 µs … 3.646 µs], same assumption | ≥ 4 µs, as BUS-73 | LIS2DH12 accelerometer Rev 6 Table 8 p14 (tw(SCLH) >= 4.0 us, Standard-mode, taken at 0.2 and 0.8 Vdd_IO) | FAIL — now GAP until measured (review R-09): about 4.6-5.0 µs estimated with the v3.0 bench timing (finding F4) |

BUS-69 and BUS-70 have no limit (GAP): the sums are 173 uA with `VDD_SW` on and 147 uA with it off (`bus_calc.txt`), see finding F3.
Rise time over the whole range (`bus_calc.txt`): 394 ns (low corner: 100 pF, U15 off) to 727 ns (high corner: 181 pF, SPS30
switched in, R +1 %).
QON low has two figures: BUS-62 (331 mV [324.4 … 337.6]) takes Q7's on-resistance as 1 Ω and the rail at ±2 %; analog-discretes ANA-SW-06 (351 mV [321 … 381]) takes 0-2 kΩ (no SI1308EDL datasheet on file) and ±3 %. Use ANA-SW-06 as the worst case; both are under 0.4 V.

## 3. Findings, most severe first

**F1 (finding), BUS-05, BUS-06, BUS-09, BUS-10; R26, R30: I2C rise time against the 300 ns of the gauge and the touch IC. Severity: fix. After the review: kept as a bench gate (review R-13: the limit is valid by the documents, the physical risk is low).**
- **One problem, four rows:** SCL and SDA, each calculated (BUS-05, BUS-06) and simulated on the routed track (BUS-09, BUS-10).
- **Evidence:** t_r 394-727 ns (calc), 720 ns on the routed ladder at the high corner, against tR <= 300 ns, the only rise-time limit of the BQ27742-G1 gauge (SLUSBV9D 6.21 p11) and of the CAP1203 touch IC (DS00001572B Table 2-2 p8, for 10-400 kHz). R-V3-51 compared only with UM10204's 1000 ns. No pull-up meets both: 300 ns at 181 pF needs Rp <= 1.96 kOhm, while the gauge's low is guaranteed only at 1 mA (0.4 V, p7), which needs Rp >= 2.98 kOhm to stay under the LP5036's VIL of 0.40 V (SLVSEH1B p8); both hold only below 119 pF. TI's own pin note (p3) asks for 10 kOhm, which meets 300 ns only up to 35 pF, so the limit reads like a copied fast-mode figure.
- **Context from the produced v2 (conditional):** v2 uses 10K pull-ups with the same BQ27742 and CAP1203, and a v2 scope capture of 2026-11-30 shows SCL rising (30-70 %) in about 0.7 µs, close to 3.1's 720 ns. If v2 units show no gauge or touch read errors, that is practical evidence the 300 ns figure does not bind at 100 kHz.
- **What it does to the product, if it binds:** gauge and touch reads that fail now and then (NACK, wrong byte): a missing battery reading or a missed touch, more at low temperature and with the SPS30 switched in. The other parts are inside their limits.
- **What to do:** on the first boards, scope SDA/SCL at U3 and at CN2 at 100 kHz and run gauge and touch reads through a cold soak; check v2 units for read errors. If reads fail, give the gauge and charger a segment of their own (switch or buffer); do not take R26/R30 below about 3 kOhm (BUS-13, BUS-14 then fail).

**F2 (finding), BUS-17, BUS-20 (BUS-16 conditional); /SDA, /SCL, `VDD_SW`: I2C with the switched rail off. Severity: fix. After the review: review R-01, "stop" for the rail-off feature (not for the board): decide before fab.**
- **Evidence:** a known open point (requirements.md, Load switch ECO, Open; CHANGES-v3.md section 6), now with numbers. With `VDD_SW` off the bus reaches the LIS2DH12's VIH (2.65 V, Rev 6 p12) only while the unpowered parts draw <= 279 uA from the rail the bus back-feeds (U0TXD low; <= 1.2 mA with U0TXD high) (`vddsw_off_sweep.txt`). At that draw the rail sits at >= 2.09 V (2.17 V with U0TXD high), inside the TAU1113's operating range (2.0 V, Tuya p6), the SGP41's (1.7 V) and the SHT4x's (1.08 V). Once the GNSS module runs (16 mA) the bus idles at 0.74 V, under the TCA6408A's VIL (0.99 V) and the ESP32's (0.83 V).
- **The review's figures (C-05, from the load-switch area, which models each part's start voltage):** the rail floats at 1.70-2.00 V and never reaches 0 V; the bus idles at about 2.28 V (2.03-2.53 V), still under U4's VIH of 2.48 V. So BUS-20's "11 times over VDD + 0.3 V" (rail at 0 V) is not what happens: the SHT4x pins sit 0.46-0.64 V over its VDD, against the 0.3 V allowed (v7.3 Table 6 p10). It fails either way.
- **What it does to the product:** after `VDD_SW` goes off, I2C to everything stops (charger, gauge, expander, LED driver, touch pad). The LP core cannot reach U17 to switch the rail on again, which was the reason for R-V3-52; only the HP core can recover, through EXP_RST. The switched parts run half-powered through their pins (state lost, SGP41 conditioning lost, latch-up risk). The board works if GO firmware never switches `VDD_SW` off.
- **Decide before fab (review R-01):** option 1, a second TMUX121 between the bus and the switched parts (its EN on `EN_SW`), with a discharge path on `VDD_SW`; option 2, GO firmware never switches `VDD_SW` off, and the LP-core reason is dropped. Either way, U0TXD low or an input before any switch-off. Bench: rail off, scope SDA, SCL and `VDD_SW` with U0TXD low and high.

**F3 (finding), BUS-68, BUS-69, BUS-70; U14 pin 3: the accelerometer's SA0 pull-up in standby. Severity: fix (GO firmware). After the review: confirmed; review R-05 lists it among the GO firmware settings to record.**
- **Evidence:** SA0 is tied to GND (R-V3-33) against the LIS2DH12's internal pull-up, on by default: 20.4-54.4 kOhm (Rev 6 Table 3 p9), 23.1 kOhm at 3.31 V, so 143 uA flows from `VDD_ACC` (+3.3V, always on) from every power-up until GO firmware writes 0x90 to CTRL_REG0 (Table 13 note 1 p21, Table 26 p33). Nothing in requirements.md asks for that write. It is 83 % of the always-connected sum (173 uA with `VDD_SW` on, 147 uA off; with the pull-up off 30 uA and 3.3 uA).
- **What it does to the product:** standby current 143 uA higher on every unit: about 1.25 Ah a year, half the 2600 mAh cell. No functional effect.
- **What to do:** GO firmware (ESP32) writes CTRL_REG0 = 0x90 at start-up and after any loss of +3.3V (no hardware change). No standby budget exists to judge the sum against (GAP); one is needed.

**F4 (finding), BUS-73, BUS-74; /SCL: SCL high time at 100 kHz. Severity: fix. After the review: note; both rows now GAP until measured (review R-09: the master timing was assumed).**
- **Calculation:** with equal 5 us halves at 100 kHz (assumed: the ESP32 counts its high period from its own release of SCL; the C5 reference manual is not on file) and the high corner (tau 858 ns), SCL is above 0.7 VDD for 3.97 us and above the LIS2DH12's 0.8 Vdd_IO for 3.62 us, against tHIGH >= 4.0 us (UM10204 Table 10; S12 TDE15933 Table 2.1 p5; TCA6408A p8; LIS2DH12 Table 8 p14). 4.52 / 4.17 us at 90 kHz.
- **Bench evidence from v3.0** (prototype board, scope capture 2026-11-30, 100K pull-ups): the C5 master synchronises the clock: it waits for SCL to rise, then holds it high for about 5.5-5.8 µs. At 3.1 with 4.7K that gives an estimated tHIGH of about 4.9-5.2 µs at 0.7 VDD and 4.6-5.0 µs at 0.8 VDD, so BUS-73/74 (3.97 / 3.62 µs, which assumed no synchronisation) look pessimistic.
- **What it does to the product:** if the high were short, rare misread bits at the accelerometer and other parts at the high-capacitance corner. With the bench timing, none expected.
- **What to do:** scope SCL on a 3.1 board at 100 kHz. Only if tHIGH is under 4 µs, GO firmware runs the bus at 90 kHz.

**Notes**

| ID | Assertion or pin | Evidence | What it does to the board | Severity | Action |
|---|---|---|---|---|---|
| N1 | BUS-31 | TAU1113 VOH 2.64 V (given at 5.3 mA) against ESP32 VIH 0.75 x 3.376 V = 2.53 V: 4 % at the +2 % rail corner. The real load is 1 uA. At pdn-3v3's wider rail range the margin is 1.6 % and the row still passes (review C-01, which found the areas used different +3.3V ranges; REV-12, the review's re-check of BUS-31) | none expected | note | none |
| N2 | BUS-62 | QON low 0.338 V against VIL_QON 0.40 V (SLUSEG4C p16): 62 mV, from the ESP32's no-load VOL of 10 % VDD (p32); 20 uA flows. With Q7 at up to 2 kOhm, analog-discretes ANA-SW-06 gives 0.381 V, the worst case (see under the table) | none expected | note | none |
| N3 | BUS-28 | ESP32 low on SDA/SCL 0.35 V against the LP5036's VIL 0.40 V: 50 mV, same 10 % VDD figure | none expected | note | none |
| N4 | BUS-36 | a UART tool driving U0RXD against U18 TXD1 sees 6.6 mA through R75, above the 3.9-5.3 mA the TAU1113 is characterised at (no rating given) | none in use; a stressed GNSS output during tool contention | note | none, or 1K for R75 if contention matters |
| N5 | sleep sum; U25 | R76 + R77 draw 30 uA through the datasheet's Q2 (inside U25) for as long as `VDD_SW` is on (TPS27081A p1), R33 3.3 uA while it is off | standby current | note | for agent `load-switch` |
| N6 | BUS-67; U13 pins 5, 6 | SDO and CSB open; the SPL07-003 document is not on file. The produced `v2` has them open too (tag `v2` netlist), so the address v2's GO firmware uses holds; 0x76 and 0x77 are free either way | none if v2 works | note | none |
| N7 | U16 pin 8 | COMSEL tied to GND against an internal pull-up of unknown value (PSP15871 p3): a current while `VDD_S12` is on | standby current, unknown | note | ask Senseair or measure |
| N8 | BUS-65; U4 IO9 | requirements.md asks GO firmware to read EEPA with the internal pull on; with `VDD_SW` off that pull (45 kOhm) feeds about 70 uA into the unpowered S12's pin 6 | back-feed into the off rail (adds to finding F2) | note | GO firmware: no pull on IO9 while the rail is off |

Eight notes (N1 to N8). Known items confirmed, not counted: the charger's pulse is not latched by U17 and reaches IO6 at
259.7 us (BUS-42; R-V3-30); its deep-sleep wake is unproven (BUS-43); ePaper RES floats after an EXP_RST pulse until GO firmware
drives P2 (BUS-71; R-V3-52).

## 4. Against the earlier result

Earlier: `electrical-2026-11-25` (3.0 board 4e7d0954) and `check-2026-11-26-c6b06365` (`sig_extract.py`, `sig_calc.py`): SCL
274.0 mm with 24 vias, SDA 264.7 mm with 21 vias, bus 100-157 pF, IPC-2141 line constants at er 4.4; R-V3-51 took 98-154 pF and
gave 0.39-0.61 us at 4.7K. Both were judged against UM10204 only.

Now (3.1 board 8c3e6696, re-layout C): SCL 274.8 mm with 24 vias, SDA 264.9 mm with 21 vias (the routing moved little), bus
100-181 pF, 394-727 ns. The scripts were rewritten, not copied: `bus_geom.py` replaces `sig_extract.py` and also builds the
routed ladders; `xsec_fd.py` replaces the IPC-2141 constants (it prints IPC-2141 beside the solve: 1-4 % apart on the outer
layers); `bus_calc.py` replaces the I2C part of `sig_calc.py`. The SPI part is agent `si-fast`'s. What moved the numbers:

- High end +24 pF. Parts without a pin figure now take UM10204's 10 pF at the high end; before, the BQ27742 took the BQ27427's
  5 pF (a v1 part). The ESP32 (4 pF) and TMUX121 (3.4 pF) high ends allow for the module trace and the off state. The touch pad
  board now has its own routed copper (52 mm on a 1.0 mm two-layer board, 0.055-0.078 pF/mm) and the CAP1203 5-10 pF, in place
  of a fixed 9.3 pF. Pad metal (0.8-2.4 pF a line) and a +10 % coupling allowance are new.
- The TCA6408A's SDA is 7/8 pF (Cio, SCPS192E p7); `sig_calc.py` used the P-port's 7.5/8.5 pF.
- Copper: 36.3-43.4 pF on SCL (38.4 pF before at er 4.4).
- New limits: the BQ27742's and CAP1203's 300 ns (finding F1), the gauge's 1 mA VOL point and the LP5036's 0.40 V VIL (the pull-up
  window), tHIGH at 100 kHz (finding F4).
- This area owns the I2C bus figures: analog-discretes' ANA-CO-09 still uses R-V3-51's 154 pF (review C-11, which found three different bus capacitances; 100-181 pF here is the better-founded figure).

## 5. What could not be settled, and what would settle it

- The load of the unpowered `VDD_SW` parts on a back-fed rail, and whether the GNSS (2.0 V) or the S12 start from it: agent
  `load-switch`'s back-feed figures (rail 1.70-2.00 V, review C-05), then the bench in finding F2.
- Whether the BQ27742 and the CAP1203 work with 0.4-0.73 us edges at 100 kHz: the bench in finding F1, and the read-error record of v2 units (about 0.7 µs edges).
- How the ESP32-C5's I2C master times its SCL high (reference manual not in `documents/`): the v3.0 bench evidence shows clock synchronisation; a scope on SCL of a 3.1 board confirms it (finding F4).
- Pin capacitance of the BQ27742, BQ25628, SGP41, SHT4x, SPL07, LIS2DH12, S12, LP5036, SPS30 and TAU1113 (no figure on file):
  measure t_r on a bare board with a known pull-up and back out Cb.
- SPL07-003: levels, ratings, SDO and CSB pulls (BUS-23, BUS-67): its datasheet v1.0 (confidential, not in `documents/`).
- SGP41 pin rating while unpowered (BUS-22): not in datasheet v1.0; ask Sensirion.
- S12 EEPA level and polarity (BUS-65) and its COMSEL pull-up value (N7): Senseair.
- A 256 us low on IO6 as a deep-sleep wake (BUS-43): bench (R-V3-30).
- A standby budget to judge BUS-69/70 against: a requirement.
- SDA/SCL coupling is an allowance (+10 %), not a solve; cable capacitance is assumed (30-80 pF/m).

## 6. How to re-run

From the repository root, with KiCad 10 (`K` = kicad-cli, `KPY` = KiCad's python3), python3 with numpy, scipy, matplotlib,
ngspice 47, and `S` = the ee-review skill's `scripts` folder. `D=design/airgradient-go-main/simulation/buses-levels`.

```sh
# inputs (as IN/ of this run): the board's geometry dump and the netlist
mkdir -p /tmp/go && cp PCB/airgradient-go-main/airgradient-go-main.kicad_* /tmp/go/
cp design/airgradient-go-main/layout/project_rules.dru /tmp/go/airgradient-go-main.kicad_dru
$KPY $D/dump.py /tmp/go/airgradient-go-main.kicad_pcb /tmp/go/board.json      # zones as saved; --fill only on this full copy
$K sch export netlist -o /tmp/go/sch.net PCB/airgradient-go-main/airgradient-go-main.kicad_sch   # read for the review rows
# copper, ladders, touch pad board, values
cd $D
python3 xsec_fd.py xsec.json
python3 bus_geom.py /tmp/go/board.json xsec.json
$KPY touch_geom.py ../../../../PCB/touch-pad/touch_pad.kicad_pcb touch_geom.json
python3 bus_calc.py > bus_calc.txt            # writes the board-derived values into buses-levels.json
python3 $S/assert_check.py buses-levels.json --blocks ../../blocks > assert_check.txt
python3 vddsw_off_sweep.py                    # after assert_check (it reads buses-levels.values.inc)
```

Files: `buses-levels.json` (assertions, values, `value_sources`), `buses-levels.values.inc` (written by `assert_check.py`),
benches `i2c_scl_ladder.cir`, `i2c_sda_ladder.cir`, `i2c_vddsw_off.cir`, `int_chg_pulse.cir`, `uart_rc.cir`, ladders
`ladder_{scl,sda}_{lo,hi}.inc`, scripts `xsec_fd.py`, `bus_geom.py`, `touch_geom.py`, `bus_calc.py`, `vddsw_off_sweep.py`,
`dump.py` (copied from the power-path work of 2026-11-24), results `xsec.json`, `bus_geom.json`, `touch_geom.json`,
`bus_calc.txt`, `vddsw_off_sweep.txt`, `vddsw_off_sweep.png`, `assert_check.txt`.

## Figures (first run, board 8c3e6696)

![I²C bus and VDD_SW with the rail off (superseded by the re-run: no I²C part is on VDD_SW any more).](vddsw_off_sweep.png)

*I²C bus and VDD_SW with the rail off (superseded by the re-run: no I²C part is on VDD_SW any more).*

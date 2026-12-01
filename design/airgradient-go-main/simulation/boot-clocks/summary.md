# boot-clocks: power-up and boot of U4, strapping pins, Y1, U7 watchdog, U17 reset

Design: GO main 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic sha1 `1039b1a5`. Jumpers as on the board: JP7 and JP8 bridged 1-2 (U17 and U14 on +3.3V); JP1–JP6 bridged 1-2 (their parts on VDD_SW). Parts not fitted are left out (C34, R37, R3).

assert_check: 30 assertions, 27 PASS, 0 FAIL, 0 WARN, 3 GAP (review rows that need the first board), 0 PENDING. Findings: no stop, no fix, seven notes.


## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

**Status:** ESP32 start-up, the crystal and the watchdog are unchanged. New: the GNSS supply order at cell insertion, and the rules for resetting the S12 through P7. **Corrected by the review:** BOOT-33's slow corner is −0.40 ms, not −0.26 ms (R-17); with R80 51K the GNSS off time is ≥ 4 s, not 2.5 s (R-16); EEPA's polarity is still to be confirmed with Senseair (R-23).

Board sha1 `842d8600`, root schematic sha1 `abdac7e8` (working tree of `v3-fixed-parts`). Rows 30 → 46: 38 PASS, 2 FAIL, 1 WARN, 5 GAP (new rows BOOT-31 to BOOT-46). New benches: `gnss_order.cir` (order of the two GNSS supplies at power-up), `gnss_off.cir` (how fast VDD_GPS falls at switch-off); plot `gnss_rerun1201.png` from `plot_gnss_rerun.py`.

![Re-run 2026-12-01. Left: GNSS supply order at cell insertion (backup VDD_BAK must pass 0.8 × 1.8 V before the main supply passes 0.8 × 2.0 V, TAU1113 Fig. 4). Right: VDD_GPS fall after EN_SW goes low (log scale) against 0.3 V. The review corrected two things drawn here: U9's slowest start is 1.98 V/ms (the orange 'slowest' curve uses 2.45 V/ms), so the slow corner is −0.40 ms, not −0.26 ms; and the firmware off time is ≥ 4 s with R80 51K, not the 2.5 s marked.](gnss_rerun1201.png)

*Re-run 2026-12-01. Left: GNSS supply order at cell insertion (backup VDD_BAK must pass 0.8 × 1.8 V before the main supply passes 0.8 × 2.0 V, TAU1113 Fig. 4). Right: VDD_GPS fall after EN_SW goes low (log scale) against 0.3 V. The review corrected two things drawn here: U9's slowest start is 1.98 V/ms (the orange 'slowest' curve uses 2.45 V/ms), so the slow corner is −0.40 ms, not −0.26 ms; and the firmware off time is ≥ 4 s with R80 51K, not the 2.5 s marked.*


- **Decide:** the GNSS backup supply sits below its main supply (BOOT-31). VDD_BAK − VDD_GPS is −8 mV nominal and −157 to +141 mV over tolerances; when the cell falls below about 3.31 V, U9 drops out and VDD_BAK follows the cell down. Tuya §5.1 (printed p20) asks for backup ≥ main, but Tuya's own minimal design (§8.1 Fig. 8, printed p25) feeds AVDD_BAK from VDD through a diode, so about 0.3 V below VDD. Accept on that evidence, or wait for Allystar's answer (review R-02). pdn-3v3 PDN-28 and load-switch LSW-61 reach the same verdict with their own +3.3V models (−28 and −31 mV nominal).
- **GO firmware (ESP32):**
  - After a power-on reset: switch the GNSS off once (EN_SW low for ≥ 2.5 s), then on. This cures BOOT-33 (at one corner the main supply comes up 0.26 ms before the backup) and stands in for the PRRSTX reset (BOOT-34). The board-side alternative is R33 to GND instead of +3.3V, so VDD_SW, now feeding only the GNSS, stays off until firmware enables it.
  - Switch-off: send the power-down command, wait ≥ 500 ms, pull EN_SW low, keep it low ≥ 2.5 s (BOOT-38); VDD_GPS reaches 0.3 V after 1.40 s nominal and 2.13 s at the slow corner. (load-switch, with a wider sweep of the module's own capacitance, asks for ≥ 4 s.)
  - After every GNSS switch-on: re-send the UART settings; the module starts at 9600 baud unless they were saved (Tuya Table 10, printed p23).
  - S12 reset: check that EEPA is low, then drive P7 low for ≥ 10 ms (assumed: Senseair gives none); release P7; wait 30 ms before I²C, and 128 ms more before a single measurement. Set P7's output bit to 1 (its default) before making P7 an output: writing 0 first resets the S12.
  - EXP_RST: a pulse now releases S12 EN and switches the GNSS on. Rewrite P6 and P7 right after it, and never pulse it within 2.5 s of a GNSS switch-off (BOOT-43).
- **Measure on the first boards:** with the GNSS off, at ≥ 60 °C and U0TXD idling high, VDD_GPS and RXD1 (U18 pin 3) must both stay ≤ 0.3 V (BOOT-37); the VDD_GPS fall time after EN_SW goes low (BOOT-38); VDD_BAK and +3.3V on a scope at cell insertion (BOOT-32/33).
- **Fine:** S12 EN reads high at 3.11 V against a 2.32 V threshold and low at 0.25 V or less against 0.96 V, inside its allowed range in every state; the I²C back-feed into VDD_SW is gone; with the GNSS off, U25's leakage holds VDD_GPS at only 0.10 V; after the first power-up the backup supply is always up before the main supply; PRTRG left open puts the module in normal mode.
- **Old rows:** BOOT-01 to BOOT-30 stand (EN/U7, the strapping pins, Y1, the watchdog, U17 RESET, EN_SW with R33, R76, R77, and U8 are untouched). About 4 µF of sensor capacitors moved onto +3.3V, which only slows the ramp, away from BOOT-06/07's 0.1 ms limit. BOOT-26 still holds. BOOT-25 and BOOT-28 are superseded by BOOT-44/45; the case in BOOT-10 where the bus is clamped with VDD_SW off no longer exists.

| ID | Claim | Result vs limit (source) | Status |
|---|---|---|---|
| BOOT-31 | VDD_BAK ≥ VDD_GPS while running | −8.2 mV [−157 … +141 mV] vs ≥ 0 V (Tuya §5.1 p20; SBVS277C p6 ±1.5 %) | FAIL |
| BOOT-32 | Cell in, nominal: VDD_BAK at 1.44 V before VDD_GPS at 1.6 V | +56 µs (0.410 ms vs 0.466 ms) vs ≥ 0 s (Tuya Fig. 4 p20, Table 8 p17) | PASS (thin) |
| BOOT-33 | Same, U9 at its slowest (tSTR max), +3.3V at its fastest | −259 µs (0.688 ms vs 0.429 ms) vs ≥ 0 s | FAIL |
| BOOT-34 | PRRSTX held > 10 ms after both supplies | 0 s, pin not connected, vs ≥ 10 ms (Tuya §5.2.1 p20) | WARN (user decision) |
| BOOT-35 | Later switch-ons: backup first; PRTRG open | VDD_BAK is always on; open PRTRG gives normal mode (§5.4 p22) | PASS |
| BOOT-36 | VDD_GPS off level from U25 leakage × R80 | 102 mV vs ≤ 300 mV (Tuya §5.2.2 p21; SLVSBE9E p5, 2 µA at 85 °C) | PASS |
| BOOT-37 | Off level with D9 reverse leakage and U27 Ioff | needs D9 IR ≤ 2.9 µA (RXD1) and ≤ 5.9 µA in total (rail); no datasheets | GAP |
| BOOT-38 | Firmware off time 2.5 s is enough, slow corner | 0.223 V at 2.5 s vs ≤ 0.3 V; reaches 0.3 V at 1.40 s nominal, 2.13 s slow | PASS |
| BOOT-39 | S12 EN high with P7 as an input | 1.34 × (3.11 V vs VIH 0.7 VBB; PSP15871 §4.3 p6) | PASS |
| BOOT-40 | S12 EN low with P7 driving low | 0.26 × (0.25 V bound vs VIL 0.3 VBB) | PASS |
| BOOT-41 | Shortest EN low pulse that resets the S12 | not given in PSP15871 (p3, p5 note 1) | GAP |
| BOOT-42 | S12 restart timing; EN low only outside EEPROM writes | PORT 30 ms, CCT 128 ms, write ≤ 180 ms (p7); EEPA goes to IO9 (PCN16844) | PASS |
| BOOT-43 | What an EXP_RST pulse does now | P7 and P6 become inputs: EN rises in about 4 µs, the GNSS switches on | PASS (firmware rule) |
| BOOT-44 | U17 pins after reset | P7 held by R44; P0 still floats (up to 80 µA, SCPS192E p7) | PASS |
| BOOT-45 | Back-powering after the change | I²C parts now on +3.3V; D9 and U27 block the UART (leakage is BOOT-37) | PASS |
| BOOT-46 | S12 EN within −0.3 V to VBB + 0.3 V | P7, R44 and the S12 all on +3.3V | PASS |

| ID | Row | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| N-8 | BOOT-31 | −157 to +141 mV; once the cell is below 3.31 V, VDD_BAK equals the cell voltage | Not documented. Possibly lost backup data, so slower fixes. Fig. 8 runs about 0.3 V below main, which suggests that is tolerated | decide | Accept on Fig. 8, or ask Allystar (R-02) |
| N-9 | BOOT-33 | −0.26 ms at the corner, +56 µs nominal | On some cell insertions the main supply comes first and no reset follows; the module may start with a bad backup domain until the next power cycle | fix (firmware) | Firmware GNSS cycle after a power-on reset, or R33 to GND |
| N-10 | BOOT-34, 35 | PRRSTX and PRTRG not connected | The module relies on its own power-on reset; the BootROM recovery mode cannot be reached on the board | note (accepted) | Test pads on a later board |
| N-11 | BOOT-37 | Datasheets for D9 and U27 missing | If D9 leaks more than 2.9 µA when hot, RXD1 sits above 0.3 V while the GNSS is off | note (GAP) | Add the datasheets; measure hot |
| N-12 | BOOT-38, 43 | 0.3 V reached after 2.13 s at the slow corner | Switching on sooner, or an EXP_RST, re-powers the GNSS on residual voltage | note (firmware) | Off ≥ 2.5 s (load-switch: ≥ 4 s); EXP_RST rule |
| N-13 | BOOT-41 | No EN pulse width given | A pulse that is too short may not reset the S12 | note (GAP) | ≥ 10 ms; ask Senseair |
| N-3 (update) | BOOT-44 | P7 no longer floats | Only P0 adds up to 80 µA of sleep current | note | P0 as an output, low |

Assumed or not checked: U27 output resistance 70 Ω and 1 ns edge (swept 0.5–3 ns, 40–70 Ω), Ioff GAP; D9 Cj 2 pF, reverse leakage GAP. U9 start-up delay 75 µs and slope 4.3 V/ms from SBVS277C Figures 6-50 and 6-54; the slow slope 2.45 V/ms after 100 µs derived from tSTR max at a constant slope; U8's Tdelay 321 µs is the only (typical) figure SLVSEU9D gives; VDD_GPS taken equal to +3.3V, the earliest it can rise. The USB-only start (no cell) was not computed: VDD_BAK then follows the charger's BAT pin; the firmware power cycle covers it. TAU1113 internal capacitance 1 µF nominal, 2.2 µF slow; module current during the fall left out; U25 leakage 2 µA (typical at 85 °C and 5 V; the only maximum, 20 µA at 8 V, would give 1.0 V). S12 EN leakage 1 µA and 5 pF assumed; 10 ms EN low only by analogy with PSINT. The TAU1113 datasheet's Figure 8 seems to break both §5.1 (backup ≥ main) and Figure 4 (backup first), which is why BOOT-31 is put to a decision.

Re-run: `python3 ~/.claude/skills/ee-review/scripts/assert_check.py boot-clocks.json --blocks ../../blocks > assert_check.txt`; `python3 plot_gnss_rerun.py <workdir> --ngspice <ngspice>`.

## Bottom line (after the review)
- **Decide:** nothing in this area. Keep U7 fitted and C33 at 500 pF: without U7 some power-ups could fail to boot (N-1).
- **Set in GO firmware or gauge data flash:** GO firmware (ESP32) only; four of the seven notes are its to-dos, although the notes say "no fix" for the board:
  - U17 P0 and P7 as outputs, low: as floating inputs they draw up to 80 µA more in sleep. A free U17 pin (P0 or P7) is also wanted for S12 EN or GNSS PRRSTX; a pin that gets one of those is driven instead (N-3).
  - U17 P2 as an output, and a display reset at every boot: until then the ePaper reset line floats, after every power-up and every EXP_RST (N-6).
  - Feed the TPL5010 watchdog (DONE on IO4) at least every 429 s − 20 ms, the shortest interval of any unit; fed less often, U7 resets U4 (N-5, BOOT-19/20).
  - Declare a BLE sleep-clock accuracy of ≥ 250 ppm, or recalibrate the slow clock often: the 32 kHz crystal reaches −242 ppm at −40 °C, and a tighter declared figure can drop BLE links (N-2, BOOT-14).
  - Gauge data flash: nothing.
- **Measure on the first boards:** ePaper CS and SCLK from power-up (BOOT-12); the 32 kHz swing at XTAL_32K_P with a ≤ 1 pF probe, where ≤ 3.2 Vpp keeps Y1 within its drive rating (BOOT-18); the 32 kHz frequency against the 48 MHz crystal (rtc_clk_cal), where about ±25 ppm means the 6 pF part is fitted (BOOT-30).
- **Changed by the review:** nothing withdrawn or moved — the cross-area review agrees with N-1 to N-7 (`../review/summary.md` §2). It corrects mechanisms without changing a verdict: VDD_SW rises in 0.37 ms at power-up, not 1.8 ms (review C-03, VDD_SW rise time); with VDD_SW off the rail sits at 1.70–2.00 V and the bus near 2.28 V, not at the 0.6 V of BOOT-10 (review C-05, VDD_SW off); VDD_SW's 14.4 µF bank is not in this area's 35–80 µF ramp (review R-12, checks no area owns).
- **Fine:** EN reset timing with U7 (EN released 420 ms after +3.3V), strapping pins (SPI boot), U17's reset and power-up states, VDD_SW up before U4 leaves reset, Y1's load (6.11 pF against 6 pF) and gain margin, the watchdog interval (429–479 s), power-on order and back-powering at power-up (BOOT-01 to 11, 13 to 17, 19 to 29).
- **Count after the review:** 0 FAIL rows stand (= 0 problems), 3 GAP (BOOT-12, 18, 30). The tally line above is from before the review; the review changed nothing in it.

## 1. Models

| Model | File | Basis | Cannot tell |
|---|---|---|---|
| +3.3V start-up, VDD_SW, /EN | boot_en_ramp.cir; sweep_en_ramp.py | **U8:** no switching until Tdelay 321 µs (SLVSEU9D p6), then an average output current S·t until 3.308 V, then ideal regulation. S is fitted to SLVSEU9D Fig. 10-30 p26 (0 to 3.3 V in 123 µs, one 22 µF 0603 at 10–22 µF effective): 4.4–9.6 kA/s. **Rail:** 35/46/80 µF effective (assumed), 1 mA load (assumed). **U7:** RSTn modelled as 300 Ω to ground (VOL 0.3 V at 1 mA, SNAS651A p6). It holds from when +3.3V passes U7's POR level (swept 0.8–1.8 V) for t_Rext + tRSTn = 100 + 320 ms typ (p6, Fig. 9 p10). **U25:** follows VIN linearly, 1.8 ms for 10–90 %, once EN_SW (R33 into 15 pF) passes 1.30 V (SLVSBE9E Eq. 3 p11, Eq. 5 p12). | Loop dynamics and overshoot; the true slope and capacitance; U7 below 1.8 V |
| Crystal stray | xtal_cap_fd.py on xtal_geom.json | 3D finite-volume Laplace solve of the F.Cu copper over the solid In1 plane. Prepreg 0.1164 mm, εr 4.16 (stackup). Mask 0.01 mm, εr 3.3 (KiCad default). All other copper at 0 V. Checked against Hammerstad-Jensen (0.1081 pF/mm, w 0.2 mm, no mask); grid study in fd_grid_study.txt | Module-internal and part-body capacitance (assumed, swept) |
| Crystal numbers | xtal_numbers.py; BOOT-13..17 | FC-135R p2 values (C1 3.4 fF and C0 1.0 pF typ; B −0.04 ppm/°C² max); gm_crit = 4·ESR·ω²·(C0+CL)²; drive level in the ST AN2867 form | Oscillator amplitude and gain |

The kicad-happy runs model R31/C33 as a 3.18 kHz filter, and the crystal with a generic 3 pF stray and ±10 % capacitors (CL 7.1 pF). Neither applies here.

## 2. Results

**Terms in this file**
- **EN (/EN, CHIP_PU):** the ESP32's enable pin; held low, it keeps U4 in reset.
- **VIH_nRST / VIL_nRST:** the levels above which the ESP32 reads EN as high (0.75 × VDD, 2.48 V at 3.31 V) and below which it reads EN as low (0.25 × VDD, 0.83 V).
- **VDD:** the +3.3V rail, 3.31 V nominal, 3.21–3.41 V worst case (R-V3-13, U8 output raised to 3.31 V).
- **tSTBL:** how long the supply must be above 2.8 V before EN rises: ≥ 50 µs.
- **tRST:** the shortest EN low pulse that resets the ESP32: ≥ 50 µs.
- **t_Rext, tRSTn:** at power-up U7 first reads its timing resistor R25 (100 ms typ), then holds RSTn low for its reset pulse (320 ms typ).
- **RSTn, DONE, WAKE:** U7's reset output (open drain, on EN); its "still alive" input from U4 (IO4, net WD_RST); its wake output (not connected).
- **VOL / VOH:** the low / high level an output gives.
- **POR:** power-on reset, a chip's own reset while its supply comes up.
- **Strapping pins:** U4 pins read once at reset to choose the boot mode. GPIO28 = 1: boot from the SPI flash; GPIO27 = 1 with SW2 held: USB download.
- **EXP_RST, EN_SW, VDD_SW:** IO27's line to U17's RESET; U17 P6's line to U25's ON/OFF; the switched 3.3 V rail that U25 makes.
- **VIH(on):** the EN_SW level above which U25 turns on: 1.30 V.
- **Corner, fast corner:** one end of a tolerance or sweep range; the fast corner here is 35 µF with 9.6 kA/s.
- **CL:** the load capacitance a crystal is cut for (Y1: 6 pF). The board gives C87 and C88 in series plus the stray.
- **Stray:** capacitance of the copper, module pins and part bodies on the crystal lines.
- **ppm, pullability:** frequency error in parts per million; ppm per pF of load away from CL.
- **Turnover:** a tuning-fork crystal runs slower the further it is from about 25 °C (a parabola, −0.04 ppm/°C² max).
- **ESR:** the crystal's series resistance, which the oscillator must overcome.
- **gm_crit:** the gain the oscillator must give for the crystal to start; it grows with ESR × (C0 + CL)².
- **Drive level (DL):** power dissipated in the crystal; Y1 is rated 0.5 µW.
- **f32k, rtc_clk_cal:** the 32 kHz clock's frequency, and ESP-IDF's routine that measures it against the 48 MHz crystal.
- **ΔICCP:** U17's extra supply current for each input left between levels.
- **looked at, review:** a row settled by reading datasheets and the netlist rather than by a number; the record is in `boot-clocks.json`.
- **[a…b]:** the range over every tolerance corner.
- **Requirements:** R-V3-36 (32 kHz crystal Y1 back on IO0/IO1), R-V3-52 (EN_SW on U17 P6; IO27 resets U17), R-LP-02 (watchdog DONE on IO4; R25 51K, 7–8 min).
- **Documents:** MINI-1 = ESP32-C5-MINI-1 module datasheet v1.4; chip DS = ESP32-C5 chip datasheet v1.5 (values only the chip gives); HDG = Espressif ESP32-C5 Hardware Design Guidelines 2026-10-12; part.md = Y1's part note (`design/parts/X1A0001410006/part.md`); AN2867 = ST's oscillator application note; CHANGES-v3 = the repository's v2 → v3 change list.

**Parts in this file**
- U4: ESP32-C5-MINI-1-N4 module, the processor. IO4 = DONE to U7, IO8 = BUZZ, IO15 = ePaper CS, GPIO23 = SPI clock, IO27 = EXP_RST, GPIO28 = boot strap.
- U7: TPL5010DDCR watchdog timer (SNAS651A): holds EN low at power-up, and resets U4 if DONE is not fed.
- U8: TPS63802 buck-boost converter (SLVSEU9D): makes +3.3V.
- U17: TCA6408A I/O expander (SCPS192E): P6 = EN_SW, P2 = ePaper reset, P0 and P7 unused.
- U25: TPS27081A load switch (SLVSBE9E): makes VDD_SW from +3.3V. R76 100K and R77 10K set its turn-on level and slew.
- Y1: Epson FC-135R 32.768 kHz crystal, ordered as CL 6 pF (LCSC C94673). C87, C88: its 8.2 pF load capacitors.
- R31 100K and C33 500 pF: EN pull-up and EN capacitor.
- R25 51K: sets U7's interval. R33 1M: EN_SW pull-up. R60 100K: EXP_RST pull-up. R39 100K: ePaper CS pull-up.
- R36 10K: GPIO28 pull-up. SW2: button that pulls GPIO28 low (download mode).
- Q4: SS8050-G transistor that drives the buzzer, base fed from IO8.
- U3: BQ27742 fuel gauge and protector (SLUSBV9D). U5: BQ25628 charger (SLUSEG4C). U15: TMUX121 bus switch to the SPS30 (SCDS381). U14: LIS2DH12 accelerometer.
- On VDD_SW: U10 SGP41, U12 SHT4x, U13 SPL07-003, U16 Senseair S12, CN3 (spare I²C header), U18 TAU1113 GNSS (its VCC; V_BCKP comes from VDD_BAK, the 2.8 V backup rail).

Result = simulated or calculated, not measured on a board.

| ID | Check | Result (sim/calc) | Limit | Source | Status |
|---|---|---|---|---|---|
| BOOT-01 | EN passes VIH_nRST at least tSTBL after +3.3V reaches 2.8 V | 420 ms (sweep 419.92–420.04) | ≥ 50 µs | MINI-1 v1.4 Table 4-8, Fig. 4-2 p20 | PASS |
| BOOT-02 | Does U7 pull EN low enough for the ESP32 to read it as low? | U7 pulls EN to 0.30 V (0.36 of the limit [0.35…0.37]) | ≤ 0.83 V: VIL_nRST = 0.25 × VDD (0.80 V at 3.21 V) | TPL5010 (SNAS651A) p6; MINI-1 Table 6-3 p33 | PASS |
| BOOT-03 | Is EN high enough after U7 releases it? | 3.30 V: 3.31 V less 5 mV of leakage through R31 (1.33 × the limit) | ≥ 2.48 V: VIH_nRST = 0.75 × VDD | MINI-1 Table 6-3 p32 | PASS |
| BOOT-04 | Watchdog reset pulse (tRSTn) against tRST | 320 ms (typ) | ≥ 50 µs | SNAS651A p6 | PASS |
| BOOT-05 | U7 pulls EN early enough | looked at: EN < 0.75·VDD in all 36 cases | review | SNAS651A 7.3 p5, 8.3.3 p10 | PASS |
| BOOT-06 | +3.3V ramp for U17 POR, nominal | 204 µs | 0.1 ms – 2 s | SCPS192E Table 10-1 p31 | PASS |
| BOOT-07 | same, fast corner | 153 µs (sweep 153–340) | 0.1 ms – 2 s | same | PASS |
| BOOT-08 | GPIO28 = 1 through reset, so U4 boots from SPI | 3.31 V, less 0.4 mV of leakage (1.33 × the limit) | ≥ 2.48 V: VIH = 0.75 × VDD | MINI-1 Tables 4-1..4-3 pp16-18 | PASS |
| BOOT-09 | GPIO27 = 1 through reset (USB download with SW2) | 3.30 V: 3.31 V less 5 mV through R60 and the pull-up (1.33 × the limit) | ≥ 2.48 V: VIH = 0.75 × VDD | MINI-1 Tables 4-3, 4-5 | PASS |
| BOOT-10 | Other straps irrelevant, also with VDD_SW off | looked at | review | MINI-1 Tables 4-1..4-7 | PASS |
| BOOT-11 | IO15 (ePaper CS) above SSD1680 VIH through reset | 3.28 V: 3.31 V less 33 mV through R39 and the pull-up (1.24 × the limit) | ≥ 2.65 V: SSD1680 VIH = 0.8 × VDDIO | SSD1680 p40; chip DS v1.5 Table 2-1 p20 (chip only) | PASS |
| BOOT-12 | Does anything drive IO15 (ePaper CS, also the module's SPICS1 flash-select pin) low while U4 runs its ROM boot? | not checked yet; the N4 module has no PSRAM, so nothing should, and even then the display's clock (GPIO23) stays idle | IO15 stays high through boot; if it did not, the display would see CS without a clock, so no write | ESP32-C5-MINI-1 module (v1.4) Table 3-1 note 2 p14 | GAP — look on the first board: scope ePaper CS and SCLK from power-up |
| BOOT-13 | Y1 offset at 25 °C (design tolerances) | −3.9 ppm [−8.9…+1.3] | ±20 ppm | FC-135R p2 | PASS |
| BOOT-14 | Largest 32 kHz error at low temperature (−40 °C): load offset with module spreads, −20 ppm tolerance, −3 ppm first-year ageing, turnover | −223 ppm [−242…−201] | ±500 ppm (BLE sleep-clock budget) | part.md; FC-135R p2 | PASS |
| BOOT-15 | Largest 32 kHz error at 25 °C if Y1 is really a CL 12.5 pF part: load offset with module spreads, +20 ppm tolerance, +3 ppm first-year ageing | +136 ppm [+117…+158] | ±500 ppm | FC-135R p2 | PASS |
| BOOT-16 | Is Y1's ESR within what the ESP32's 32 kHz oscillator accepts? | 50 kΩ max (0.71 of the limit) | ≤ 70 kΩ | Epson FC-135R p2; MINI-1 Fig. 9-1 p51 | PASS |
| BOOT-17 | Gain the oscillator must give for Y1 to start (gm_crit), against Espressif's reference crystal and load | 0.43 µA/V, 0.445 × the reference [0.414…0.474] | ≤ 0.96 µA/V, what the reference circuit (70 kΩ, 12 pF + 12 pF) needs | MINI-1 Fig. 9-1 p51 | PASS |
| BOOT-18 | Is the power dissipated in Y1 (drive level) within its rating? | not measured; bound with a rail-to-rail swing: 0.43 µW at 3.31 V, 0.51–0.62 µW at 3.6 V | ≤ 0.5 µW for operation (Y1 is not destroyed up to 1.0 µW) | Epson FC-135R p2 | GAP — measure the swing at XTAL_32K_P with a ≤ 1 pF probe: ≤ 3.2 Vpp keeps it within 0.5 µW |
| BOOT-19 | TPL5010 interval, shortest | 453 s [429…479] | ≥ 420 s | R-LP-02; SNAS651A Eq. 3, p13, p6 | PASS |
| BOOT-20 | TPL5010 interval, longest | same | ≤ 480 s | same | PASS |
| BOOT-21 | Is DONE from U4 (IO4) high enough for U7? | ≥ 2.65 V: VOH = 0.8 × VDD (1.14 × the limit) | ≥ 2.32 V: U7 VIH = 0.7 × VDD | MINI-1 Table 6-3; TPL5010 (SNAS651A) p6 | PASS |
| BOOT-22 | DONE/WAKE duties; DONE floats while U4 is in reset | looked at | review | SNAS651A pp7-10 | PASS |
| BOOT-23 | Is U17's RESET held high at power-up? | 3.30 V: 3.31 V less 5 mV through R60 and the pull-up (1.43 × the limit) | ≥ 2.32 V: VIH(RESET) = 0.7 × VCCI | TCA6408A (SCPS192E) pp5, 7 | PASS |
| BOOT-24 | EN_SW margin over U25 VIH(on), P6 an input | 0.91 V [0.80…1.02]: EN_SW 2.21 V against 1.30 V | ≥ 0 | SLVSBE9E Eq. 5 p12; SCPS192E Table 8-8 p26 | PASS |
| BOOT-25 | U17 port states after POR | looked at | review | SCPS192E pp25-26 | PASS |
| BOOT-26 | VDD_SW at 90 % before U4 leaves reset | VDD_SW reaches 90 % 418 ms before U4 leaves reset | ≥ 0 | CHANGES-v3 §2; R-V3-52 | PASS |
| BOOT-27 | Power-on order, two cases | looked at | review | SLUSBV9D Fig. 15 p19; SLUSEG4C p21 | PASS |
| BOOT-28 | Back-powering list | looked at | review | netlist; SLUSBV9D p6; SCDS381 p5 | PASS |
| BOOT-29 | No supervisor (slow fall) | looked at (N-4) | review | HDG printed p7 / PDF p10 | PASS |
| BOOT-30 | How much capacitance does the module add on the crystal pins? It sets Y1's frequency offset at 25 °C | not documented; assumed 2.70 pF per pin, which gives −3.9 ppm; the assumed spread gives −22.4 to +18.3 ppm (xtal_numbers.txt) | offset within ±20 ppm, Y1's own tolerance (the BLE budget of BOOT-14 already includes this spread) | ESP32-C5-MINI-1 module (v1.4) Table 6-3 p32; R-V3-36 | GAP — on the first board, measure the 32 kHz frequency against the 48 MHz crystal (rtc_clk_cal) |

### Answers to the six checks

1. **EN.** R31 100K to +3.3V, C33 500 pF, and U7's open-drain RSTn on the /EN node (τ 50 µs).
   - +3.3V reaches 2.8 V at 0.51 ms (0.46–0.64 ms over the sweep); the ramp to 99 % takes 0.2 ms.
   - U7 holds EN low for t_Rext + tRSTn, so EN is released at 420.5 ms. Its 10–90 % rise after release is 110 µs.
   - R31/C33 alone (Espressif recommends 10K/1 µF, MINI-1 p52 and HDG printed p7) would release EN only 24–42 µs after 2.8 V, short of the 50 µs tSTBL (N-1).
2. **Strapping pins.**
   - SPI boot needs only GPIO28 = 1, held by R36 10K and the internal pull-up.
   - GPIO27 = 1 (R60 and the internal pull-up), so SW2 selects USB download.
   - GPIO26 = 1 and does not count; GPIO25 floats (SDIO edge only).
   - MTMS/MTDI read 1, or 0 if U4 restarts while VDD_SW is off. Neither affects boot. (Review C-05: with VDD_SW off the bus sits near 2.28 V, not 0.6 V, which is under U4's 2.48 V VIH; still no boot effect.)
   - GPIO7 = 1 (pull-up on the memory module) and is ignored with the default eFuses.
   - VDD_SW is on at every power-up, so "VDD_SW off at boot" only happens when U4 restarts while GO firmware holds it off.
   - **IO15:** R39 plus SPICS1's pull-up (chip datasheet only) give 3.28 V, against the SSD1680's 2.65 V VIH. The display's clock (GPIO23) is not a flash pin and stays undriven until GO firmware sets it. BOOT-12 is still unresolved.
3. **Y1.**
   - Field solve: 1.33 pF (P) and 1.32 pF (N) to ground, 0.0025 pF between them.
   - Module side per pin: 2.0 pF CIN (MINI-1 Table 6-3, typ, generic pin) + 0.55 pF module route (assumed) + 0.15 pF part bodies (assumed). Lumped stray 2.0 pF.
   - **CL = 6.11 pF** against 6 pF: 5.96–6.26 pF on design tolerances, 5.51–6.71 pF with the module spreads.
   - Pullability 33.6 ppm/pF, calculated from C1 and C0 (the datasheet gives none).
   - Offset at 25 °C: −3.9 ppm. This file uses the BOOT-13 value throughout: it takes the field-solve capacitance as 1.33/1.32 pF, the value the grid study converges to (fd_grid_study.txt); xtal_numbers.txt uses the 0.025 mm grid's 1.318/1.311 pF and prints −3.8 ppm, and its other offsets below run about 0.1 ppm higher for the same reason. If the part is really 7, 9 or 12.5 pF: +27, +69 or +113 ppm.
   - ESR 50 kΩ against 70 kΩ. The gain needed is 0.445 of what Espressif's reference circuit needs.
4. **U7.**
   - Interval with R25 51K 1 %: 453 s by Eq. 3; 443–464 s over the resistor; 429–479 s with the oscillator limits.
   - RSTn VOL 0.30 V against VIL_nRST 0.80 V; 34 µA flows through R31 while low.
   - WAKE is not connected. DONE: VOH 0.8·VDD against VIH 0.7·VDD.
   - At power-up U7 holds RSTn low for about 0.42 s.
5. **U17.**
   - RESET is held high by R60 and GPIO27's pull-up, so only U17's own POR resets it at power-up.
   - The ramp (153–340 µs) is inside its POR range of 0.1–2000 ms. After POR every port is an input.
   - **EN_SW does not keep VDD_SW off.** With P6 an input it sits at 2.10 V or more, against VIH(on) 1.30 V, so VDD_SW reaches 90 % about 2 ms after +3.3V, as R-V3-52 intends.
6. **Sequencing.** See the two tables below.

**Power-on order** (times counted from U8's enable)

| Step | Cell put in | USB, no cell |
|---|---|---|
| Source | BQ27742 POR in UVP state (DSG off), then NORMAL (SLUSBV9D Fig. 15 p19) → Pack+ | VBUS → REGN after 220 ms, plus a 30 ms poor-source test (SLUSEG4C 8.3.3 p21) |
| SYS | BATFET on (SLUSEG4C 8.3.2 p21) | buck to VSYSMIN (≥ 3.52 V, p9) |
| VDD_BAK | with Pack+ | follows the charger's BAT pin (not computed) |
| +3.3V | 2.8 V at 0.51 ms | same, about 250 ms later |
| VDD_SW 90 % | 2.5 ms | shifted the same |
| EN released | 420.5 ms | about 0.67 s after plug-in |
| +5V (CN1) | off until GO firmware enables OTG | on when PMID_GD goes high, before +3.3V |
| U3 gauge | powered | unpowered |

**Back-powering**

| Part | Input | When | Verdict |
|---|---|---|---|
| U10, U12, U13, U16, CN3 | SDA, SCL via 4.7K | ~2 ms at every power-up; whenever VDD_SW is held off | ≤ 0.6 mA per line; VDD_SW rises about 0.2 V. The persistent case is a known unresolved point (CHANGES-v3 §6) |
| U18 | RXD1 via R74 | VDD_SW off | known (CHANGES-v3 §6); not at power-up |
| U3 | SDA, SCL | USB with no cell | rated 5.5 V with no supply (SLUSBV9D p6) |
| U15 S side | PM_SDA, PM_SCL | +5V before +3.3V | power-off isolation, ≤ 10 µA (SCDS381 p5) |
| U18 | V_BCKP | before VCC | intended |

## 3. Findings

All notes: nothing on the board has to change. N-2, N-3, N-5 and N-6 are GO firmware (ESP32) to-dos, collected in the bottom line.

| ID | Pin / row | Evidence | What it does to the board | Sev | Fix |
|---|---|---|---|---|---|
| N-1 | BOOT-01, /EN | RC alone gives 24–42 µs < 50 µs tSTBL; with U7 the margin is 420 ms | Nothing while U7 is fitted. Without U7, some power-ups could fail to boot | note | Keep U7 fitted. Do not enlarge C33: U7's RSTn is tested with 50 pF |
| N-2 | BOOT-14 | Tuning-fork turnover: −196 ppm at −40 °C, −169 ppm at +85 °C; worst total −242 ppm | Inside 500 ppm. If GO firmware declares a tighter BLE sleep-clock accuracy, BLE links may drop at low temperature | note | GO firmware (ESP32): declare ≥ 250 ppm, or recalibrate the slow clock often |
| N-3 | U17 P0, P7 | Unconnected inputs after POR; ΔICCP up to 80 µA (SCPS192E p7) | Up to 80 µA more sleep current until GO firmware writes U17, and again after each EXP_RST | note | GO firmware (ESP32): make P0 and P7 outputs, low. A free U17 pin (P0 or P7) is also wanted for S12 EN (load-switch finding F1) or GNSS PRRSTX (review R-02, GNSS backup supply and reset pin) |
| N-4 | BOOT-29 | No 3.0 V supervisor (HDG printed p7) | After a brown-out, U4 relies on its internal brown-out logic; a hang lasts 7.2–8 min until U7 fires | note | none |
| N-5 | BOOT-19/20 | 429–479 s; R-LP-02 says "roughly 7–8 min" | A unit at the 429 s end reboots if DONE comes later than that; feeding DONE at ≤ 7 min is safe on every unit | note | GO firmware (ESP32): feed at ≤ 429 s − 20 ms |
| N-6 | U17 P2, ePaper RES | Input after POR and after EXP_RST; no pull on the board or in the SSD1680 | The display reset floats until GO firmware sets P2. Known for EXP_RST (R-V3-52); the same happens at every power-up | note | GO firmware (ESP32): set P2 as an output and reset the display at boot |
| N-7 | IO8 BUZZ | No pull at or after reset (chip DS only); no base pull-down on Q4 | Q4's base floats for about 0.4 s; a click is unlikely | note | none needed (a 100K pull-down would remove the doubt) |

**Drive-level bound (BOOT-18).** DL = ESR·(π·f·Ctot·Vpp)²/2, with ESR 50 kΩ and Ctot 12.2–13.4 pF:
- rail-to-rail swing at 3.31 V: 0.43 µW
- rail-to-rail swing at 3.6 V: 0.51–0.62 µW
- 1 Vpp swing: 0.04 µW
- the 0.5 µW limit is reached at 3.24 Vpp

## 4. Against earlier results

| Earlier | Then | Now | Why |
|---|---|---|---|
| electrical-2026-11-25, crystal "not computed" | 6.1–7.1 pF, "runs slow" | 6.11 pF, −3.9 ppm | the routed copper now exists: 1.33 pF per pin from the field solve |
| part.md / R-V3-36 | lumped stray 2–3 pF assumed | 2.0 pF | the low end of the assumption |
| kicad-happy | CL 7.1 pF; R31/C33 treated as a filter | 6.11 pF; R31/C33 a reset network whose timing U7 sets | the tool assumes a stray and treats any RC as a filter |
| R-V3-52 | EN_SW ≥ 2.31 V | ≥ 2.10 V (VDD 3.21 V, plus 0.1 µA assumed for U25's ON/OFF) | worst-case inputs; margin still 0.80 V |
| R-LP-02 | 7–8 min | 429–479 s | SNAS651A Eq. 3 with the resistor and oscillator limits |

## 5. Not settled

| Question | What settles it |
|---|---|
| SPICS1 during boot (BOOT-12) | Scope ePaper CS and SCLK from power-up on the first board |
| Oscillator amplitude (BOOT-18) | ≤ 1 pF probe at XTAL_32K_P; ≤ 3.2 Vpp keeps DL within limit |
| Module-side capacitance (BOOT-30) | Measure f32k against the 48 MHz crystal (rtc_clk_cal). Within about ±25 ppm means a 6 pF part; +27, +69 or +113 ppm points at a 7, 9 or 12.5 pF part |
| U8 soft-start slope and the effective +3.3V capacitance | Scope +3.3V at cell insertion; only BOOT-06/07's margin depends on it |
| U7's POR level | Scope +3.3V and EN; the sweep shows a clean boot for any level up to 1.8 V |
| C33's discharge into RSTn (1.65 nC) | not needed unless C33 is enlarged |
| BLE sleep-clock accuracy setting | GO firmware (ESP32) setting (N-2) |

The ee-review reviewer subagent was not dispatched for this area. The cross-area reviewer later checked this area: see `../review/summary.md`. It checked N-1 to N-7 and agrees (its section 2, last row).

## 6. Re-run

From the repository root, working on a copy of `PCB/airgradient-go-main/`. `S=design/airgradient-go-main/simulation/boot-clocks`.

```
$KPY $S/board_dump.py /tmp/go/airgradient-go-main.kicad_pcb /tmp/board.json
$KPY $S/xtal_geom.py /tmp/board.json 119.5,116.5,128.0,126.5 $S/xtal_geom.json
python3 $S/xtal_cap_fd.py $S/xtal_geom.json $S/xtal_cap.json --dxy 0.025 --validate --png $S/xtal_potential.png
python3 $S/xtal_numbers.py > $S/xtal_numbers.txt
python3 ~/.claude/skills/ee-review/scripts/assert_check.py $S/boot-clocks.json --blocks design/airgradient-go-main/blocks
(cd $S && python3 sweep_en_ramp.py /tmp/bc-sweep --ngspice /opt/homebrew/bin/ngspice > sweep_en_ramp.txt)
(cd $S && python3 plot_en_ramp.py /tmp/bc-plot --ngspice /opt/homebrew/bin/ngspice)
```

Re-made from the snapshot, `xtal_geom.json` is identical to the one in the folder.

*Written by the `boot-clocks` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![ESP32 EN ramp at power-up.](boot_en_ramp.png)

*ESP32 EN ramp at power-up.*

![Field solve of the 32.768 kHz crystal's stray capacitance.](xtal_potential.png)

*Field solve of the 32.768 kHz crystal's stray capacitance.*

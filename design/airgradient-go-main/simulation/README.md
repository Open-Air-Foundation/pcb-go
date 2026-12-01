# Simulations of the GO main board, revision 3.1

Every electrical simulation of the main board in one place: the checks that were open risks, and the ones run on earlier boards, done again on the routed 3.1 copper.

- **Design:** branch `v3-fixed-parts`, commit `35a7ebf`, board file sha1 `8c3e6696`, root schematic sha1 `1039b1a5`.
- **Date:** 2026-11-30.
- **Method:** ee-review, stages 2 and 3 (`~/.claude/skills/ee-review/`).
  - Each check is an assertion. Its limit comes from outside the design (a datasheet page, a standard clause or a requirement ID); its result comes from the design: simulated or calculated, not measured on a board.
  - `assert_check.py` evaluates each calculation at every tolerance corner and runs the ngspice benches.
- **How it was done:**
  - one agent per area, eight in parallel, all on the same read-only snapshot of the commit;
  - datasheets only from `documents/` and `design/parts/`, nothing downloaded;
  - then an independent reviewer went through all eight ([`review/summary.md`](review/summary.md));
  - the datasheet lines behind the reviewer's main corrections were opened once more and confirmed.

## Bottom line (after the review)

- **Decide before fab, one item:** the switched rail VDD_SW cannot really be switched off. Either isolate the I2C bus from the switched parts, or GO firmware never switches the rail off ([§1](#1-decide-before-fab-the-switched-rail-cannot-be-switched-off-review-r-01), review R-01).
- **Decide, hardware ([§2](#2-hardware-findings-fix)):** the GNSS backup supply sits below its main supply (review R-02); one protection item kept in the internal report (review R-03); board heat while charging (review R-04); a Vf bin for the green and blue LEDs (cosmetic); I2C rise time against the 300 ns the gauge and touch IC list (a bench test first).
- **Set in GO firmware or gauge data flash ([§3](#3-firmware-and-data-flash-settings-review-r-05)):** charger temperature window, gauge over- and under-voltage settings, OTG minimum, charger input limit, accelerometer start-up register, GPIO drive strengths, expander pins, watchdog feed, sleep pulls.
- **Measure on the first boards ([§4](#4-measure-on-the-first-boards-model-driven-results-gap-until-measured)):** ten items, the rail-off test first.
- **Fine:** the 3.3 V rail (set point, droop, loop stability), boot timing and the 32.768 kHz crystal, SPI and USB signals once the drive strengths are set, and the logic levels between ICs.
- **Count after the review:** of the 67 FAIL rows, 19 drop out: 8 withdrawn (wrong limit), 7 now GAP until measured (assumed models), 4 for a jumper setup that is not built. The 48 that stand come from R-01 (10 rows), the five hardware items of §2 (11 rows), the settings of §3 (14 rows), and 13 notes: accepted, already known, the same as on the produced v2, waiting for a bench measurement, or for parts not fitted. GAP rows: 37.

**Terms used in these files**
- **Row (assertion):** one check, with a limit taken from a datasheet, a standard or a requirement. PASS = inside the limit; FAIL = outside; GAP = could not be judged (no datasheet, or an assumed model); PENDING = not run.
- **Result:** simulated or calculated from the design, not measured on a board. "Measured" is used only for bench data.
- **Severity of a finding:** stop = a requirement cannot be met, decide before fab; fix = fails at a corner or under a condition, fix before fab or check on the bench; note = inside the limit with thin margin, or accepted.
- **Corner:** every tolerance pushed the bad way at the same time.
- **Cut-off (hardware UVP):** the lowest cell voltage before the gauge-protector U3 opens the battery path in hardware, about 2.44 V (2.34 V if Prot OV Config is 0x00). Before it, the gauge's own UV setting (default 2.80 V) and GO firmware's ship mode (below 2.9 V) act.
- **IDs:** R-V3-nn and R-LP-nn are rows of `design/requirements.md`. R-01 to R-13 (findings), C-01 to C-14 (contradictions) and REV-nn (checks) are the reviewer's, in `review/summary.md`. PDN-07, LSW-11 and the like are rows of an area's table; F1, N1 are an area's findings. Where F1 and F2 mean parts they are fuses, written "fuse F1 (USB input)" and "fuse F2 (battery)".

## Areas

| Folder | What it covers | PASS | FAIL | GAP | Area's findings (stop / fix / note) | After the review: FAIL / GAP |
|---|---|---|---|---|---|---|
| [`pdn-3v3/`](pdn-3v3/summary.md) | +3.3V from U8 (TPS63802): set point, Wi-Fi TX + S12 + buzzer at the lowest cell, impedance at U4, U9 2.8 V, DC power path and copper heat | 23 | 1 | 2 | 0 / 1 / 5 | 0 / 2 |
| [`load-switch/`](load-switch/summary.md) | U25 (TPS27081A) and VDD_SW: rise, inrush, jumpers JP1–JP8, what the rail does while switched off | 22 | 16 | 5 | 0 / 5 / 8 | 9 / 6 |
| [`usb-input/`](usb-input/summary.md) | USB-C to the charger U5 (BQ25628): hot-plug, ESD, CC, input limit, TS thresholds, fuse F1, switch node, PMID → Q1 → SPS30 | 21 | 15 | 3 | 0 / 4 / 10 | 11 / 6 |
| [`battery/`](battery/summary.md) | Cell side: insertion and re-insertion, reversed cell, Q6, gauge-protector U3 (BQ27742) thresholds, U19, the system at a low cell | 33 | 10 | 1 | 0 / 4 / 7 | 10 / 1 |
| [`si-fast/`](si-fast/summary.md) | SPI to the display and the memory module, USB D±, crosstalk, return paths | 35 | 9 | 0 | 0 / 2 / 7 | 7 / 0 |
| [`buses-levels/`](buses-levels/summary.md) | I2C rise time and levels (VDD_SW on and off), UART0, interrupt lines, IC-to-IC levels, sleep paths | 58 | 8 | 8 | 0 / 4 / 8 | 6 / 10 |
| [`boot-clocks/`](boot-clocks/summary.md) | EN timing, strapping pins, IO15, 32.768 kHz crystal, TPL5010 watchdog, U17 reset, power-on order | 27 | 0 | 3 | 0 / 0 / 7 | 0 / 3 |
| [`analog-discretes/`](analog-discretes/summary.md) | Buzzer driver, LED headroom, small FETs, junction and board temperatures, CO read-out (not fitted) | 31 | 8 | 8 | 0 / 5 / 6 | 5 / 9 |
| **Total** | | **250** | **67** | **30** | **0 / 25 / 58** | **48 / 37** |
| [`review/`](review/summary.md) | Cross-area review: sources, contradictions, missing checks, plus 22 assertions of its own (`review.json`) | 14 | 2 | 6 | 1 / 6 / 6 (R-01 to R-13) | — |

Also here: [`auto-sweep/`](auto-sweep/summary.md), kicad-happy's automatic subcircuit sweep (50 subcircuits, run with tolerances and with parasitics). Each result is matched to an area or shown not to apply.

**How the review changes the area tallies.** The area files are kept as the agents left them; the review's verdicts are listed here and in `review/summary.md`.
- **8 FAILs rest on a wrong limit and are withdrawn:** LSW-11, SIF-19, SIF-21, USB-10, LSW-23, ANA-BZ-06, ANA-LED-03, PDN-07. The replacement rows REV-02, REV-03 and REV-05 pass.
- **7 FAILs rest on assumed models and stand as GAP until measured:** LSW-02, ANA-BZ-02, USB-33/34/35, BUS-73/74.
- **4 FAILs are for a jumper configuration that is not built:** LSW-19, 34, 36, 37.

PENDING is 0 everywhere.

## What to act on (after the review)

### 1. Decide before fab: the switched rail cannot be switched off (review R-01)

VDD_SW, switched by U25, feeds the SGP41 (U10), SHT4x (U12), SPL07 (U13), S12 (U16), the GNSS receiver's supply (U18) and CN3 through JP1–JP6. With U25 off, the I2C pull-ups (R26/R30, on +3.3V) and U0TXD through R74 feed these parts through their pins.
- **The rail floats** at 1.45–2.72 V.
- **The bus drops below threshold.** It idles at 2.0–2.6 V, under U4's VIH of 2.48 V. So the LP core cannot reach U17 to switch the rail back on, which was the reason for R-V3-52 (EN_SW moved to U17 P6). The HP core can still recover through EXP_RST.
- **Pins over their limits:** the SHT4x pins sit 0.46–0.64 V above its VDD, against 0.3 V allowed.
- **The S12 may miss its power-on reset**, and the GNSS starts and stops.
- **Sleep current goes up:** 0.39 mA with the rail off (about 9 mAh a day), against the 68 µA (about 1.6 mAh a day) the parts draw if the rail is simply left on.

At the same loads the two areas' benches agree within 30 mV (load-switch §4b). The 2.0–2.6 V band comes from the GNSS receiver starting and stopping on the back-fed rail. The board works if GO firmware never switches VDD_SW off.

**Options:**
1. Isolate the bus from the switched parts (a second TMUX121 with EN on EN_SW), add a discharge path on VDD_SW, and take U0TXD low or make it an input before switching off.
2. Declare that GO firmware never switches VDD_SW off, and drop the LP-core reason. Cost: the 68 µA sleep saving (about 0.6 Ah a year of the 2600 mAh cell), and firmware can no longer power-cycle the switched sensors to recover one.

### 2. Hardware findings (`fix`)

| Source | Problem | Proposed action |
|---|---|---|
| review R-02, load-switch F5 | GNSS backup supply VDD_BAK (U9, 2.8 V) is below its main supply (3.21–3.46 V). TAU1113 PDF p22: backup "greater than or equal to" the main voltage. PRRSTX (pin 9) is not connected, though p22 asks for it to be held more than 10 ms after both supplies. Effect: not stated by the datasheet; possibly lost backup data, so slow fixes after each power-up, and firmware cannot reset the receiver | Ask Allystar what the rule protects. If it binds, the simple fix is AVDD_BAK tied to the GNSS main supply, which the datasheet note allows (backup is then lost while the rail is off). A separate backup source would have to stay at or above the main supply at every corner, up to 3.46 V (the review's "≥ 3.31 V" is too low at the high corner). Route PRRSTX to a free U17 pin, P0 or P7 (load-switch F1 also wants one, for S12 EN) |
| review R-03, battery F8 | Protection item, kept in the internal report, not in this public repository | Decide (details in the internal report) |
| review R-04, analog-discretes F4 | A 2 A charge warms the board 14–23 K. At 45 °C ambient the SGP41 is past its absolute operating range (−20 to +55 °C), not only its recommended 50 °C. The S12 is past its accuracy range. Effect: gas and CO2 readings out of spec while charging in a warm room | Measure in the closed enclosure. Then a charging-ambient limit, or a thermal fold-back of the charge current |
| analog-discretes F1 | Green/blue LEDs of the highest Vf bin have no headroom at the LP5036 outputs; typical LEDs are fine (R-08: LED-03 withdrawn) | A Vf bin for green/blue, or LED anodes on a rail ≥ 3.7 V. Cosmetic: colour shifts on some units |
| buses-levels F1, review R-13 | I2C rise time up to 720 ns. BQ27742 and CAP1203 allow 300 ns at any clock (their only tables); the I2C standard (UM10204) allows 1000 ns at 100 kHz. Effect if it binds: gauge and touch reads that fail now and then, more when cold. The produced v2 runs 10K pull-ups with the same two ICs | Bench gate: scope at U3 and CN2, read through a cold soak. If reads fail, put the gauge and charger on their own segment |

### 3. Firmware and data-flash settings (review R-05)

The review asks for a "firmware and data-flash requirements" table in `requirements.md`, one row per setting, each citing the assertion that depends on it. On default settings the unit:
- charges up to 60 °C;
- lets the cell reach 4.39–4.45 V if VREG is ever set wrong;
- draws 143 µA more in standby;
- can brown out near empty if the UV threshold is lowered.

| Setting | Why (assertion) |
|---|---|
| Charger `TS_TH4_TH5_TH6=000b`, `TS_ISET_WARM=00b` | Reset values charge at full current up to 58–62 °C; the cell allows 0–45 °C (USB-24/25) |
| Gauge Prot OV Config 0x00, OV Prot Threshold ≤ 4.25 V | Defaults 4.45 / 4.39 V suit a 4.35 V cell (BAT-20/21). The lowest hardware setting still leaves 25–55 mV over 4.25 V: owner's call. **0x00 also lowers the hardware cut-off from 2.44 V to 2.34 V** (battery F2), where U8 would be asked for 1.86 times its capability (pdn-3v3 sweep). Safe only with the UV setting in the next row |
| Gauge Shutdown V set; UV Prot Threshold ≥ 2.80 V (its default, BQ27742 technical reference SLUUAX0C p60) | Default Shutdown V 0 drains the cell below 2.50 V (BAT-23). The UV threshold keeps U8 inside its capability (PDN-07, REV-03). GO firmware also requests ship mode below 2.9 V (`firmware-core-go` `products/go/main/go_power.h:427`), so the cell normally stops before either: keep both, they are what makes PDN-07 unreachable |
| Charger `VBAT_OTG_MIN=1` | Otherwise the SPS30's 5 V fails at a 3.0 V cell (BAT-43/44). With it, the SPS30 (PM sensor) stays on down to a 2.3–2.5 V cell. At the hardware cut-off U8 is then asked for 100.1 % of its typical capability (review REV-03 re-run with the SPS30 on; 94.0 % with it off, as below). Pair it with the UV threshold above |
| Charger IINDPM | The charger's VBUS over-current trip is 108 % of IINDPM (BQ25628, SLUSEG4C p11). Lowering IINDPM to 500 mA (usb-input F3) or 2.2 A (F4) lowers the threshold that Q1's switch-on and TX bursts must stay under. **Re-run `pmid_usb.cir` and do the bench test R-V3-19 asks for before choosing** (review R-06): Q1 switching on and Wi-Fi TX bursts while charging must not trip the charger; each trip restarts the SPS30 |
| LIS2DH12 CTRL_REG0 = 0x90 | The SA0 pull-up fights the ground strap: 143 µA until written (BUS-68) |
| ESP32 GPIO drive strength: IO15 (ePaper CS) and IO26 (ePaper D/C) at 10 mA; IO23 (SPI clock) and IO25 (MOSI) stay at the default 20 mA; IO7 (NAND CS) needs no setting | Display CS and D/C overshoot at the panel (SIF-11 to 16, now a note). At 10 mA the IO23 clock edge slows to 5.64 ns, past the NAND's 5 ns (SIF-25). IO7's limit went with the withdrawn SIF-19/21 |
| I2C at ≤ 90 kHz | SCL high time 3.97 µs against 4.0 µs at 100 kHz; depends on the C5 master's timing, not on file (BUS-73/74, GAP) |
| U17 P0 and P7 as outputs, low | Left as inputs they float and draw up to 80 µA extra (boot-clocks N-3). If one of them gets PRRSTX or S12 EN (§2), that pin is driven instead |
| U17 P2 as output and a display reset at boot | The ePaper reset floats after every power-up and every EXP_RST until firmware sets P2 (boot-clocks N-6) |
| Feed the TPL5010 watchdog (DONE) at ≤ 429 s | The slowest unit resets the board at 429 s (boot-clocks N-5) |
| Declare BLE sleep-clock accuracy ≥ 250 ppm | The 32.768 kHz crystal reaches −242 ppm in the cold; a tighter declared figure can drop BLE links (boot-clocks N-2) |
| No pull-down on IO27 in sleep | It would hold EXP_RST at 1.02 V, right at U17's reset threshold (load-switch N4) |
| No pull on IO9 while VDD_SW is off | About 20–70 µA would flow into the unpowered S12's pin 6 (load-switch N5, buses-levels N8) |

### 4. Measure on the first boards (model-driven results, GAP until measured)

| What | Why |
|---|---|
| VDD_SW, SDA, SCL and the +3.3V current with the rail off, U0TXD high and low; does the S12 answer after an off-on cycle? | The rail-off decision (§1, review R-01) |
| PMID, +5V, VBUS and PMID_GD when Q1 switches on, **on a v2 board first** | usb-input F1 (USB-33/34/35): assumed Q1 and boost loop, circuit unchanged from v2, which is in production |
| U3 SRN–VSS while inserting a cell, cold and within 2 s of removal | battery F1 (BAT-03, 5.99 V in an unclamped model; the same model also takes v2, which works in the field, above 5.5 V on cold insertion in most runs). Do not change TI's C5/C10 topology on model evidence alone |
| Q4 VCE while buzzing at 3.21 V, or the SS8050-G datasheet | analog-discretes F2 (assumed hFE). R23 1K → 330R is cheap either way |
| VDD_SW rise time | load-switch N1: the U25 model is outside its fit (R-09) |
| Display CS/D-C at FPC1 at each drive setting | si-fast F1 |
| f32k against the 48 MHz crystal (rtc_clk_cal) | The crystal's load capacitance inside the module is not known (BOOT-30) |
| Board temperatures in the closed enclosure during a 2 A charge | Heat while charging (§2, review R-04); also whether fuses F1 and F2 stay under their hold current when warm (REV-16) |
| CAP1203 supply at CN2 during a TX dip | The touch IC needs VDD ≥ 3.0 V; about 3.11 V is expected (review R-12) |
| GNSS antenna S11 | Power planes were moved back from the antenna in 3.1 (R-V3-62) |

### Withdrawn or downgraded by the review

| Area finding | Now | Reason (page confirmed) |
|---|---|---|
| pdn-3v3 F1 (PDN-07) | note | The corner had the SPS30 on, below the OTG exit, and UVP at the wrong sense point. Corrected: 0.940 (REV-03). Unreachable with the gauge's default UV of 2.80 V and GO firmware's 2.9 V ship mode |
| si-fast F2 (SIF-19/21) | withdrawn | W25N p60 VIOT −2.0 to VCC+2.0 V for < 20 ns; the overshoot lasts 0.39 ns |
| si-fast F1 | note | The model leaves out the panel's series resistance; 10 mA drive is free anyway |
| load-switch LSW-11 | withdrawn | TPS27081A p5 has an 85 mΩ row at VGS −2.5 V (REV-02 passes) |
| load-switch LSW-23 | withdrawn | S12 VBB + 0.3 V is a recommended condition; its absolute limit is ±15 mA |
| usb-input USB-10 | withdrawn | A TVS clamp compared with a supply rating; USB-11 (residual current) is the real check and passes |
| usb-input F4 | note | Fuse F1 reaches its hold current only at peaks; sustained 77–86 % of it |
| analog-discretes ANA-BZ-06 | withdrawn | HYG-8503A's 120 mA is a max current consumption at rated voltage, not a peak; the average is 92–122 mA. The 0.25 A peak is in pdn-3v3's transient and passes there |
| analog-discretes ANA-LED-03 | withdrawn | VSAT 0.35 V is specified at 20 mA; at 7.35 mA the knee is lower. LED-02 (max-Vf bin) still fails |
| buses-levels F4 | note | Depends on the C5 master's timing |

## Datasheets and documents the work needed and `documents/` does not hold

These leave GAP rows:
- **Discretes:** SS8050-G, PMEG3005EL, ZVN4106F, SI1308EDL, SiA445EDJ.
- **Fuse:** BSMD1206L (hold above 60 °C, trip curve).
- **Inductors and resistors:** XGL4020-471 (L2 Isat), L1, L3, R32, R8 (C2988648, TCR).
- **Sensors and analog:** SPL07-003, LMP91002 (SNIS163B).
- **ESP32-C5 TRM:** drive strengths, I2C master timing.
- **Standards:** USB 2.0 and Type-C, UM10204, IEC 61000-4-2 (quoted by clause; the review found one USB 2.0 quote that must be wrong, C-13).

Questions for makers:
- **Allystar (TAU1113):** what the AVDD_BAK ≥ VDD rule protects, whether PRRSTX is required, pin injection ratings.
- **Senseair (S12):** EEPA level and polarity, COMSEL pull-up value.
- **TI:** ILIM RC filter above 2 A with a 1 µH coil.

## Earlier simulations and where they went

They ran on older boards and live outside the repository, under `Reports/`.

| Earlier | Now |
|---|---|
| `GO-v3-layout-2026-11-04/power-path-2026-11-06/droop_3v3.py`, `droop.py` | `pdn-3v3/` (`pdn_tx.cir`; old script re-run in `droop_3v3_2026-11-06.*`) |
| `GO-v3-new-layout-2026-11-21/power-path-2026-11-24/` (pp_*), `electrical-2026-11-25/` power part | `pdn-3v3/` (`pp_*.py`, `run.sh`) |
| `parts_budget.py` (2026-11-24, 2026-11-25) | `analog-discretes/parts_budget.py`, `pdn-3v3/parts_budget.py` |
| `GO-v3-new-layout-2026-11-21/sw-node-2026-11-23/` | `usb-input/sw_check.py` |
| `GO-v3-layout-2026-11-04/spi-sim-2026-11-06/`, `xtalk.py`, `refplane.py`, `signals_all.py`, `check-2026-11-26-*/ref_plane2.py`, `sig_calc.py` (SPI, USB) | `si-fast/` |
| `retsim.py`, `retsim2.py`, `heat.py` | not ported: SCLK no longer crosses the BAT- split they modelled |
| `power-path-2026-11-06/sim_rf.py` | not ported: it needs a flex common-mode model |
| `electrical-2026-11-25/sig_calc.py` (I2C) | `buses-levels/` |
| `GO-v3-layout-2026-11-04/eco-2026-11-10/sim/afe_sim.py` | `analog-discretes/afe_sim.py` |
| `design/airgradient-go-memory/assertions/` benches | run read-only on a copy by `si-fast/`: 24 PASS, 1 WARN, 4 GAP. With the 3.1 numbers MEM-14 to MEM-20 pass |

## Re-running

Each area's `summary.md` ends with its own commands. In short, from the repository root:

```
S=~/.claude/skills/ee-review/scripts
for a in pdn-3v3 load-switch usb-input battery si-fast buses-levels boot-clocks analog-discretes review; do
  (cd design/airgradient-go-main/simulation/$a && python3 $S/assert_check.py $a.json --blocks ../../blocks --timeout 600)
done
```

This checks the recorded values and runs the benches.

To redo the copper-derived values on a changed board, follow each area's own steps first:
1. export the netlist;
2. copy the project;
3. dump the board;
4. run the area's scripts.

Work on a copy of `PCB/airgradient-go-main/`; never refill zones in the project folder.

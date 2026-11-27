# MEMORY block: review before drawing

Reviewer, 2026-11-23. Block MEMORY of `airgradient-go-memory` (U1 W25N512GVEIG, C1, C2, R1–R3, J1). Branch `v3-fixed-parts` at aaef590; the module's files are untracked, and the main board was read from the working copy (its netlist exported to a scratch folder). The block is not drawn: no `blocks/memory.json`.

Read: `requirements.md`, both `part.md` and `pins.csv`, `connections/memory.csv`, `assertions/memory.json` and `board.json`, the NAND datasheet Rev C (`documents/peripherals/Winbond_W25N512GV_nand-flash_RevC.pdf`, PDF pages), the ESP32-C5-MINI-1 datasheet v1.4, the ESP32-C5 chip datasheet v1.5 (for what the module datasheet leaves out, labelled), the TPS63802 datasheet SLVSEU9D, `design/requirements.md` (R-V3-03, 09, 10, 12, 13, 40), `CHANGES-v3.md`, the land footprint and symbol in `libraries/airgradient-go-memory/`, TF1's footprint in `libraries/easyeda2kicad/`.

Added to `memory.json`: MEM-12 to MEM-30 and the named values they use (each cited in its row); `done` signed on MEM-07, 08, 09, 13, 25, 26, 27. Benches: `memory_spi_edge.cir` (CLK and DI edge at the NAND pin) and `memory_cs_powerup.cir` (/CS against VCC during the +3.3V ramp). No component value and no intent row changed.

## 1. Findings, most severe first

| ID | Assertion or pin | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F1 | MEM-28; J1 pins 2, 3, 5, 7 | Main board netlist: TF1.2 DAT3 → R53 22R **DNP** → `/SD_CS` = U17 P6 (expander); TF1.3 CMD → R52 **DNP** → `/NAND MOSI`; TF1.5 CLK → R51 **DNP** → `/NAND SCLK`; TF1.7 DAT0 → R50 **DNP** → `/NAND MISO`. R-04 and §7 want /CS on IO7 (`/NAND CS`); CHANGES-v3.md line 71: "CS is on IO7 (direct), so the NAND and SD drivers need no expander call". | On the main board as it is, the module gets +3.3V and GND and no signal: the JEDEC ID read of §9 returns nothing and the GO has no storage. If R53 is fitted as drawn, /CS hangs on the expander: the firmware's native-GPIO chip select (R-V3-03, AGFW-867) no longer selects the NAND, and with JP7 cut to `VDD_SW`, R1 feeds the unpowered U17 through P6, which R-V3-40 rules out. | fix (blocks bring-up; known as open question 4, here with the exact parts) | In the main-board ECO: join TF1 DAT3 to `/NAND CS` (IO7), not `/SD_CS`; fit R50–R53 (22R as drawn, or 0R; benches cover both, F6). |
| F2 | MEM-12 (new, open) | p60 §9.1: "Supply Voltage VCC –0.6 to +2.5 V"; §9.2: 2.7–3.6 V; rail up to 3.46 V (R-V3-13). The PDF's title metadata reads "W25N512GW Datasheet", the 1.8 V part. | If the printed rating held, every unit would run its NAND 0.96 V over the absolute maximum: wear-out that shows later as leakage or failed writes. Almost certainly a copy error, but nothing on file says so. | note (known: open question 5) | File a later Winbond W25N512GV datasheet or a Winbond statement in `documents/`, then sign MEM-12. |
| F3 | MEM-21 (new): FAIL | ICC1 50 µA max (p62, measured with /CS = VCC, so pin current is outside it) + ILI 2 µA through R1 + ILO 2 µA each through R2, R3 + U4 IIH 50 nA (module p32) = **56.05 µA** against R-03 **50 µA**. R-03's limit is ICC1 itself (its source is p62), so any path from the pull-ups breaks it: the requirement is a copy of the measured term. | Always-connected paths over the standby requirement: worst case 6 µA more per unit than R-03 states. Typical is about 10 µA (ICC1 typ). | note | No design change. Restate R-03 against the GO's battery-life budget, or as "≤ 56 µA worst case: ICC1 plus pin leakage". |
| F4 | MEM-05: limit from the wrong parameter | tVSL (p61) is "VCC (min) to /CS Low, 200 µs **min**": a wait for the host, not a bound on how fast /CS rises. "tVSL/10, house margin" has no page behind it. What decides tracking is the RC lag against the rail's ramp. | None today: the replacement bench passes. Where it would fail (a rail that rises in under about 12 µs), /CS reads low during power-up, and noise on CLK and DI can be taken as a command before tVSL. | note | Use MEM-19 (bench): /CS stays 0.27 V over VIH from VCC(min) through tVSL at the fastest ramp of +3.3V (21 µs: 73.2 µF × 0.5 × 3.31 V / 5.75 A, TPS63802 p6). The margin reaches 0 at a ramp of about 12 µs, which would need under 21 µF of effective capacitance on +3.3V. Drop MEM-05 or give it this source. |
| F5 | MEM-10: "rated 30 pF" | p63 lists CL 30 pF under §9.5 "AC Measurement Conditions": it is the load at which tCLQV 7 ns (p64) is specified, not a rating. | None: 15 pF keeps tCLQV valid. The limit that matters is read timing, which no row checked. | note | Reword MEM-10 as "load within the condition of tCLQV". Read timing added as MEM-18: highest SCK 55 MHz against 10 MHz (R-V3-09), without U4's GPIO-matrix input delay (not on file). |
| F6 | MEM-17: thin margin | Bench case s: 10–90 % edge 3.70 ns against 5 ns (p63 input rise and fall, the condition of the p64–65 timings). Variants (scratch, not in the file): trace 80 mm and module 3 pF 4.05 ns; plus a 3 ns source edge 4.47 ns. The 22R at TF1 and the ePaper branch on the same pad slow it. | Above 5 ns the datasheet timings are outside their test condition. At 10 MHz the read path keeps a wide margin (MEM-18), so no symptom is expected; it matters if SCK goes up. | note | After routing, set TD_MB, C_MOD and C_EXT from the copper and run again (simulation.md §3). If the ECO fits 0R for R51/R52: 0R at TF1 with 80 mm gives 0.19 V overshoot, within the 0.4 V limit. |
| F7 | MEM-14/15, series resistors | Variant: R64/R66 **and** R51/R52 all 0 Ω, 80 mm, 0.5 ns edge, 16.5 Ω driver: +2.07 V overshoot and −2.07 V undershoot at the NAND pin, against VIO VCC+0.4 / −0.6 V and VIOT ±2.0 V for < 20 ns (p60). With R64/R66 at 33 Ω the baseline shows none. R-V3-10 and R-V3-12 plan to "fit 0 Ω if the edge is slow enough". | Over-stress at every clock edge if both resistors become 0 Ω: damage that shows weeks later as leakage or a dead input. | note | Keep R64 and R66 at 33 Ω for the TF1 path. Run `memory_spi_edge.cir` again before any 0 Ω decision on the prototype (write 0.001 for 0 Ω: ngspice stalls on a 0 Ω resistor). |
| F8 | MEM-29 (new, open); U1 pins 5, 6 | Chip datasheet v1.5 Table 2-1 p19–20: GPIO23 and GPIO25 "IE", no pull, at and after reset (module datasheet gives no reset state). Main board: no pull on `/SCLK`, `/MOSI`, `/NAND SCLK`, `/NAND MOSI`. ICC1 (p62) is specified at "VIN = GND or VCC". | While U4 is in reset, and in deep sleep unless firmware holds the pins, CLK and DI float. On some units a mid-rail input draws more than ICC1: standby over budget, shorter battery life. The same holds for U1 on the main board today. | note | Firmware holds IO23 and IO25 at a level in sleep (GPIO hold), or a pull-down goes on the main board. User's decision. |
| F9 | BRD-06 source | `Reports/GO-v3-new-layout-2026-11-21/power-path-2026-11-21/pp_run.py` line 38: `("U1", "8"): (0.040, ...)`. The ECO removes U1. | After the ECO the solver loses the NAND's 40 mA, so the +3.3V voltage-drop check reads 40 mA light. | note | In the ECO, move that load to `("TF1", "4")`. |
| F10 | MEM-22; U4 IO7 strap | Module p19 §4.4: GPIO7 "does not have any internal pull resistors and the strapping value must be controlled by the external circuit that cannot be in a high impedance state"; p20 Table 4-7: ignored while EFUSE_JTAG_SEL_ENABLE = 0. With the module fitted, R1 holds IO7 0.60 V over VIH (MEM-22). The ECO takes R3 off the main board. | With a microSD socket on the land instead (R-05 keeps it a drop-in), IO7 floats through reset. No effect while the eFuse is at its default; it would pick the JTAG source at random if anyone burns EFUSE_JTAG_SEL_ENABLE. | note | The ECO keeps a pull-up on `/NAND CS` on the main board (R3 or R55), or records the choice. |
| F11 | U1 pin 9, part.md "Exposed pad … 68" | The exposed-pad note is printed under §11.1, the **6 × 5** package (p68). p69, the 8 × 6 package (code E, the one fitted), has no note (page checked as an image). | None expected: the same pad size D2 × E2 on both pages. The tie to GND rests on an inference. | note | part.md: cite "p68, §11.1 (6 × 5 package), same pad as §11.2 p69". |
| F12 | AG-TF-LAND-CASTELLATED part.md | Line 3: "pins 10 and 11 taken off". The library symbol `TF_LAND_CASTELLATED` has pins 2–7 and 9–12, so 1 and 8 were taken off, which matches R-05 and `pins.csv`. | None: the text is wrong, not the symbol. | note | Correct the text to "pins 1 and 8". |
| F13 | ESP32 levels (BRD-02 to 05) | Module Table 6-3 p32 is "3.3 V, 25 °C" and note 2: "VOH and VOL are measured using high-impedance load". It is applied over 3.21–3.46 V and the full temperature range. | Margins at temperature extremes are not covered by any document on file. BRD-02, 03, 05 keep 0.32–0.69 V, so only BRD-04 (already accepted) is close. | note | None; record it beside BRD-04. |
| F14 | Estimates under several rows | C_EXT 15 pF, TD_MB 0.27 ns (40 mm), C_MOD 1 pF are estimates for a main-board layout that does not exist yet (stripped at aaef590). MEM-05, 10, 14–19 depend on them. The benches run at VDD's nominal 3.335 V, not R-02's 3.31 V (25 mV). | — | note | Re-run after routing with values from the copper. |
| F15 | W25N512GVEIG part.md | Says 73 pages; the PDF and `documents/README.md` have 74. | — | note | Correct the page count. |

BRD-04 (NAND VOH 2.4 V at −400 µA against ESP32 VIH 0.75 VDD) fails by 7–195 mV and was accepted by Tanapat (open question 6). It is not reported again. If the ECO fits R57 (10K to +3.3V on DAT0), it helps the high level, and DO sinks 0.16 of its VOL test current at the low level (MEM-23).

## 2. Sources opened

| Row | Page opened | Result |
|---|---|---|
| MEM-01, BRD-01 | NAND p60 §9.2; `design/requirements.md` R-V3-13 | 2.7–3.6 V and 3.21–3.46 V confirmed. VDD "3.335 3.75 %" spans 3.2099–3.4601 V. |
| MEM-02 | NAND p62 | ILI ±2 µA and VIH VCC × 0.7 confirmed. No temperature condition on these rows; footnote 1 covers only CIN and COUT. |
| MEM-03, 04 | NAND p62, p11 | ILO ±2 µA (I/O pins: /WP is IO2, /HOLD is IO3, p8) confirmed; §4.3 and §4.4 quotes confirmed. |
| MEM-05 | NAND p11, p61, p62 | Values right; the limit uses the wrong parameter (F4). CIN 6 pF is max at VIN 0 V, 25 °C, 3.0 V, sample-tested. |
| MEM-06 | — | LCSC ratings not on file (section 5). 16 V and 25 V against 3.46 V leaves no doubt in the arithmetic. |
| MEM-07, 27 | NAND, all pages searched for "capacitor", "decoupl", "bypass" | No requirement. Main board C15 0.1 µF and C19 1 µF confirmed in the netlist. |
| MEM-08 | NAND p8, p11, p68, p69 | Confirmed, with F11. |
| MEM-10 | NAND p63 | Measurement condition, not a rating (F5). |
| MEM-11 | R-05, `memory.csv`, land and TF1 footprints | Intent matches R-05 pin by pin (section 3). The row's own source is net_diff after drawing, so it stays open. |
| BRD-02 to 05 | Module p32 Table 6-3; NAND p62 | Numbers confirmed; condition note F13. |
| BRD-06 | `pp_run.py` line 38 | 0.040 A ≥ 35 mA (ICC3–5 max, p62) confirmed; F9. |
| R-V3-09 / 10 / 12 | `design/requirements.md` | 10 MHz NAND SCLK; R_drv 16.5 Ω (40 mA at 2.64 V, module p32) and 20 mA default (chip datasheet p20 note 3); Z0 58 Ω; 78.7 mm ePaper run; 10 pF ePaper load (estimates there). |
| TPS63802 | SLVSEU9D p6 (Tramp 224 µs typ; peak current limit 5.75 A max), p11 §9.3.5 | Used for T_RAMP_33. |

## 3. Pin by pin

U1, W25N512GVEIG (`pins.csv`, p8, p11, p60, p62, p68):

| Pin | Name | Net | Datasheet row | Level and absolute maximum | Pull, open state | Verdict |
|---|---|---|---|---|---|---|
| 1 | /CS | NAND_CS → J1.2 | I; must track VCC at power-up and power-down; pull-up "can be used" (p11, p15) | Driven by U4 on the same rail: ≤ VCC < VCC + 0.4 V (MEM-13) | R1 100K up; IO7 floats in reset, so R1 holds it (MEM-02, 19, 22) | OK. Reaches IO7 only after the ECO (F1). |
| 2 | DO (IO1) | NAND_DO → J1.7 | I/O; high-Z while /CS high (p11) | Output on own VCC; drives into R50/R67 and IO24 | Floats when deselected; nothing requires a level | OK. VOH: BRD-04 accepted. |
| 3 | /WP (IO2) | NAND_WP | I/O; with WP-E = 1 a low level makes the device read-only (p11) | Only R2 on it: VCC | R2 100K up (MEM-03) | OK. |
| 4 | GND | GND | ground | — | — | OK. |
| 5 | DI (IO0) | NAND_DI → J1.3 | I/O | U4 IO25 on the same rail; edges MEM-14 to 17 | No pull; floats in U4 reset (F8) | OK, F8. |
| 6 | CLK | NAND_CLK → J1.5 | I; slew ≥ 0.1 V/ns (p64) | U4 IO23 on the same rail; edges MEM-14 to 17 | No pull; floats in U4 reset (F8) | OK, F8. |
| 7 | /HOLD (IO3) | NAND_HOLD | I/O; "must be driven high by the host, or an external pull-up resistor must be placed" (p11) | Only R3 on it: VCC | R3 100K up (MEM-04) | OK. |
| 8 | VCC | +3.3V → J1.4 | 2.7–3.6 V (p60) | 3.21–3.46 V (MEM-01); absolute maximum printed 2.5 V (F2) | C1 0.1 µF, C2 1 µF | OK in range; F2 open. |
| 9 | EP | GND | "left floating or connected to the device ground", no exposed vias under it (p68) | — | — | OK, F11. |

J1, castellated land, against R-05, TF1's footprint and the main board's TF1 nets:

| J1 pad | R-05 | Module net | Position against TF1 (mm) | Main-board net today | Verdict |
|---|---|---|---|---|---|
| 1 DAT2 | not connected, no half-hole | — | none | R54 10K DNP only | OK. |
| 2 CD/DAT3 | /CS | NAND_CS | (2.10, 1.55) = TF1 | via R53 DNP to `/SD_CS` (U17 P6) | Map OK; main board F1. |
| 3 CMD | DI | NAND_DI | (1.00, 1.55) = TF1 | via R52 DNP to `/NAND MOSI` | Map OK; R52 F1. |
| 4 VDD | VCC | +3.3V | (−0.10, 1.55) = TF1 | +3.3V | OK. |
| 5 CLK | CLK | NAND_CLK | (−1.20, 1.55) = TF1 | via R51 DNP to `/NAND SCLK` | Map OK; R51 F1. |
| 6 VSS | GND | GND | (−2.30, 1.55) = TF1 | GND | OK. |
| 7 DAT0 | DO | NAND_DO | (−3.40, 1.55) = TF1 | via R50 DNP to `/NAND MISO` | Map OK; R50 F1. |
| 8 DAT1 | not connected, no half-hole | — | none | R58 10K DNP only | OK. |
| 9, 12 | GND | GND | (∓6.88, −4.15) = TF1 | GND | OK. |
| 10, 11 | GND | GND | (−6.88, +4.15), (+6.88, +4.15); TF1 pad 11 is at +6.87 | GND | OK (10 µm). |

Passives: C1 and C2 from +3.3V to GND; R1–R3 from +3.3V to NAND_CS, NAND_WP, NAND_HOLD. They match R-12 and the main board's C15, C19, R3, R2, R14 in value; the order codes differ (basic parts, noted in `memory.json`).

The microSD SPI map is right: card DI is CMD (host MOSI, to NAND DI), card DO is DAT0 (to NAND DO), CS is DAT3.

## 4. checks.md coverage

| Class and row | Covered by |
|---|---|
| Every part: pin voltage at upper rail vs absolute maximum | MEM-13 (DC, same rail), MEM-14/15 (edges), MEM-12 (VCC itself, open) |
| Every part: hot-plug overshoot | MEM-25 (not hot-plugged) |
| Every part: supply in recommended range | MEM-01 |
| Every part: must-not-float pins | MEM-08, MEM-29 (CLK and DI) |
| Every part: dissipation and junction | MEM-24 (open: Rev C gives only TA −40 to +85 °C, no θJA; the GO's ambient range is not on file) |
| Every part: always-connected paths vs standby | MEM-21 (FAIL, F3), MEM-09 |
| Capacitors: voltage rating | MEM-06 |
| Capacitors: effective capacitance at DC bias | MEM-27 (no minimum asked) |
| Capacitors: ripple current | not applicable: no switching rail on the module |
| Digital link: VOH/VIH, VOL/VIL | BRD-02 to BRD-05 (board.json) |
| Digital link: driver high ≤ receiver absolute maximum, also unpowered | MEM-13 |
| Digital link: load current on the driver pin | MEM-23 (DO into the optional 10K); U4 into R1: 3.46 V / 99 kΩ = 35 µA, far under its 28 mA |
| Digital link: strapping pins through reset | MEM-22 (GPIO7), F10 |
| Digital link: reset and enable timing | MEM-19, MEM-20 (bench), MEM-30 (host waits tVSL and tPUW, open) |
| Connectors and protection: ESD on reachable pins | MEM-26 |
| Connectors: reverse polarity, fuse | not applicable: no user-pluggable supply, rail fed by the main board |
| part.md "required external parts": /CS pull-up, decoupling, /WP and /HOLD high | R1 (MEM-02), C1/C2 (MEM-07), R2/R3 (MEM-03, 04) |
| part.md "must not float": /HOLD (p11), /CS tracks VCC (p11) | MEM-04, MEM-19 |

I2C, USB, regulators, battery, analog, crystals and RF have no part in this block.

## 5. What I could not check

- **MEM-06's ratings and the DC-bias curves** of C1525, C52923 and C25741: LCSC listings and capacitor datasheets are not on file, and this review sent nothing outside. The 50 % DC-bias loss behind T_RAMP_33 is assumed for the same reason.
- **VCC absolute maximum (MEM-12):** needs a Winbond document for the 3 V part that is later than Rev C.
- **VWI**, the write-inhibit threshold: Rev C names it (§6.2 p15) but prints no number (Figure 33a p61 has none). MEM-20 therefore uses VCC(min) as its limit.
- **U4's SPI input timing** through the GPIO matrix (IO23/24/25 are not FSPI IO_MUX pins, chip datasheet v1.5 Table 2-3 p23): it is in the ESP32-C5 Technical Reference Manual, which is not on file. MEM-18 leaves it out.
- **U4 pad state in deep sleep** for IO7, IO23, IO25 (MEM-09 caveat, MEM-29): it is in the Technical Reference Manual and ESP-IDF, not in the datasheets on file.
- **U4's boot time** to the first NAND access (MEM-30): firmware.
- **The firmware's SPI clock:** 10 MHz is taken from R-V3-09's text. The firmware is not in this repository.
- **The GO's ambient range** (MEM-24): SPEC-SHEET lists it as not yet given.
- **Trace lengths and capacitance** of the main board (C_EXT, TD_MB, TD_EPD, C_MOD): the board was stripped for a new layout. Re-run after routing.
- **The NAND's output impedance** (no IBIS model on file): the DO return edge is not simulated. MEM-18 uses tCLQV at 30 pF.
- **net_diff of the drawn block** against `memory.csv` (MEM-11): after drawing.

## 6. Last assert_check.py output

`python3 ~/.claude/skills/ee-review/scripts/assert_check.py design/airgradient-go-memory/assertions/memory.json` (source column left out here):

```
  FAIL    MEM-21  calc   Module standby current, with pin leakage through R1-R3        56.05 µA                       ≤ 50 µA
  GAP     MEM-11  review Signals reach TF1's pads as R-05 maps them                    —                              look, then record 'done'
  GAP     MEM-12  review VCC at the rail maximum under the absolute maximum supply r…  —                              look, then record 'done'
  GAP     MEM-24  review Ambient at the NAND inside its operating range                —                              look, then record 'done'
  GAP     MEM-28  review Main board joins TF1 DAT3, CMD, CLK, DAT0 to /NAND CS (IO7)…  —                              look, then record 'done'
  GAP     MEM-29  review CLK and DI at a defined level while U4 is in reset or asleep  —                              look, then record 'done'
  GAP     MEM-30  review Host waits tVSL after VCC(min) before /CS low, and tPUW bef…  —                              look, then record 'done'
  PASS    MEM-01  calc   VCC inside 2.7-3.6 V at both ends of +3.3V                    3.335 V [3.21 V … 3.46 V]      2.7 V … 3.6 V
  PASS    MEM-02  calc   /CS high through R1 against input leakage                     800.5 mV [761 mV … 840 mV]     ≥ 0 V
  PASS    MEM-03  calc   /WP high through R2 against I/O leakage                       800.5 mV [761 mV … 840 mV]     ≥ 0 V
  PASS    MEM-04  calc   /HOLD high through R3 against I/O leakage                     800.5 mV [761 mV … 840 mV]     ≥ 0 V
  PASS    MEM-05  calc   /CS follows VCC at power-up: R1 time constant                 2.1 µs [2.079 µs … 2.121 µs]   ≤ 20 µs
  PASS    MEM-06  calc   Decoupling capacitors rated above the rail maximum            12.66 V [12.54 V … 12.79 V]    ≥ 0 V
  PASS    MEM-07  review Decoupling at VCC: 0.1 uF at pin 8 and 1 uF                   done                           looked at
  PASS    MEM-08  review No pin that must not float is left floating                   done                           looked at
  PASS    MEM-09  review No pull-up rests against a low line in sleep                  done                           looked at
  PASS    MEM-10  calc   DO load within the rated 30 pF                                15 pF                          ≤ 30 pF
  PASS    MEM-13  review No signal pin driven above VCC + 0.4 V at DC, also with the…  done                           looked at
  PASS    MEM-14  sim    CLK and DI overshoot at the NAND pin under VCC + 0.4 V        -0.07061 pV                    ≤ 400 mV
  PASS    MEM-15  sim    CLK and DI undershoot at the NAND pin above -0.6 V            -1.31e-05 pV                   ≥ -600 mV
  PASS    MEM-16  sim    CLK slew at the NAND pin at least 0.1 V/ns                    721.7 MV/s                     ≥ 100 MV/s
  PASS    MEM-17  sim    CLK and DI 10-90 % edge within the 5 ns the AC timings assu…  3.697 ns                       ≤ 5 ns
  PASS    MEM-18  calc   Read path fits half an SPI period: highest SCK it allows      55.43 MHz                      ≥ 10 MHz
  PASS    MEM-19  sim    /CS reads high from VCC(min) through tVSL while +3.3V ramps   271.8 mV                       ≥ 0 V
  PASS    MEM-20  sim    VCC at which /CS first reads high during the ramp             1.79 V                         ≤ 2.7 V
  PASS    MEM-22  calc   U4 strap GPIO7 reads a defined high through reset via R1      628.8 mV [595.4 mV … 662.1 mV] ≥ 0 V
  PASS    MEM-23  calc   DO sinks the main board's optional 10K DAT0 pull-up within …  158.8 m [152.9 m … 164.8 m]    ≤ 1
  PASS    MEM-25  review No hot-plugged pin on the module                              done                           looked at
  PASS    MEM-26  review Externally reachable pins: none after soldering               done                           looked at
  PASS    MEM-27  review Effective capacitance at DC bias meets the IC's minimum       done                           looked at
TOTAL 30 assertions: 1 FAIL, 0 WARN, 6 GAP, 0 PENDING, 23 PASS
```

MEM-14 and MEM-15 read about zero: with 33 Ω at U4 and 22 Ω at TF1 the edge neither overshoots nor undershoots. The variants behind F6 and F7 were run in a scratch copy with changed values and are not in the file.

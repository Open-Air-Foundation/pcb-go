# kicad-happy subcircuit sweep, GO main 3.1

The automatic part of ee-review stage 2 and 3: kicad-happy 1.3.0 finds RC/LC filters, dividers, decoupling banks, crystals and the like in the drawn schematic and simulates each one alone. It runs once with 100 Monte Carlo samples (uniform tolerances) and once with the routed copper's parasitics.

Design: branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, root schematic sha1 `1039b1a5`.

## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

Run again on the working tree with the GNSS-only load switch (board sha1 `842d8600`, root schematic sha1 `abdac7e8`; D9, R79, R80, U27, C91 added, U9 3.3 V, S12_EN to U17 P7). `sim-sch-mc.json` and `sim-routed.json` are now that run.

- **Same result:** 50 subcircuits, 47 pass, 2 warnings, 0 fail, 1 skipped, in both runs (Monte Carlo and routed parasitics), as on 8c3e6696.
- **What changed:** the VDD_GPS decoupling bank is now C65 + C91 (C91 is U27's 0.1 uF) and passes; the gauge's sense filter is matched as C10 with R6/R9 instead of C5 with R6/R9, the same circuit read in another order, and passes.
- **Still not applying:** the two warnings are the GNSS antenna match (L4, L5, C86), as before.
- The new UART parts (D9 with R79, U27) and R80 are not subcircuits this sweep knows. They are covered by the load-switch and buses-levels areas.

## Bottom line

- **Decide or set:** nothing. The sweep found no problem that the eight areas do not already carry.
- **Its two warnings** are the GNSS antenna match (L4, L5, C86) read as a power-path filter. They do not apply.
- **Measure:** the GNSS antenna S11 on a 3.1 board (it was measured on a 3.0 board).
- **Results** are simulated, not measured on a board.

| Run | File | Result |
|---|---|---|
| Schematic, 100 Monte Carlo samples | `sim-sch-mc.json` | 50 subcircuits: 47 pass, 2 warn, 0 fail, 1 skip |
| With routed parasitics | `sim-routed.json` | 50 subcircuits: 47 pass, 2 warn, 0 fail, 1 skip |

The tool does not know what a circuit is for. It reads every resistor next to a capacitor as a filter, applies default tolerances, assumes a generic stray, and includes not-fitted parts. So each result was matched to an assertion in one of the eight areas, or found not to apply. The table below is that triage. The machine paths of the tool's temporary benches were removed from both JSON files.

## Triage

| Subcircuit | Tool's verdict | What it really is | Covered by |
|---|---|---|---|
| L4/C86, L5/C86 "LC filter" | warn: Q 116 at 202 MHz, "risk of ringing in power path" | The GNSS antenna's T match (L4, L5 6.2 nH, C86 100 pF) at 1575 MHz, not a power filter. The warning does not apply | `rf_matching` L4/L5/C86 passes. S11 measured on a 3.0 board (R-V3-62); still to measure on 3.1 |
| R29/C38 "RC filter" | skip: −3 dB not measurable | R29 100K is U8's PG pull-up; C38 22 µF is U8's input capacitor on the same node. Not a filter | needs none |
| R10/C8 | pass (3.4 Hz) | PMID_GD pull-up to REGN and REGN's capacitor. Not a filter | usb-input (summary §1) |
| R76/C89 | pass (16 Hz) | U25's gate network; it sets the turn-off delay (20 ms) and, with R77, the rise time | load-switch LSW-01 to 03, N7 |
| R31/C33 | pass (3.2 kHz) | U4's EN reset network; U7's RSTn sets the real timing (420 ms) | boot-clocks BOOT-01, N-1 |
| R36/C34 | pass | IO28 strap pull-up; C34 is not fitted | boot-clocks BOOT-08 |
| R27/C31, R28/C32 | pass (7.2 MHz) | USB series resistors with C31/C32 1 nF, both not fitted. Fitted at 1 nF they would stop USB | si-fast F7, usb-input F14 |
| R5/C7, R12/C7, R5/C10, R12/C73, R6/C5, R9/C5, R6/C9, R9/C13, R13/C16, R68/C73 | pass | The gauge's sense, supply and pack filters per TI's layout (BQ27742, SLUSBV9D 8.2.3) | battery (BAT-01 to 04: C5/C10 cause the re-insertion overshoot, battery finding F1) |
| R71/C80, R72/R73 | pass | CO read-out, not fitted. The tool takes the R72/R73 divider at 3.3 V (0.66 V) with 5 % parts; it sits on VDD_BAK with 1 % parts, 2.8 V (0.56 V) on 8c3e6696 and 3.3 V (0.66 V) since U9 became TPS7A0233P | analog-discretes ANA-CO-*, N6 |
| R18/R19 divider | pass (2.81 V) | The charger's TS network; the tool leaves out the NTC | usb-input USB-23 to 27 |
| R22/R24 divider and feedback | pass (VFB 0.499 V) | U8's output set point | pdn-3v3 PDN-01, PDN-02 |
| Y1 crystal | pass (CL 7.1 pF) | With a generic 3 pF stray and ±10 % capacitors. The field solve of the routed copper gives 6.11 pF | boot-clocks BOOT-13 to 17, BOOT-30 |
| Q2, Q4, Q5, Q7 | pass | Generic transistor models; they prove nothing about the real parts | analog-discretes ANA-BZ-*, ANA-SW-* (GAP: datasheets not on file) |
| D7, D8 | pass | USB ESD diodes | usb-input USB-09 to 12 |
| Decoupling banks (16) | pass | Includes not-fitted C42 and C71. The VDD_SW row sees C90 alone because the jumpers split the net: the bank behind them is 14.4 µF | pdn-3v3 PDN-10, 11, 14; load-switch (inrush table) |
| Inrush C21, C71, C42, C36 | pass | Includes not-fitted C42 and C71 | pdn-3v3, load-switch |

No result here adds a finding that the eight areas do not already carry.

## Re-run

From the repository root, on a copy of `PCB/airgradient-go-main/`. `KH` is kicad-happy's skills folder, version 1.3.0:

```
python3 $KH/kicad/scripts/analyze_schematic.py airgradient-go-main.kicad_sch --output sch-analysis.json
python3 $KH/kicad/scripts/analyze_pcb.py airgradient-go-main.kicad_pcb --full --output pcb-analysis.json
python3 $KH/spice/scripts/extract_parasitics.py pcb-analysis.json --output parasitics.json
python3 $KH/spice/scripts/simulate_subcircuits.py sch-analysis.json --monte-carlo 100 --mc-distribution uniform --output sim-sch-mc.json
python3 $KH/spice/scripts/simulate_subcircuits.py sch-analysis.json --parasitics parasitics.json --output sim-routed.json
```

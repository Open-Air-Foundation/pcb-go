# si-fast: fast signals and their return paths, GO main 3.1

AirGradient GO main 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, board sha1 `8c3e6696`, six layers JLC06081H-2116. Area: SPI (SCLK, MOSI, MISO, both chip selects, ePaper D/C) to FPC1 and to the memory module U26; USB D+/D-; crosstalk; return paths. Result from `assert_check.py`: **44 assertions, 35 PASS, 9 FAIL, 0 GAP, 0 PENDING.**


## Re-run 2026-12-01 on board 842d8600 (GNSS-only load switch)

**Status:** every new route passes; nothing to decide. **Corrected by the review:** SIF-57's 0.5 mm rule comes from a low-confidence source and should not count as a FAIL (R-19).

Board sha1 `842d8600`, root schematic sha1 `abdac7e8`. Rows 44 → 57: 47 PASS, 10 FAIL, 0 GAP (new rows SIF-45 to SIF-57). After the earlier review 8 FAIL rows stand: F1 (6 rows), F3 (1 row) and the new SIF-57 note. New files: `rerun1201_si.py` (measures the new copper and writes the four crosstalk benches) with `rerun1201_si.txt` and `rerun1201_si.json`; `rerun1201_fill.py` (copies the numbers into `si-fast.json`); benches `xt_s12en_weak.cir`, `xt_s12en_drv.cir`, `xt_uart_tx.cir`, `xt_uart_rx.cir`. `refplane.py` and `xtalk.py` were re-run on the new board dump.

- **Decide:** nothing.
- **GO firmware:** nothing new. F1 (IO15 and IO26 at 10 mA) and F6 (IO23 and IO25 at 20 mA) still apply.
- **Measure (optional):** GNSS C/N0 with NMEA streaming at 115200 baud against UART idle (SIF-55). No difference is expected.
- **Fine:**
  - S12_EN return path, and crosstalk onto it: 51 mV against a 793 mV margin while R44 holds it, 31 mV against 992 mV while P7 drives it low.
  - TX↔RX crosstalk with U27 driving: 117 mV at D9's cathode against 1.09 V, and 14 mV at U0RXD against 0.83 V.
  - The new vias and stubs under U18: nearest GND via ≤ 2.71 mm, no run off the GND plane; U18 pad 1 is now 1.17 mm from its GND via (was 1.27 mm).
  - The changed copper is ≥ 13.9 mm from AE1, outside its 2.0 mm clear area.
- **Old rows:** SIF-01 to SIF-44 stand. `refplane.py` and `xtalk.py` give identical numbers on the new board: SIF-34 to 37 (0 tracks, 0 mm, 4.16 mm, 1.93 mm), SIF-32/33 (260 mV, 16 mV). Two small differences: ePaper MOSI now crosses 0.7 mm more of via antipad (the S12_EN via at (121.0, 101.3) is 0.49 mm away), and xtalk lists a new 6 mV entry, ePaper MOSI onto S12_EN. The SPI and USB copper is unchanged. MCU_TX and MCU_RX keep 66.4 mm and 73.2 mm of identical segments; only their U18 ends changed (MCU_TX 4.6 → 6.8 mm, MCU_RX 3.4 → 2.9 mm). The old entries ePaper MOSI → MCU_TX (23 mV) and → MCU_RX (6 mV) still stand; MCU_RX is now held harder by U27. TX↔RX coupling was never computed before; it is now SIF-49/50.

| ID | Claim | Result vs limit (source) | Status |
|---|---|---|---|
| SIF-45 | S12_EN run off its GND plane (64.3 mm long, 0.15 mm wide: B 46.6 mm, In3 13.7 mm, F 4.0 mm) | 0 mm vs 0 mm (HS-20) | PASS |
| SIF-46 | S12_EN vias: GND via nearby | 3.82 mm vs ≤ 5.08 mm (HS-21) | PASS |
| SIF-47 | Crosstalk onto S12_EN while R44 holds it (U0TXD 40 mV + ePaper MOSI 8 mV + EXP_INT 3 mV) | 51 mV / 793 mV = 0.065 ≤ 1 (PSP15871 §4.3 p6, VIH 0.7 VBB) | PASS |
| SIF-48 | Same while P7 drives EN low | 31 mV / 992 mV = 0.031 ≤ 1 (VIL 0.3 VBB) | PASS |
| SIF-49 | U27 edge on MCU_RX onto MCU_TX, seen at D9's cathode (43 of 72.7 mm side by side, 0.10 mm gap) | 117 mV / 1.09 V = 0.107 ≤ 1 (Tuya Table 7 p16, VIH 0.67 VDD); 95–248 mV over the U27 edge/drive sweep | PASS |
| SIF-50 | U0TXD (through R74) onto MCU_RX, seen at U0RXD | 14 mV / 0.83 V = 0.016 ≤ 1 (MINI-1 Table 6-3 p32) | PASS |
| SIF-51 | New vias under U18: GND via nearby | 2.71 mm (MCU_RX via) vs ≤ 5.08 mm | PASS |
| SIF-52 | New stubs under U18 (27.6 mm): run off the GND plane | 0 mm vs 0 mm | PASS |
| SIF-53 | U18 pad 1 GND via moved | 1.25 mm of 0.3 mm track (was 1.35 mm); the via is shared with U27 pad 3 | PASS |
| SIF-54 | Ground under the module | No GND pour on F.Cu under the module, in the old board and the new; In1 GND 92.9 → 91.8 %, In4 93.0 → 91.9 % (Tuya §8.3 note 4 p26) | PASS (not new) |
| SIF-55 | U27 edges against the GNSS band | Noise on MCU_RX at 1575 MHz −170 dBm/Hz (1 ns edge) to −156 dBm/Hz (instant step), at most 18 dB above kT; In1 and In4 GND lie between it and the RF copper, also at the crossing under the RF feed | PASS |
| SIF-56 | AE1 2.0 mm clear area | 13.9 mm vs ≥ 2.0 mm (R-V3-31) | PASS |
| SIF-57 | GND via beside the U27 and C91 ground pads | 1.08 mm vs ≤ 0.5 mm (GEN-02, low-confidence source) | FAIL |

| ID | Row | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F10 | SIF-57 | U27 pad 3 to via (140.9, 60.3): 1.08 mm; C91 pad 2: 0.91 mm; loop ≈ 1.5 nH of track plus 3.4 mm through the planes | Estimated ~70 mV bounce on U27's supply per edge; no logic effect at 115200 baud | note | A GND via beside each pad at the next layout touch |
| F11 | SIF-49 | 117 mV (95–248 mV) against 1.09 V | None; the result rests on assumed U27 data | note | Add the SN74AUP1G34 datasheet |

Assumed: U27 output resistance 70 Ω and edge 1 ns (swept 0.5–3 ns, 40–70 Ω); D9 Cj 2 pF. S12_EN aggressors modelled over their coupled stretch only and summed; BAT+_RS (20 mm at 0.125 mm), VDD_BAK and BAT− are quiet nets (BAT+_RS ripple estimated about 1.5 mV, not simulated). Seen in passing, old copper, not checked: TAU1113 §8.3 asks for VDD routing wider than 0.5 mm, the VDD_GPS feed to pin 8 is 0.3 mm; MCU_TX/MCU_RX run about 2 mm from AE1's body on B.Cu along the edge of the antenna's no-pour area (RF-05 asks for UART "as far as possible", with no sourced number).

Re-run: `$KPY dump_board.py <board> board.json`; `python3 rerun1201_si.py board.json . [old_board.json] && python3 rerun1201_fill.py si-fast.json rerun1201_si.json && python3 ~/.claude/skills/ee-review/scripts/assert_check.py si-fast.json --blocks ../../blocks --timeout 600 > assert_check.txt`.

## Bottom line (after the review)
- **Decide:** nothing that changes the board. Optional, schematic text only: give C31/C32 (USB line capacitors, not fitted) a value of a few pF or mark them do-not-fit, because fitted at the 1 nF the sheet gives them, USB fails to enumerate (finding F7).
- **Set in GO firmware or gauge data flash:** GO firmware (ESP32) only. Set the ESP32 GPIO drive strength of IO15 (ePaper CS) and IO26 (ePaper D/C) to 10 mA (GPIO_DRIVE_CAP_1), so their overshoot at the display stays inside the SSD1680's rating; it costs nothing (finding F1). Keep IO23 (SCLK, shared by the ePaper and the NAND) and IO25 (MOSI, shared) at the default 20 mA: at 10 mA the NAND clock edge slows to 5.64 ns, past the W25N's 5 ns (SIF-25, finding F6). IO7 (NAND /CS) needs no setting (finding F2 withdrawn). Gauge data flash: nothing.
- **Measure on the first boards:** ePaper CS and D/C with a scope at FPC1.12 and FPC1.11, at 10 mA and at the default 20 mA drive; this also settles the assumed display flex and SSD1680 input (finding F1, §5).
- **Changed by the review:** SIF-19, SIF-21 (finding F2): withdrawn — the W25N allows VCC + 2.0 V for < 20 ns; this overshoot lasts 0.39 ns (review R-08, FAILs that rest on a wrong limit).
- **Changed by the review:** SIF-11 to SIF-16 (finding F1): fix → note — the model leaves out the panel's series resistance; 10 mA drive costs nothing (review §2).
- **Fine:** SCLK and MOSI with their 33 Ω series resistors on both branches, display and NAND timing, MISO, crosstalk, return paths (no fast net leaves its GND reference), USB impedance, capacitance and uncoupled length (SIF-01 to 10, 17/18, 20, 22 to 39, 41 to 44).
- **Count after the review:** 7 FAIL rows stand (= 2 matters, both notes: the display overshoot of finding F1 in 6 rows, and the USB skew documentation point in 1 row), 0 GAP. The tally line above is from before the review (SIF-11 to 16, SIF-40).

## 1. What was simulated, on which model, and what it cannot tell

- **Copper.** `extract.py` reads the board dump (`dump_board.py`, using the saved zone fills). It follows each net pad to pad as a tree from the driver. Each piece of track records which copper lies on the layers above and below it, sampled every 0.1 mm. Samples inside a via antipad (0.6 mm) take the plane of the nearest sample on the same layer.
- **Line constants.** `fd2d.py` is a 2D finite-volume field solver run on the board file's stack-up:
  - F and B sit 0.1164 mm over In1 and In4, er 4.16.
  - In3 sits between In2 (0.2104 mm away, er 4.4) and In4 (0.13 mm away, er 4.6).
  - A 10 µm solder mask at er 3.8 is assumed on F and B.
  - Check: F 0.2 mm without mask gives 50.2 Ω, equal to Hammerstad-Jensen. Halving the grid moves the result by 0.3 %.
  - Values used: F/B 0.2 mm 48.6 Ω, 5.94 ps/mm; In3 0.2 mm 38.7 Ω (42.0 Ω where In2 has no copper above).
- **Benches.** `benches.py` builds an LC ladder per 0.5 mm section. Vias are 0.4 nH / 0.25 pF, 0402 resistors carry 0.4 nH, pads 0.15 pF.
  - The driver is an ideal ramp behind an output resistance, in four cases (the ESP32 GPIO drive strength):
    - **f**: 16.5 Ω, 0.5 ns. This is 40 mA, the only drive level in the module datasheet (v1.4 Table 6-3 p32).
    - **d**: 33 Ω, 1 ns. This is the default 20 mA, given only in the chip datasheet (v1.5 p20 note 3).
    - **w**: 66 Ω, 2 ns. 10 mA; the level is in the TRM, which is not on file, so it is assumed.
    - **s**: 33 Ω, 2 ns, used for timing.
  - The SSD1680 sits behind FPC1 and an assumed flex: 100 Ω, 30 mm, 5 pF input.
  - The W25N is modelled as the memory bench models it: C_MOD 1 pF, CIN 6 pF. U4 as a receiver is 2 pF.
  - Every input has clamp diodes (IS 1e-12, N 1.2, RS 5 Ω).
- **What the models cannot tell.**
  - The ESP32 pad is linear with an assumed edge; there is no IBIS model on file.
  - The display flex, the SSD1680's input capacitance and its clamps are assumed. The ITO on the glass would damp the peak, so the model gives a worse result than the real line there.
  - Lines are lossless and quasi-TEM. Coplanar copper on the same layer is ignored.
  - Crosstalk covers only the coupled stretch of each pair.
  - The return-path check is geometric and solves no plane currents.
  - The radiated estimate covers board loops only: no flex and no cable common mode.

## 2. Results

**Terms in this file**
- **Drive, 40 / 20 / 10 / 5 mA:** the ESP32 GPIO drive strength, set per pin by GO firmware; 20 mA is the default. Each level is modelled as an output resistance and an edge time (cases f, d, w, s in §1).
- **Overshoot "+95 mV", undershoot "−95 mV":** how far the signal's peak goes above the 3.3 V rail (3.31 V), or how far it dips below ground. Limits are written the same way: "+0.5 V" means 0.5 V above the rail.
- **Clamp diodes:** an input's protection diodes to its rail and to ground; overshoot past the limit drives current through them.
- **VIH / VIL:** the input level above which a pin reads high, and below which it reads low.
- **Ring-back margin:** after an edge, how far the ringing stays away from VIH/VIL; negative would mean a false second edge.
- **tSCLHIGH / tSCLLOW:** how long the SSD1680's SPI clock must stay high / low: ≥ 25 ns.
- **tSISU / tSIHLD:** how long data must be steady before (setup, ≥ 10 ns) and after (hold, ≥ 40 ns) the SSD1680's clock rises.
- **tCLQV:** the W25N's time from clock to valid data out, 7 ns max. **tCLH / tCLL:** W25N clock high / low time, ≥ 4 ns.
- **10-90 % edge, slew:** rise time from 10 % to 90 % of the rail, and the slope of the edge in V/ns.
- **TD_MB:** the main-board line delay that the memory module's own benches assumed (0.27 ns).
- **DO:** the W25N's data output, which is MISO on this board.
- **VIOT:** the W25N's limit for short overshoots: −2.0 V to VCC + 2.0 V for < 20 ns (p60).
- **Zdiff:** differential impedance of the USB pair. **Skew:** length difference between D+ and D−. **Uncoupled length:** where D+ and D− run apart.
- **Victim, aggressor:** in crosstalk, the line disturbed and the line that switches. A driven victim is held by its driver; a weak one only by a pull-up.
- **GND reference, return path:** the plane next to a fast line, which carries its return current; a gap in it makes the loop larger.
- **ITO / COG:** the panel's wiring on its glass; it adds series resistance that the model leaves out.
- **Layout rules:** HS-11 (house rule: USB pair skew ≤ 0.13 mm), HS-14 (GND via within 5.08 mm of each USB via), HS-20 (never route across a plane split), HS-21 (GND via within 5.08 mm of a signal via).
- **Requirements:** R-V3-09 (removed bridge; its text gives the SPI clocks), R-V3-10 (33 Ω series R on each SCLK branch), R-V3-11 (In1 is solid GND, no signal), R-V3-12 (33 Ω series R on MOSI and MISO).
- **Other IDs:** SIF-nn are this file's rows; MEM-nn are rows of the memory module's own check (`design/airgradient-go-memory/assertions/memory.json`); REV-05 is a row of the cross-area review (`../review/review.json`).

**Parts in this file**
- U4: ESP32-C5-MINI-1-N4 module, drives the SPI and USB lines. IO15 = ePaper CS, IO26 = ePaper D/C, IO7 = NAND /CS, IO23 = SCLK (to both ePaper and NAND), IO25 = MOSI (to both), IO24 = MISO. Documents: module datasheet v1.4, chip datasheet v1.5.
- U26: GO memory module, carrying the Winbond W25N512GV 512 Mbit SPI NAND (datasheet Rev C), soldered by its castellations.
- FPC1: 24-pin 0.5 mm FPC connector to the ePaper panel (Good Display GDEY0213B74), whose controller is the SSD1680 (datasheet Rev 0.14).
- R63, R64: 33 Ω series resistors on SCLK, ePaper and NAND branch. R65, R66: the same on MOSI. R67: 33 Ω on MISO.
- R39, R40: 100K pull-ups on ePaper CS and D/C. R37 (10K, D/C strap) and R3 (100K, NAND /CS): not fitted.
- USB1: USB-C connector GT-USB-7010ASV. R27, R28: 22 Ω series resistors in the two USB data lines.
- D7, D8: TPD1E05U06 ESD diodes on the USB lines (SLVSBO7O). C31, C32: USB line capacitors, not fitted (1nF/50V on the sheet).
- EXP_INT: interrupt line of the I/O expander U17, held high by R61 100K.

Result = simulated or calculated, not measured on a board.

| ID | Check | Result (sim/calc) | Limit | Source | Status |
|---|---|---|---|---|---|
| SIF-01/02 | ePaper SCLK at the SSD1680, 40 mA: peak above the rail / lowest below ground | +95 / −95 mV | ±0.5 V | SSD1680 Rev0.14 T10-1 p40 | PASS |
| SIF-03/04 | ePaper MOSI, 40 mA: peak above the rail / lowest below ground | +125 / −125 mV | ±0.5 V | same | PASS |
| SIF-05/06 | NAND SCLK at the W25N, 40 mA: above the rail / below ground | +0.8 / −0.8 mV | +0.4 / −0.6 V | W25N RevC p60 | PASS |
| SIF-07/08 | NAND MOSI at the W25N, 40 mA: above the rail / below ground | +1.5 / −1.4 mV | +0.4 / −0.6 V | same | PASS |
| SIF-09 | SCLK ring-back margin at SSD1680 | 251 mV | ≥ 0 | SSD1680 T11-1 p40 | PASS |
| SIF-10 | SCLK ring-back margin at W25N | 124 mV | ≥ 0 | W25N p62 | PASS |
| SIF-11 | How far above the 3.3 V rail does ePaper CS (U4 IO15) overshoot at the display controller (SSD1680), at the default 20 mA drive? | **+721 mV** above the rail | ≤ +0.5 V above the rail; past it the SSD1680's input protection runs beyond its rating | SSD1680 display controller (Rev 0.14) Table 10-1 p40 | **FAIL** — a note after the review (finding F1): the model leaves out the panel's series resistance; 10 mA drive costs nothing |
| SIF-12 | The same as SIF-11 at 40 mA drive | **+917 mV** above the rail | ≤ +0.5 V above the rail; as SIF-11 | SSD1680 display controller (Rev 0.14) Table 10-1 p40 | **FAIL** — a note after the review (finding F1), as SIF-11 |
| SIF-13 | How far below ground does ePaper CS (U4 IO15) ring at the SSD1680, at 20 mA? | **−721 mV** below ground | ≥ −0.5 V; past it the SSD1680's input protection runs beyond its rating | SSD1680 display controller (Rev 0.14) Table 10-1 p40 | **FAIL** — a note after the review (finding F1), as SIF-11 |
| SIF-14 | How far above the 3.3 V rail does ePaper D/C (U4 IO26) overshoot at the SSD1680, at the default 20 mA drive? | **+719 mV** above the rail | ≤ +0.5 V above the rail; as SIF-11 | SSD1680 display controller (Rev 0.14) Table 10-1 p40 | **FAIL** — a note after the review (finding F1), as SIF-11 |
| SIF-15 | The same as SIF-14 at 40 mA drive | **+916 mV** above the rail | ≤ +0.5 V above the rail; as SIF-11 | SSD1680 display controller (Rev 0.14) Table 10-1 p40 | **FAIL** — a note after the review (finding F1), as SIF-11 |
| SIF-16 | How far below ground does ePaper D/C (U4 IO26) ring at the SSD1680, at 20 mA? | **−719 mV** below ground | ≥ −0.5 V; as SIF-13 | SSD1680 display controller (Rev 0.14) Table 10-1 p40 | **FAIL** — a note after the review (finding F1), as SIF-11 |
| SIF-17/18 | CS / D/C peak above the rail at 10 mA | +1.6 / +2.1 mV | ≤ +0.5 V | same | PASS |
| SIF-19 | How far above the 3.3 V rail does NAND /CS (U4 IO7) overshoot at the W25N, if IO7 is set to 40 mA drive? | **+677 mV** above the rail, for 0.39 ns per edge (review REV-05b) | ≤ +0.4 V above the rail as a steady level; for < 20 ns the W25N allows VCC + 2.0 V | W25N512GV NAND (Rev C) p60 | **FAIL** — withdrawn by the review (R-08): the W25N allows −2.0 V to VCC + 2.0 V for < 20 ns; this lasts 0.39 ns |
| SIF-20 | NAND CS peak above the rail, 20 mA | +0.9 mV | ≤ +0.4 V | same | PASS |
| SIF-21 | How far below ground does NAND /CS (U4 IO7) ring at the W25N, at 40 mA drive? | **−676 mV** below ground, for 0.19 ns per edge (review REV-05c) | ≥ −0.6 V as a steady level; for < 20 ns the W25N allows −2.0 V | W25N512GV NAND (Rev C) p60 | **FAIL** — withdrawn by the review (R-08), as SIF-19 |
| SIF-22 | SSD1680 clock high / low time (tSCLHIGH/LOW) at 4 MHz, slow case | 123.4 ns | ≥ 25 ns | SSD1680 T12-1 (printed p42) | PASS |
| SIF-23 | SSD1680 data setup before the clock rises (tSISU) | 123.1 ns | ≥ 10 ns | same | PASS |
| SIF-24 | SSD1680 data hold after the clock rises (tSIHLD) | 123.6 ns | ≥ 40 ns | same | PASS |
| SIF-25 | W25N CLK 10-90 % edge, slow case | 3.50 ns | ≤ 5 ns | W25N p63 | PASS |
| SIF-26 | W25N CLK slew | 0.76 V/ns | ≥ 0.1 V/ns | W25N p64 | PASS |
| SIF-27 | W25N clock high time at 10 MHz | 46.5 ns | ≥ 4 ns | W25N p64 | PASS |
| SIF-28 | NAND read path: highest SPI clock at which W25N data reaches U4 in half a clock period | 49.5 MHz | ≥ 10 MHz | R-V3-09; tCLQV p64 | PASS |
| SIF-29 | MISO peak above the rail at U4 IO24 | +6 mV | ≤ +0.3 V | module T6-3 p32 | PASS |
| SIF-30 | Delay R64 to U26.5 against memory TD_MB | 48.6 ps | ≤ 270 ps | memory.json MEM-14 | PASS |
| SIF-31 | DO (MISO) load on the main board | 5.9 pF | ≤ 30 pF | W25N p63 | PASS |
| SIF-32 | Crosstalk, driven victim (D/C onto CS, F.Cu, 25.8 mm) | 260 mV | ≤ 662 mV | SSD1680 T11-1 | PASS |
| SIF-33 | Crosstalk, weak victim (SCLK onto EXP_INT) | 16 mV | ≤ 828 mV | module T6-3 | PASS |
| SIF-34 | In1 carries no track | 0 | 0 | R-V3-11 | PASS |
| SIF-35 | Fast nets: longest run off GND reference | 0 mm | 0 | HS-20 (TI SPRAAR7J §2.4) | PASS |
| SIF-36 | Fast-net via to nearest GND via, worst | 4.16 mm | ≤ 5.08 mm | HS-21 | PASS |
| SIF-37 | USB via to nearest GND via, worst | 1.93 mm | ≤ 5.08 mm | HDG §1.4.8 p23; HS-14 | PASS |
| SIF-38 | USB Zdiff | 91.3–94.7 Ω | 76.5–103.5 Ω | USB 2.0 ±15 % (not on file) | PASS |
| SIF-39 | USB Zdiff | 91.3–94.7 Ω | 81–99 Ω | Espressif HDG 2026-10-12 §1.4.8 p23 | PASS |
| SIF-40 | Are the two USB data lines the same length from their series resistors (R27/R28) to the USB connector (USB1)? | **0.42 mm** apart (44.48 mm against 44.06 mm), 2.5 ps | ≤ 0.13 mm; KiCad's whole-net figure, which the rule checks, reads 0.076 mm | house rule HS-11 (USB pair skew), project_rules.dru | **FAIL** — stands as a documentation point: 2.5 ps against an 83 ns full-speed bit, no effect (finding F3) |
| SIF-41 | USB uncoupled length (KiCad) | 8.76 mm | ≤ 9 mm | house rule | PASS |
| SIF-42 | USB capacitance per line | 9.6 pF | ≤ 20 pF | USB 2.0 T7-7 CIN (not on file) | PASS |
| SIF-43/44 | CS / D/C ring-back margin, 40 mA | 414 / 394 mV | ≥ 0 | SSD1680 T11-1 | PASS |

## 3. Findings, most severe first (as rated before the review)

| ID | Assertion / pin | Evidence | What it does to the board | Severity | Fix |
|---|---|---|---|---|---|
| F1 | SIF-11 to 16; FPC1.12 CS, FPC1.11 D/C | At the SSD1680 pin: +0.72 / −0.72 V at 20 mA, +0.92 V at 40 mA, against −0.5 to VDDIO+0.5 V (T10-1 p40). The clamps carry about 6 mA (20 mA drive) to 33 mA (40 mA) for about 1 ns per edge. The lines are 75 and 72 mm with no series R. Sweep: 40 mA fails with every load model. 20 mA ranges +0.32 to +0.78 V over flex Z0 60–120 Ω, length 10–50 mm, input 3–10 pF; the old lumped model gives +0.26 V; a 2 ns edge gives +0.46 V. 10 mA: +0.002 V. The ring-back never re-crosses VIH or VIL. | Nothing visible: the display works. Every transfer pushes the controller's input protection past its rating; over the product's life some units could show input leakage or a dead CS or D/C input. | fix → **note after the review** (review §2: the SSD1680 limit is valid, but the model leaves out the panel's COG/ITO series resistance) | GO firmware (ESP32): set IO15 (ePaper CS) and IO26 (ePaper D/C) to 10 mA drive (GPIO_DRIVE_CAP_1); it costs nothing. At 10 mA the edge has a shelf about 70 mV outside VIL/VIH; 5 mA would put that shelf inside the threshold band, so 10 mA is preferred. A later board could add a 33 Ω 0402 at U4 on each line. Check on the prototype with a scope at FPC1.12. |
| F2 | SIF-19, 21; U26.2 NAND /CS (IO7) | 40 mA: +0.68 / −0.68 V, against +0.4 / −0.6 V (W25N p60). 20 mA: +0.001 V. 40 mA with a 1 ns edge: +0.33 V. Review: +0.68 V lasts 0.39 ns and −0.68 V lasts 0.19 ns, inside VIOT −2.0 to VCC + 2.0 V for < 20 ns (p60; REV-05, 05b, 05c pass). | None: the W25N allows this short overshoot. Before the review it read: only if GO firmware raises IO7 to 40 mA, the /CS input is stressed past its rating on every access. | fix → **withdrawn by the review (R-08)** | None needed. Before the review: GO firmware keeps IO7 at 20 mA or less, written next to MEM-29's sleep-hold rule. |
| F3 | SIF-40, USB path skew | Path R28.2 to A6 is 44.48 mm; R27.1 to A7 is 44.06 mm: 0.42 mm (2.5 ps). KiCad's whole-net skew, which the rule enforces, reads 0.076 mm. | None: 2.5 ps against an 83 ns full-speed bit. | note (SIF-40 stays FAIL) | Only to clarify in project_rules.dru what the rule is meant to bound. |
| F4 | SIF-41, USB uncoupled length | 8.76 mm against 9 mm (97 %). It was 9.13 mm on the 3.0 board; relayout_2026-11-27_usb_uncoupled.py brought it under. | None now; little room for later edits near USB1. | note | none |
| F5 | SIF-36/37, return vias at layer changes | Worst fast-net via is 4.16 mm from a GND via (ePaper SCLK, F to In3, at (113.01, 101.39)). One of four USB vias has a GND via within 1 mm; the others are 1.20–1.93 mm. Vias between In3 and F/B sit 2.5–29 mm from the nearest +3.3V decoupling capacitor; In2 sits 0.13 mm over In1, which gives plane capacitance locally. | A slightly larger return loop at each layer change: a few dB of emission, no signal effect. | note | On a later layout, a GND via beside each USB via and beside the ePaper layer changes. |
| F6 | SIF-25, W25N CLK edge | 3.50 ns at the slow case, against 5 ns (p63). With SCLK at 10 mA: 5.64 ns; at 5 mA: 10.0 ns. | If GO firmware lowers IO23's (SCLK) drive, the edge falls outside the W25N's timing conditions. | note | GO firmware: keep IO23 (SCLK) and IO25 (MOSI) at 20 mA; lower only IO15 and IO26. |
| F7 | C31/C32 (DNP) | Their value on the sheet is 1nF/50V. HDG §1.3.13 reserves capacitors here, unpopulated at first. | None while unfitted; fitted at 1 nF, USB fails to enumerate. | note | Change the value to a few pF, or mark it do-not-fit. |
| F8 | ePaper BUSY on In3 | 1.10 mm with no In4 plane under bt1-plus-pad at (154.74–155.79, 92.14), and 0.35 mm at (155.31–155.61, 72.45). | None at BUSY's edge rate. | note | none |
| F9 | Crosstalk onto ePaper SCLK on In3 | CS adds 162 mV and D/C 179 mV, 341 mV if both switch together, against 662 mV. | None: D/C settles before CS falls, and SCLK is idle then. | note | none |

## 4. Against the earlier results

- **CS and D/C yellow item (electrical-2026-11-25).**
  - That item was inferred from R-V3-10's SCLK-without-R model: 3.94 V on a 3.1 V rail, +0.84 V.
  - The same lumped model on the 3.1 copper reproduces it: SCLK with R63 = 0 gives +0.86 V at 40 mA.
  - Simulated directly, CS and D/C give +0.87 V (lumped, 40 mA) and +0.92 V (flex, 40 mA); at 20 mA, +0.26 V (lumped) to +0.72 V (flex).
- **SCLK and MOSI with 33 Ω.** They are still clean: +0.10 and +0.13 V at the SSD1680 at 40 mA. The NAND branches (8.2 and 4.7 mm to U26) show +1 mV.
- **Lengths have not changed from the 3.0 board.**
  - ePaper SCLK 70.0 mm (69.7 pad to pad), MOSI 107.6, CS 75.5, D/C 74.4.
  - NAND SCLK 8.8, MOSI 5.1, MISO 9.1, CS 25.4 (17.2 mm to U26).
- **Line impedance.** IPC-2141 at er 4.4 gave 45.9 Ω on F and 37.9 Ω on In3. The field solve at er 4.16 gives 48.6 Ω and 38.7 Ω.
- **USB.**
  - Zdiff 88 Ω (IPC-2141) → 91.3–94.7 Ω (field solve). The closed form at er 4.16 gives 90.0 Ω.
  - Skew 0.1 mm → 0.076 mm (KiCad), 0.42 mm along the path.
  - Uncoupled length 9.13 → 8.76 mm.
- **Return paths.** No fast net has any length off its GND reference.
  - retsim.py, retsim2.py and heat.py modelled SCLK crossing the In1 BAT- split. That crossing no longer exists, so they were not ported.
  - ref_plane2.py, refplane.py and part 1 of signals_all.py are ported as refplane.py, together with the decoupling-cap distance from return_path.py.
- **Crosstalk.** The worst pairs before were 63–69 mV on F.Cu. Now they are 260 mV (D/C onto CS, F.Cu) and 162–179 mV onto SCLK (In3).
- **Radiated estimate.** MOSI margin was 31.5–35.4 dB (R-V3-12); now 35.5 dB. SCLK is 32.1 dB. sim_rf.py is the same estimate with a flex tail; it was not ported because flex common mode is not modelled.
- **Memory benches.**
  - Run read-only on a copy: 24 PASS, 1 WARN (MEM-21), 4 GAP (MEM-12, 24, 28, 30).
  - Run again with the 3.1 numbers (TD_MB 0.0486 ns, TD_EPD 0.444 ns, Z0 48.6 Ω, no 22R at TF1, C_EXT 5.9 pF): MEM-14 to MEM-20 all pass.
  - Agreement with this model: MEM-17 3.41 ns against SIF-25 3.50 ns; MEM-16 0.78 against 0.76 V/ns; MEM-18 66.7 MHz against 49.5 MHz (SIF-28 uses an assumed DO driver).
  - MEM-28's TF1 wording is out of date: on 3.1, IO7, IO25, IO23 and IO24 reach U26 directly.

## 5. What could not be settled, and what would

- **ESP32 drive.** The 10 and 5 mA levels and the edge rates come from the TRM or an IBIS model, neither on file. A scope at FPC1.11 and FPC1.12 at each drive setting would settle it.
- **Display side.** Flex length and impedance and the SSD1680 input are unknown. The panel's FPC drawing, or the same scope measurement, would settle it.
- **SPI clocks in GO firmware.** 4 MHz (ePaper) and 10 MHz (NAND) come from R-V3-09's text; the firmware is not in the repository. From the simulated edges:
  - The SSD1680 allows about 12 MHz in mode 0, set by tSIHLD 40 ns: 1/(2 × 41.4 ns).
  - tSCLHIGH alone would allow 18.8 MHz; tSISU 42 MHz.
  - The W25N read path allows 49.5 MHz before U4's input delay.
- **W25N output.** Its output resistance and edge are assumed: 25 or 50 Ω, 1 or 2 ns.
- **USB 2.0 specification** is not on file. SIF-38 and SIF-42 quote it; SIF-39 uses the Espressif guideline, which is on file.

## 6. How to re-run

From the repository root, with KiCad 10 (`KPY` is KiCad's Python):

```sh
mkdir -p /tmp/si && cp PCB/airgradient-go-main/airgradient-go-main.kicad_pcb PCB/airgradient-go-main/airgradient-go-main.kicad_pro /tmp/si/
cp design/airgradient-go-main/layout/project_rules.dru /tmp/si/airgradient-go-main.kicad_dru
$KPY design/airgradient-go-main/simulation/si-fast/dump_board.py /tmp/si/airgradient-go-main.kicad_pcb /tmp/si/board.json
cd design/airgradient-go-main/simulation/si-fast
python3 extract.py /tmp/si/board.json paths.json > extract.txt
python3 benches.py paths.json .
python3 xtalk.py /tmp/si/board.json .
python3 refplane.py /tmp/si/board.json .
python3 usb.py /tmp/si/board.json paths.json .
sh drc_probe.sh /tmp/si /tmp/si/probe /tmp/si/drc_probe_full.json
python3 fill_values.py si-fast.json paths.json refplane.json usb.json /tmp/si/drc_probe_full.json
python3 ~/.claude/skills/ee-review/scripts/assert_check.py si-fast.json --blocks ../../blocks --timeout 600
python3 sweep.py paths.json si-fast.json .
python3 emi.py paths.json si-fast.json .
```

Requirements: numpy, scipy, matplotlib and ngspice 47. The memory benches were run on a copy of `design/airgradient-go-memory/{assertions,blocks}`, because assert_check.py rewrites the `.values.inc` file beside the assertion file.

*Written by the `si-fast` agent; saved to this file by the orchestrator, because subagents cannot write `.md` files in this setup.*

## Figures (first run, board 8c3e6696)

![Edges at the SSD1680 display pins: 3.1 copper plus an assumed flex (30 mm, 100 Ω) and 5 pF input.](reflect.png)

*Edges at the SSD1680 display pins: 3.1 copper plus an assumed flex (30 mm, 100 Ω) and 5 pF input.*

![GND fill on the reference layer under the fast and display nets; runs off GND in red.](refplane_map.png)

*GND fill on the reference layer under the fast and display nets; runs off GND in red.*

![Board-loop emission estimate (Ott differential-mode formula, ±10–20 dB; flex and cable common mode not included).](emi.png)

*Board-loop emission estimate (Ott differential-mode formula, ±10–20 dB; flex and cable common mode not included).*

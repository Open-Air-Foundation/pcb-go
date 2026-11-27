# AirGradient GO main board: what changed from v2 to v3

This compares two designs of the main board (`PCB/airgradient-go-main`) in https://github.com/Open-Air-Foundation/pcb-go:

| | Where | PCB revision | State |
|---|---|---|---|
| Old | tag `v2` (commit 0d888ea, also the head of `main`) | 2.1 | the boards that were produced |
| New | branch `v3-reroute` | 3.1 (3.0 was the first v3 layout, on four layers; prototype boards of it were made) | prototype, not ordered yet, not tagged yet |

v3 is not tagged yet: it gets its tag when the design is final. Until then the branch is the design. Section 7 says how to get both designs and which files to give a reviewer or an AI.

The other boards (touch pad, LED + touch, SCD4x module) are the same in both.

For v1 as well, with the three versions next to each other, see `VERSIONS.md`.

In short: v3 keeps the outline, the mounting holes and every connector, switch and sensor where v2 has them; the four screw holes at the bottom corners are drilled smaller. It changes which ESP32 pin does what (ten pins), wires the interrupt lines so touch, motion and the charger can wake the chip from deep sleep, adds a 32.768 kHz crystal for the sleep clock, raises the rail from 3.11 V to 3.31 V, makes a 2 A charge possible, adds protection against a reversed cell and a fuse at the cell, moves the four LEDs under the battery holder, gives the GNSS antenna the matching network of its manual, and adds an unfitted read-out circuit for a CO sensor. It puts the sensors behind a load switch, with a solder jumper per part to try out which can go there, and for that the board has six layers instead of four. All copper was redrawn.

The full record, with the reason and the source for every number, is `design/requirements.md` (rows R-V3-01 to R-V3-43 and R-V3-47 to R-V3-62). IDs in the tables below point there.

## 1. Firmware: pin map

### ESP32-C5-MINI-1 (U4)

| GPIO | Pad | v2 | v3 | Note |
|---|---|---|---|---|
| IO0 | 16 | ePaper CS | **XTAL_32K_P** | 32.768 kHz crystal Y1; not a GPIO any more (R-V3-36) |
| IO1 | 17 | not used | **XTAL_32K_N** | 32.768 kHz crystal Y1; not a GPIO any more (R-V3-36) |
| IO2 | 6 | WD_RST | **SDA** | LP_I2C_SDA |
| IO3 | 7 | not used | **SCL** | LP_I2C_SCL |
| IO4 | 8 | not used | **WD_RST** | TPL5010 DONE |
| IO5 | 9 | QON | QON | |
| IO6 | 10 | SCL | **EXP_INT** | expander `~INT`, open drain, 100K pull-up R61. LP GPIO, so it can wake from deep sleep (R-V3-02, 06, 37) |
| IO7 | 19 | SDA | **NAND CS** | was on the expander. A 100K pull-up keeps the NAND deselected at reset: R3 until R-V3-47, now on the memory module (R-V3-03, 47) |
| IO8 | 20 | BUZZ | BUZZ | |
| IO9 | 21 | ePaper RES | **EEPA** | S12 rev 2 pin 6, "EEPROM write in progress". Input. Polarity not in the S12 documents yet (R-V3-07) |
| IO10 | 22 | ePaper BUSY | ePaper BUSY | |
| IO11 (TXD0) | 39 | MCU_TX | MCU_TX through 499 Ω | R74 (R-V3-25) |
| IO12 (RXD0) | 40 | MCU_RX | MCU_RX through 499 Ω | R75 |
| IO13, IO14 | 23, 24 | USB D-, D+ | USB D-, D+ | ESD diodes D7 (D+) and D8 (D-) added |
| IO15 | 26 | not used | **ePaper CS** | 100K pull-up R39 (R-V3-37) |
| IO23 | 31 | SCLK | SCLK | 33 Ω in each branch (R63 display, R64 NAND) |
| IO24 | 32 | MISO | MISO | 33 Ω (R67) |
| IO25 | 33 | MOSI | MOSI | 33 Ω in each branch (R65 display, R66 NAND) |
| IO26 | 34 | strap resistor, not fitted | **ePaper D/C** | native now, no I2C write per transfer (R-V3-30, 37). 100K pull-up R40. A boot strap that counts only while IO27 is low |
| IO27 | 35 | strap resistor | **EXP_RST** | U17 ~RESET (pull-up R60): a low pulse resets the expander. `EN_SW` was here (R-V3-39) and is on U17 P6 since R-V3-52 |
| IO28 | 4 | SW2 | SW2 | |

### I/O expander TCA6408A (U17, I2C 0x20)

| Port | v2 | v3 | Direction in v3 |
|---|---|---|---|
| P0 | PRTRG (GNSS) | **not connected** | U17 P0 and U18 PRTRG (pin 18) have no-connects (R-V3-53). The GNSS starts in normal mode with PRTRG floating. Firmware cannot use PRTRG to wake the module from deep sleep. To reflash it, short U18 pin 18 to GND during power-up |
| P1 | EN_PM1 | EN_PM1 | output |
| P2 | NAND CS | **ePaper RES** | output |
| P3 | ePaper D/C | **CHG_INT** | input, 100K pull-up R62 |
| P4 | INT (touch) | INT (touch) | input |
| P5 | ACC_INT | ACC_INT | input |
| P6 | SD_CS | **EN_SW** | output: low turns the sensors' rail off; as an input (the default) R33 1M keeps it on (R-V3-52). A microSD socket on the module's land uses NAND CS (IO7) (R-V3-47) |
| P7 | not connected | not connected | was CO_MENB; the LMP91002's MENB is tied to GND instead (R-V3-54) |
| `~INT` | not connected | **EXP_INT** to IO6 | |

## 2. Firmware: what follows from it

- **I2C** moves from IO7/IO6 to IO2/IO3. The pull-ups R26 and R30 are 4.7K (R-V3-51; 100K from R-V3-22 until 2026-11-25). With the routed bus at 98 to 154 pF the rise time is 0.39 to 0.61 µs: 100 kHz, not 400 kHz. In sleep leave IO2/IO3 as inputs or with the weak pull-up, never output low or the weak pull-down: a line held low draws 0.70 mA. An idle bus carries only the pins' leakage, the same as with 100K.
- **Interrupts.** In v2 neither the expander's nor the charger's interrupt was connected. In v3 touch (P4), the accelerometer (P5) and the charger (P3) all arrive on `EXP_INT` (IO6), which is an EXT1 wake pin.
  - Touch and accelerometer hold the line until the port is read.
  - The charger does not: the BQ25628 pulls `~INT` low for 256 µs and the expander passes the pulse on without holding it. When `EXP_INT` fires and neither P4 nor P5 changed, read the charger's flag registers (they latch until read). Whether a 256 µs pulse wakes the chip from deep sleep has to be tried on the first boards.
  - P3 is an input now: read the port once after setting its direction.
- **Display.** D/C is on IO26 (direct), CS on IO15, RES on expander P2, BUSY unchanged.
- **Sleep clock.** A 32.768 kHz crystal sits on IO0 and IO1: select `CONFIG_RTC_CLK_SRC_EXT_CRYS`. The two pins are not GPIOs any more.
- **NAND.** CS is on IO7 (direct), so the NAND driver needs no expander call in the chip-select path. The NAND sits on the memory module U26 (R-V3-47): same part, same bus; expander P6 switches the sensors' rail now (R-V3-52). The land still takes a microSD socket instead (fit R3, R54, R58, C42, C71; pins 1 and 8 by hand): it then answers on the same bus and CS. Hold SCLK (IO23) and MOSI (IO25) at a level in sleep: the NAND's standby current is specified only with its inputs at GND or VCC.
- **Watchdog.** TPL5010 DONE is on IO4.
- **S12.** `EEPA` on IO9 tells when the sensor writes its EEPROM, so power is not cut during a write.
- **UART0** keeps its pins. The 499 Ω resistors do not matter at GNSS baud rates.
- **Rail.** The system rail is 3.31 V (3.11 V in v2).
- **Switched rail.** `EN_SW` is U17 P6 (R-V3-52). As an input (the default) the pull-up R33 turns the load switch on; P6 as an output driven low turns it off, from the HP core or from the LP core over LP I2C in deep sleep. Firmware that never touches U17's configuration runs with everything powered, as before. `EXP_RST` (IO27) resets U17 when pulsed low: the way back if the bus is held while the rail is off. JP7 must keep U17 on `+3.3V`.
  - As built, the S12, SGP41, SHT4x, SPL07, the GNSS receiver's VCC and the header CN3 are on the switched rail. The I/O expander and the accelerometer are not (section 5 has the jumpers).
  - After switching on, wait for the rail (1.8 ms, ±20 %) and then for each part's own start-up. The SGP41 needs its conditioning again.
  - Do not switch off while the S12 writes its EEPROM (`EEPA`).
  - With the rail off, the unpowered parts probably hold SDA and SCL low, so I2C to everything else stops, and U0TXD at 3.3 V can feed the GNSS receiver through R74. End I2C traffic and drive U0TXD low first. Neither is measured yet (section 6).
- **LEDs.** Full-scale current is 7.35 mA (14.4 mA in v2), so the same brightness value gives about half the light. LED1 to LED3 stay on LP5036 outputs 0 to 8. **LED4 is on outputs 15 to 17** (it was on 9 to 11; R-V3-55), blue, green, red in that order as before: its brightness register is `LED5_BRIGHTNESS` (0Dh, was 0Bh), its colour registers are 23h, 24h and 25h (were 1Dh, 1Eh, 1Fh), and its bank bit is `LED5_Bank_EN`. The move keeps LED4's lines under the ground plane where they pass the GNSS feed.
- **Charging.** The input current limit set by the ILIM pin is 2.05 to 2.50 A (about 1.0 A in v2) and the input fuse holds 3.5 A (2.45 A at 60 °C, R-V3-50), so a 2 A charge is possible. Keep the charger's thermal regulation at 120 °C (TREG = 1, the reset value). What the charger actually draws is still what firmware writes to IINDPM and ICHG. With USB plugged in, the 3.3 V system now always runs through the charger (VBUS, U5, SYS); there is no direct VBUS path any more.
- **Cell fuse.** F2 sits between the cell and everything else, the gauge included. The gauge measures the cell through it: 2 to 13 mΩ more, on top of Q6's 11 mΩ. It holds 3.5 A at 25 °C, 2.65 A at 50 °C and 2.45 A at 60 °C (R-V3-50; the first part held 2.0 A at 50 °C), so a 2 A charge holds in a warm device; if it ever trips, it cuts the cell off until it cools, and the device restarts as after a battery change. It stands over the two battery thermistors and warms them while current flows.
- **CO circuit** (not fitted): LMP91002 at 0x48, always answering: its MENB is tied to GND (R-V3-54; it was `CO_MENB` on P7); ADS1115 at 0x49, read AIN1 - AIN3.

## 3. Hardware changes and why

| Area | v2 | v3 | Why | ID |
|---|---|---|---|---|
| Deep-sleep wake | expander and charger interrupts not connected | `EXP_INT` on IO6 with R61; charger `~INT` on expander P3 with R62 | touch, motion and charger events must wake the chip | R-V3-02, 06, 08, 30, 37 |
| Sleep clock | the chip's internal RC oscillator | 32.768 kHz crystal Y1 (Epson FC-135R) on IO0 and IO1, with C87 and C88, 8.2 pF | an accurate sleep clock for Bluetooth modem sleep and light sleep; the two signals on those pins and the display CS moved for it (section 1) | R-V3-36, 37, 38 |
| Pin map | see section 1 | see section 1 | NAND CS and display D/C off the expander (each change was an I2C write); I2C on the LP pins; IO0 and IO1 for the crystal | R-V3-03, 07, 30, 37 |
| Storage | W25N512 NAND U1 on the main board; microSD socket place TF1 and an SD-NAND alternative U2, both not fitted | memory module U26 on TF1's land: the W25N512GV with its decoupling and pull-ups on a castellated 2-layer board; U1, U2, TF1 and 13 passives gone, a microSD socket still fits the land | fewer parts on the main board | R-V3-47 |
| System rail | 3.11 V (R22 475K) | 3.31 V (R22 511K), net `+3.1V` renamed `+3.3V` | at 3.11 V, tolerance plus the Wi-Fi transmit dip took the module and the S12 under their minimum | R-V3-13 |
| Sensor rail | every part on the one 3.3 V rail | load switch U25 (TPS27081A, the part of OpenAir MAX) makes `VDD_SW` from `+3.3V`; R76 100K, R77 10K and C89 0.1 µF give a 1.8 ms rise, C90 0.1 µF bypasses the output; `EN_SW` on U17 P6 (on IO27 until R-V3-52). Solder jumpers JP1 to JP8 put the S12, SGP41, SHT4x, SPL07, GNSS, CN3, the expander and the accelerometer on either rail | to cut what the sensors draw at rest, and to find out on the prototype which parts can go behind the switch | R-V3-39, 40 |
| Layers | four | six, still 0.8 mm: one for the switched rail and its tracks, one more ground plane | on four layers the switched rail needs about 158 mm of track through a full board | R-V3-41 |
| Reverse battery | none | Q6 (CSD83325L) in the cell's minus lead, R68 10K | a cell put in backwards reached the gauge and the charger | R-V3-15 |
| Battery short | nothing before the protector: a short at the contacts, or on the 81 mm of BAT+ track to the sense resistor, was neither seen nor cut | F2, a 3.5 A resettable fuse (the part of F1, R-V3-50), in the cell's minus lead at the contact; no copper pour within 0.6 mm of the battery pads or under the holder's clips | v2.1 units burned when a clip touched ground copper through scratched solder mask | R-V3-42, 50 |
| Charge input | F1 0.75 A hold, R21 2.49K | F1 2.6 A hold (same 1206 footprint), R21 1.1K | F1 heated and cut a 2 A charge down to 1.5 A | R-V3-16 |
| Power mux input | U19 VIN1 on VBUS through R35 | R35 and R46 not fitted: U19 passes SYS only | VIN1 saw raw VBUS with nothing to clamp it (6 V absolute maximum) | R-V3-19 |
| Cell capacitor | C75 alone across the cell | C75 and C82 in series | one shorted capacitor must not short the cell | R-V3-20 |
| USB | no ESD part | D7, D8 TPD1E05U06, one on each of D+ and D- (U21 TPD2E2U06 until R-V3-48) | one part per line lets the pair stay together past them | R-V3-14, 48 |
| SPI | direct | 33 Ω per branch on SCLK and MOSI, 33 Ω on MISO | the clock splits into two long branches; without them it overshot in simulation | R-V3-10, 12 |
| UART0 | direct | 499 Ω in each line | Espressif asks for it on U0TXD; it also lets a tool drive RXD0 against the GNSS | R-V3-25 |
| I2C pull-ups | 10K | 4.7K | 100 kHz on the routed bus; 100K (R-V3-22) needed about 10 kHz and kept the ESP32 awake ten times as long per byte; see the note in section 2 | R-V3-22, R-V3-51 |
| LED current | R49 5.1K, 14.4 mA | R49 10K, 7.35 mA | green and blue could not get 14.4 mA from the rail, so colour moved with the rail voltage | R-V3-23 |
| LED positions | along the top edge | under the battery holder (section 5) | they glared at the top edge | R-V3-28, 32 |
| GNSS antenna | series 0 Ω, two unfitted capacitors, no matching | T network of the antenna's manual: L4 6.2 nH, L5 6.2 nH, C86 100 pF; pads and clear area as the manual draws them | the antenna was never matched | R-V3-31 |
| GNSS module | | U18 moved 1.0 mm west | its ground pad sat under the battery holder's flange | R-V3-18 |
| S12 | pin 6 not connected | `EEPA` to IO9; lands for S12 rev 2, pads 5 to 8 end inside the board | new S12 revision | R-V3-07, 21 |
| CO sensor | footprint only | read-out circuit: U22 LMP91002, U23 ADS1115, both not fitted, on U9's always-on 2.8 V (U24's own 3.0 V LDO until R-V3-49) | to be tested apart from the board first | R-V3-17, 24, 26, 49 |
| Charger NTC divider | R18, R19 part numbers of other values | part numbers match the values (5.23k, 30.1k) | the assembly BOM is built from that field; values did not change | R-V3-27 |
| Accelerometer | address pin on ground through pour slivers only | track from U14 pad 3 to ground | if the sliver broke, the address would move from 0x18 to 0x19 | R-V3-33 |
| Screw holes | four plated holes at the bottom corners, drilled 2.5 mm in a 2.6 mm pad | drilled 1.82 mm, same pad | under the upper two the enclosure has a boss with a 1.5 mm pilot bore, so only a screw passes the board there. The 2.5 mm drill left a 0.05 mm ring | R-V3-35 |
| Routing | | every track and zone redrawn; layer 2 is ground without any track | return paths | R-V3-11 |

## 4. Parts

Fitted, new in v3: C82, C86, C87, C88, C89, C90, F2, L4, L5, Q6, R61 to R68, R74 to R77, D7, D8, U25, Y1.

Solder jumpers, new in v3: JP1 to JP8, three pads of 0.6 × 1.0 mm each. They are bare pads, in neither the BOM nor the position file.

Not fitted, new in v3 (CO circuit): C76, C77, C79, C80, C81, R69, R71 to R73, U22, U23 (C84, C85 and U24 removed by R-V3-49; R70 removed by R-V3-54).

Removed: R45, C61, C62 (the old antenna network); U1, C15, C19, R2, R14 (to the memory module), U2, C14, C18, TF1, R50 to R53, R55 to R57 (R-V3-47).

Not fitted any more: R3 (the module has its own /CS pull-up). Kept, not fitted, for a microSD socket on the module's land: R3, R54, R58, C42, C71 (R-V3-47).

New in v3, not on LCSC: U26, the memory module (`PCB/airgradient-go-memory`), built as its own board and soldered on TF1's land by hand or in reflow (R-V3-47).

Changed:

| Ref | v2 | v3 |
|---|---|---|
| F1 | BSMD1206-075-6V (C883127) | BSMD1206L-350 (C960022; BSMD1206-260-6V until R-V3-50) |
| R21 | 2.49K (C25884) | 1.1K (C2845203) |
| R22 | 475K (C5713272) | 511K (C5126239) |
| R26, R30 | 10K (C327797) | 4.7K (C25900; 100K C60491 until R-V3-51) |
| R49 | 5.1K (C105872) | 10K (C327797) |
| R18 | 5.23k (C25907) | 5.23k (C2933105) |
| R35, R46 | fitted | not fitted |
| U11 | PS1-CO-SMOKE-10k | ES1-CO-100-01, same footprint, not fitted |
| U16 | S12 footprint | S12 rev 2 footprint |
| AE1 | pads 1.1 x 3.2 mm, 7.5 mm apart | pads 1.2 x 3.0 mm, 8.0 mm apart |

U4's symbol had two pins numbered 12 and none numbered 11 (both not connected): pad 11 has its own pin now. The 3.3 V net is named `+3.3V` (`+3.1V` in v2).

Files: `PCB/airgradient-go-main/BOM.csv` (schematic BOM) and `PCB/airgradient-go-main/production/Airgradient-GO_3.0*` (gerbers, drill, assembly BOM, positions).

## 5. Layout

The outline is identical. These parts moved; everything else is where v2 has it.

| Part | v2 (x, y) | v3 (x, y) | |
|---|---|---|---|
| LED1 | 111.11, 60.92 | 106.20, 71.90 | bottom side |
| LED2 | 124.67, 60.92 | 119.40, 60.92 | bottom side |
| LED3 | 139.63, 60.92 | 144.50, 60.92 | bottom side |
| LED4 | 152.80, 61.25 | 158.80, 71.90 | bottom side |
| U18 (GNSS) | 147.35, 65.70 | 146.35, 65.70 | |
| AE1 (antenna) | | 0.16 mm towards its feed pad | |
| C65 | 140.58, 70.06 top | 141.75, 68.75 bottom | |
| R43 | 126.94, 69.50 | 139.30, 69.50 | |
| R52 | 133.01, 122.52 | 127.42, 127.90 | |
| C45, L3 | | 0.25 mm and 0.4 mm | |

The four screw holes at the bottom corners keep their places and their 2.6 mm pads: (102.71, 126.88), (161.21, 126.88), (102.71, 132.38) and (161.21, 132.38). Their drill is 1.82 mm (2.5 mm in v2).

Coordinates are KiCad's, in mm. The board's top edge is at y 58.79 and its centre line at x 131.96, so the LEDs sit:

| | From the centre line | Below the top edge |
|---|---|---|
| LED1 | 25.76 mm left | 13.11 mm |
| LED2 | 12.56 mm left | 2.13 mm |
| LED3 | 12.54 mm right | 2.13 mm |
| LED4 | 26.84 mm right | 13.11 mm |

(seen from the top side; LED1 and LED4 lie in the pockets of the battery holder, LED4 with 0.14 mm between its pads and the holder on each side.)

Around the antenna, nothing but the feed and L4 is nearer than 2.0 mm to the antenna's pads on any layer (0.49 mm in v2).

The crystal Y1 stands upright at (124.50, 121.60), between the module's pads 16 and 17 and the NAND footprints, with C88 above it and C87 below it. Its two lines are 3.3 and 3.4 mm long on the top layer, without a via. R61 and R62, which stood there, are at (125.30, 128.60) and (125.10, 126.00) (R-V3-38).

**Battery contacts** (R-V3-42). The holder's contacts are plates on the bottom side, 0.9 mm below the board, with a tab through each pad. No copper pour comes within 0.6 mm of either pad on any layer, or lies under either plate on the two outer layers (before: 0.25 mm from the pads, and under the plates). The fuse F2 stands on the top side 0.2 mm south of the minus pad; the pad's net `BT1-` is the pad, the fuse and 2.2 mm of track. Four ground vias moved out of those areas. Signal tracks still pass under the plates on the bottom side (SDA and SCL at the plus contact), because the strips beside the cell cut-out are 4.9 mm wide.

**Reverse-battery FET** (R-V3-57). Q6 and the net tie NT1 stand right below the cell fuse F2 at the west edge, Q6 at (102.73, 90.20) and NT1 at (103.55, 92.00), with four ground vias: the cell's minus goes fuse, FET, net tie and into the two ground planes within 5 mm. Before, an inner zone carried it 14 mm down to Q6 beside the I/O expander, and that zone cut the 3.3 V plane in two, leaving the LED driver, the LEDs and the display on one 0.2 mm track. Now the 3.3 V plane is one piece: that part of the board is fed from the west (0.84 mm at its narrowest for the LED driver's side, 0.58 A for a 10 K rise) and by the old track (0.20 A), and draws 96 mA at most. At a 2 A charge the copper between fuse and FET drops 1.4 mV (13.2 mV before). R68 stays where it was; the logo on the front moved 6 mm down the strip.

**Display boost coil** (R-V3-58). L3 and its input capacitor C45 changed sides: L3 stands at (138.45, 62.95), next to the board's edge, and C45 at (139.75, 63.03), between L3 and the GNSS module. L3's pads are 1.46 mm from the module's UART pads (0.41 mm before, 1.01 mm on v2). D5's label is not on the silk any more.

**Ground stitching** (R-V3-59). 91 more vias tie the two ground planes (In1 and In4) together, 254 ties in all: a point of the planes is now 1.6 mm from the nearest tie at the median (2.4 mm before), and 8 signal vias are further than 5 mm from a ground via (36 before). 18 of the new vias stand under the larger parts (the ESP32-C5 module, the memory module, the S12, the buzzer, two connectors), which had vias under them already. None stands under a two-pad part (the cell fuse among them), the SHT4x, the SGP41 or the crystal, in the battery contacts' areas or in the antenna's clear area.

**The planes beside the antenna** (R-V3-62). The 3.3 V plane and the switched rail's pour (layers 3 and 4) end 1.0 mm further from the antenna's clear area than the two ground planes (layers 2 and 5), which end on its edge as before. Two more ground vias stand in that band on the west side: the ties between the ground planes there are 2.8 mm apart at most (5.7 mm before). On the south side, through the neck beside the battery holder's screw and past LED4, there is room for none: 8.1 mm without a tie. The 0.3 mm track that feeds the switched rail's pour at the top edge (the GNSS receiver's supply) is drawn again: 1.25 mm of it lay 0.12 mm inside the clear area, and now none of it does; it is 2.07 mm from the antenna's pads as before. Why: a board of revision 3.0 was measured (section 6), and the copper round the antenna is where this layout differs from it.

**Six layers** (R-V3-41). The stack is top / ground / power / `SW` / ground / bottom, JLCPCB's JLC06081H-2116, 0.8 mm. Layers 2 and 3 are those of the four-layer board. Layer 4 carries the switched rail as a pour; cut into it are `EN_SW` and a track for each of the four parts whose jumper does not stand beside it (104 mm in all). Layer 5 is a second ground plane, so the bottom layer has ground beneath it instead of the split power layer. The board has vias in pads now; JLCPCB fills and caps the vias of a six-layer board by default, and offers it with ENIG or OSP only.

The load switch U25 lies below C37, the regulator's output capacitor, at (155.40, 114.65). R77 is north of it, the output capacitor C90 west, R76 and C89 east; its input goes to the 3.3 V plane through two vias below the pin. **Nothing stands east of CN3**, where the plug of its cable goes: the rule area `cn3-plug` on the top layer keeps footprints out, from the header's mouth to the board edge (R-V3-43; the layout of 2026-11-18 had R77, C90 and JP3 there). A jumper stands beside its part where the board has room for it. Where it has none, the jumper stands as near as it can, and a track on layer 4 joins it to the part. The jumper is a small one, a third of the area of KiCad's: three pads of 0.6 × 1.0 mm with the usual 0.3 mm gaps.

| Jumper | Part | Built on | At (x, y) | From the jumper to the part |
|---|---|---|---|---|
| JP1 | SGP41 (U10) | `VDD_SW` | 156.90, 133.35, **bottom side** | beside R41 and C46: 3 mm of bottom copper |
| JP2 | SHT4x (U12) | `VDD_SW` | 128.75, 135.50 | between the two buttons: 21 mm on layer 4 to the neck of the sensor's tab |
| JP3 | SPL07 (U13) | `VDD_SW` | 152.00, 125.45, upright | south-west of CN3, beside C12: 12 mm on layer 4 |
| JP4 | S12 (U16), with its enable pull-up R44 | `VDD_SW` | 146.20, 114.37 | beside C50: 1.2 mm of top copper |
| JP5 | GNSS receiver VCC (U18) | `VDD_SW` | 138.85, 59.90 | the top corner beside U18: 9 mm on layer 4 |
| JP6 | header CN3, pin 5 | `VDD_SW` | 151.70, 113.50 | above C40: 4 mm of top copper |
| JP7 | I/O expander (U17), with its reset pull-up R60 | `+3.3V` | 128.10, 132.45 | between the two buttons: 13 mm on layer 4 |
| JP8 | accelerometer (U14), with its CS pull-up R59 | `+3.3V` | 136.15, 133.90 | beside R59: 1.3 mm of top copper |

On each jumper the centre pad is the part. One end pad is joined to it in copper: that is the rail it is built on. For the other rail, cut that bridge and solder the centre pad to the other end pad.

Why four jumpers are not beside their parts: next to the expander run BUZZ, EXP_INT and SCL, 2 mm from the crystal; the SHT4x stands on a tab whose neck carries four tracks and no more, to keep the board's heat out of the sensor; round the GNSS receiver's supply pin lie the display's boost converter and three LED tracks; under the one free spot beside the SPL07 run two USB tracks on the bottom side, so no via fits there.

Old copper moved for this: seven ground vias by 0.3 to 3.7 mm (none went, and SW2 has one more), one of three SYS vias above JP6 by 0.25 mm, SDA on the bottom side at the SGP41 by 0.6 mm, and R44, the S12's enable pull-up, gets its supply over 21 mm of bottom copper under the sensor. R76, R77, C89, C90 and R41 have no label on the board; SW2's outline has no east side, where JP8 stands. A first layout the same day had kept all old copper: its jumpers were KiCad's large ones, in three groups up to 50 mm from their parts, with 252 mm of track on layer 4.

The battery holder has a foot on the top side round its screw at (155.47, 71.15), which bears on the board. C86 stands upright between the GNSS module and L5, 0.40 mm clear of it; the module's nearest pad is 0.45 mm clear (R-V3-34, R-V3-18).

## 6. Open points

### What the review meeting of 2026-11-11 asked for

| Asked | State in v3 |
|---|---|
| The GPIO differences in a table, and all changes from v2 in one document, on GitHub | this document |
| A tag for v3 | not yet (see the top) |
| LEDs about 1 cm in from the top edge, behind the battery holder | all four are under the holder now (section 5): LED1 and LED4 13 mm below the top edge, LED2 and LED3 still 2 mm below it, under the holder's bar. The places come from a sketch made after the meeting and are not confirmed yet |
| The antenna turned along the top edge | not done. Its feed pad would sit 0.8 mm from the GNSS module's pads, and its manual asks for 2 mm to ground (R-V3-28) |
| CO circuit: keep the footprint, do not fit it, give it its own low-noise LDO and a filter at VREF | footprints kept, nothing fitted, LDO U24 added. No separate RC at the LMP91002's VREF: there is no room for two more parts at that pin, so VREF shares the LDO's rail with VDD (R-V3-26) Its LDO U24 went again in R-V3-49: U9 (2.8 V, not low-noise) feeds the block, by Tanapat's choice. |
| F1: a footprint that takes a resettable fuse, a one-time fuse or 0 Ω | the 1206 footprint takes all three. A 2.6 A resettable fuse is fitted; the part for production is not chosen |
| 2 A charge as a user setting | firmware. The hardware allows it (section 2); a full charge with logged temperatures has not been run |
| A smaller LED driver | no change, the LP5036 stays |

The I2C pull-ups were 100K by choice, for the current while a line is low; the design review of the same day asked for 2.2 to 3.3 kΩ. On 2026-11-25 they became 4.7K (R-V3-51): on the routed bus 100K allowed only about 10 kHz, and the time the ESP32 waits on a slow bus costs more than the pull-ups save; see section 2.

### To check on the first boards

- The cell fuse F2 at a 2 A charge: does it hold when the device is warm, and how much warmer do the two thermistors under it read than the cell?
- The gauge with F2 and Q6 in the cell's lead: its voltage thresholds and its learning under load.
- I2C at 4.7K pull-ups: rise time on a scope at 100 kHz, and the sleep current with IO2/IO3 left as inputs.
- Does the charger's 256 µs pulse on `EXP_INT` wake the chip from deep sleep? Do touch and motion, now that the line is on IO6?
- The 32.768 kHz crystal: that it starts, and its frequency against the 48 MHz crystal. The load capacitors assume a 6 pF crystal, a figure that comes from the distributor and not from Epson.
- The display CS on IO15: the pad's default function is the chip select of a PSRAM that this module does not have. Look at the line during boot.
- GNSS: on a board of revision 3.0 the antenna path measured −10.3 dB at 1568 MHz and −10.8 dB at 1576 MHz with the fitted L4, L5 and C86 (S11 at a U.FL socket on the board, 2026-11-27, about ±1.5 dB; R-V3-62), so the values stay. Still to do: the same measurement on the first board of revision 3.1 and on a complete unit with battery and enclosure, then C/N0 against a v2 unit.
- LED4 and C86 against a real battery holder.
- A full 2 A charge with temperatures.
- SPI clock edges at the display and at the NAND with the 33 Ω resistors.
- The accelerometer answers at 0x18.
- S12 `EEPA`: polarity and timing.
- The switched rail: its rise when `EN_SW` goes high (1.8 ms expected), and what the board draws asleep with the rail off against on.
- I2C with the switched rail off: do the charger, the gauge, the expander, the LED driver and the touch pad still answer? If not, the choice is a second TMUX121 between the bus and the switched parts or a firmware rule; not decided.
- GNSS with the switched rail off: current into the receiver from U0TXD through R74.
- The S12's supply at U16 during a lamp pulse: it comes through U25, 10 mm of the layer-4 pour and JP4's copper bridge now, not straight from the plane.
- U25's leakage when off is not specified for the 100K gate resistor.
- The eight jumpers against the enclosure. Their places were found on the board alone: JP7 and JP2 stand between the two buttons, JP1 on the bottom side beside the SGP41, JP5 in the top corner, JP3 beside C12.
- A plug in CN3: nothing stands before the header's mouth now, but the plug's own drawing is not in `documents/`. C89 ends 0.6 mm north of the opening's edge and U25's body 1.4 mm (R-V3-43).
- The jumper's size: bridge one and cut one by hand before more boards are ordered with it.

## 7. Getting the two designs for a review

```
git clone https://github.com/Open-Air-Foundation/pcb-go.git
cd pcb-go
git checkout v2             # the old design
git checkout v3-reroute     # the new design
git rev-parse --short HEAD  # the commit you have: quote it with anything you find
git diff v2 v3-reroute --stat -- PCB/airgradient-go-main
```

Open `PCB/airgradient-go-main/airgradient-go-main.kicad_pro` in KiCad 10. What each design holds:

| File | What it is | v2 | v3 |
|---|---|---|---|
| `PCB/airgradient-go-main/airgradient-go-main.kicad_sch` | schematic. v2: one A2 sheet. v3: the main sheet (A2, eleven frames named by function) with five sub-sheets beside it, `display`, `gnss`, `leds`, `sensors`, `co` `.kicad_sch` (R-V3-60, R-V3-61). A net that lives inside a sub-sheet carries its name, `/LEDs/LED_1_R`; the 52 names that changed are in `design/airgradient-go-main/eco/net_renames_2026-11-27.csv` | yes | yes |
| `PCB/airgradient-go-main/airgradient-go-main.kicad_pcb` | board, 4 layers | yes | yes |
| `PCB/airgradient-go-main/BOM.csv` | schematic BOM | yes | yes |
| `PCB/airgradient-go-main/production/` | gerbers, drill, assembly BOM, positions | `Airgradient-GO_2.1*` (and the 2.0 prototype set) | `Airgradient-GO_3.0*` |
| `CHANGES-v3.md` | this document | | yes |
| `design/requirements.md` | every v3 change with its reason, its numbers and the datasheet pages | | yes |
| `design/airgradient-go-main/connections/*.csv` | the intended connections of the changed blocks, pin by pin | | yes |

For an AI review, give it this document and the two schematics. A netlist is easier for it to compare than the schematic file, and a PDF is easier to read; in each checkout:

```
kicad-cli sch export netlist --format kicadxml -o netlist.xml PCB/airgradient-go-main/airgradient-go-main.kicad_sch
kicad-cli sch export pdf -o schematic.pdf PCB/airgradient-go-main/airgradient-go-main.kicad_sch
```

(`kicad-cli` comes with KiCad; on macOS it is `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.)

Design checks on the head of `v3-reroute`: electrical rule check 275 messages, none of them a wrong connection; layout check 0 unconnected, schematic and board agree; its errors are all in `v2` as well (the battery holder's outline drawing, the holes of the USB connector, one via under the fuel gauge, the battery contacts at the board edge, two pairs of part outlines that overlap).

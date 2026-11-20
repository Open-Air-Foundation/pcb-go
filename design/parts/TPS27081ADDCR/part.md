# TPS27081ADDCR: PFET high-side load switch with adjustable slew rate (U25, R-V3-39)

TI SLVSBE9E (April 2012, revised June 2015), 26 pages: `documents/power/TI_TPS27081A_load-switch_SLVSBE9E.pdf`, read 2026-11-18. LCSC C128404, SOT-23-6 (DDC). The load switch of OpenAir MAX (openair-max 89aacf5: U13 to U19), chosen for that reason (Tanapat, 2026-11-18).

Lifecycle: ACTIVE on TI's product page (https://www.ti.com/product/TPS27081A, lifecycle badge, 2026-11-18). JLCPCB stock 19,452, 0.49 USD, extended part (jlcsearch, 2026-11-18).

| Item | Value | Page |
|---|---|---|
| What it is | power PFET Q1 (VIN to VOUT) and a control NMOS Q2 (R1/C1 to R2) in one package | 1, 10 |
| Supply | 1.0 to 8 V recommended; 8 V absolute maximum | 3, 4 |
| Current | 3 A continuous, 9.5 A pulsed (300 µs, 2 %) | 3 |
| ON resistance | 44 mΩ typ, 77 mΩ max at VGS = −3 V; 50 / 85 mΩ at −2.5 V | 5 |
| ON/OFF | active high; VIH 1 V min (VIN 5 V, R1 10 kΩ), VIL 0.3 V max at 25 °C, 0.2 V at 85 °C. Needs a defined level when its driver is high impedance | 3, 5, 12 |
| ON/OFF with R2 | VIH(on) > 1.0 V + IQ2 × R2 (Equation 5); VIL(off) < 0.2 V (Equation 6) | 12 |
| Gate drive | with R2 fitted, VGS(Q1) is VIN divided by R1 and R2 (Equation 1); the example: R1 = 10 × R2 and VIN = 5 V give −4.5 V | 10 |
| R1 and R2 | "maintaining R1 > 10 × R2" is recommended. A higher R1 lowers the current while on and "may adversely impact OFF-state leakage current" | 11 |
| Rise time | tRISE = 3.9 × R2 × C1 / VIN^(2/3), 10 % to 90 %, from the ON/OFF edge, ±20 % (Equation 3). Table 2: 10 kΩ / 1 kΩ / 1000 pF at 3.3 V gives 1.89 µs | 11 |
| Turn-off | toff > 2 × R1 × C1 (Equation 4) | 11 |
| Leakage when off | VIN pin total, with R1 = 10 kΩ: 0.05 µA typ at 5 V and 25 °C, 2 µA at 85 °C; 0.15 / 0.75 µA at 8 V and 25 °C. It depends on R1 (note 1) | 5 |
| Body diode of Q1 | VOUT to VIN, 1 V at 0.6 A: a higher VOUT feeds VIN back | 5 |
| Thermal | RθJA 105 °C/W | 4 |

## As used on GO (R-V3-39)

| | OpenAir MAX | GO |
|---|---|---|
| R1, VIN to R1/C1 | 10 kΩ | R76 100 kΩ |
| R2, R2 to ground | 1 kΩ | R77 10 kΩ |
| C1, R1/C1 to VOUT | 1 µF | C89 0.1 µF |
| ON/OFF | an ESP32 pin, 10 kΩ to ground: off at power-up | U4 IO27 with R33 100 kΩ to +3.3V: on at power-up |
| VOUT | 2.2 µF and 0.1 µF at the sensor connector | no capacitor of its own: each part keeps its decoupling |

- Rise time. R2 × C1 is the same as on MAX: tRISE = 3.9 × 10 kΩ × 0.1 µF / 3.31^(2/3) = 3.9 ms / 2.22 = 1.8 ms, ±20 %. (By Table 2, scaled from 1000 pF: 1.89 ms.)
- Current while on. R1 and R2 in series lie across the supply while Q2 conducts: 3.31 V / 110 kΩ = 30 µA. On MAX: 3.31 V / 11 kΩ = 0.30 mA. Tanapat chose the tenfold values for that (2026-11-18).
- Gate drive. VGS(Q1) = 3.31 V × 100 / 110 = 3.0 V: 44 mΩ typ, 77 mΩ max. At 100 mA the drop is 4 to 8 mV.
- Turn-off. toff > 2 × 100 kΩ × 0.1 µF = 20 ms, as on MAX.
- ON/OFF level. IQ2 × R2 = 30 µA × 10 kΩ = 0.30 V, so VIH(on) > 1.3 V; U4 gives 3.3 V. Low: U4 drives the pin to ground against R33 (33 µA).
- R1 = 10 × R2 exactly, as on MAX and in Table 2; the note asks for more than 10.

## Gaps

- Leakage when off is specified with R1 = 10 kΩ only. With 100 kΩ it is not in the datasheet; measure the off current of VDD_SW's supply on the first board.
- The inrush itself depends on what the jumpers put on VDD_SW. As built (JP1 to JP6) that is about 13 µF: 13 µF × 3.31 V / 1.8 ms = 24 mA.

## Pins

`pins.csv`, from page 3. Symbol `easyeda2kicad-oaf:TPS27081ADDCR` (the one MAX uses, pins typed and laid out again: supply and enable left, output right, gate on top, R2 below), footprint `easyeda2kicad-oaf:SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR`. `pin_check`: 6 pins, 0 errors, 0 warnings.

## Verification (opened the PDF)

1. p3: pin table, "R2 1", "VOUT 2, 3", "VIN 4", "ON/OFF 5", "R1/C1 6".
2. p5: "VGS = –3 V, ID(Q1) = 2.5 A | 44 | 77 | mΩ".
3. p11: "tRISE = 3.9 × RR2 × CC1 / (VVIN)^2/3 (s)" and "Equation 3 is accurate to within ±20%".

# GO memory module: PCB intake

Board `PCB/airgradient-go-memory/airgradient-go-memory.kicad_pcb`, 2026-11-23. Every answer below is Tanapat's, given in the requirements and the sketches of the same day (`../requirements.md`).

## 1. Edge cuts

A U drawn from J1's castellations (Tanapat's second sketch): x −6.88 to +6.88, y −8.06 to +5.60 around J1's origin; bottom edge at y +1.55 between the legs' inner edges at x −5.2 and +5.3; the pocket's two inner corners 0.5 mm radius (the router bit). Board-local: origin at the outline's top-left, J1 at (6.88, 8.06). Reason: R-07, R-08, DFM-12 (`../../parts/AG-TF-LAND-CASTELLATED/part.md`).

2026-11-23, later: Tanapat redrew Edge.Cuts in KiCad with every outer corner rounded 0.5 mm and the pocket's inner corners as arcs. `board.json` outline is now `user` (his drawing stays).

## 2. Copper layers

2 layers, 0.8 mm (R-09, Tanapat). No radio, no switching regulator, no impedance-controlled pair; SPI at 10 MHz.

## 3. Parts the user places

J1 only, by the main board: fixed at (6.88, 8.06), rotation 0, top. Everything else is Claude's.

## 4. Other build options

- Thickness 0.8 mm (R-09).
- Assembly: top side only; the bottom lies on the main board (R-10). JLCPCB PCBA in a panel (default: the board is under the PCBA minimum size alone).
- Surface finish: ENIG (default: flat castellations and pads for reflow on the main board).
- J1 is not a part (castellations), `in_bom: false`.

## Accepted
- 2026-11-23, layout: RT-05 (warn) NAND_CS runs 26 mm, 2.4 times its spanning tree: it goes over the top of U1 and down the right edge, because the castellation order (DO, CLK, VDD, DI, CS from left to right) puts /CS opposite U1 pin 1. SPI at 10 MHz; no effect. Recorded by Claude, for Tanapat's review.
- 2026-11-23, layout: DRC `lib_footprint_mismatch` on U1 and C2: their silkscreen on the board differs from the library (U1's pin-1 dot made small and moved off R1's pad, C2's lower silk line removed where it crossed U1's outline). Recorded by Claude.

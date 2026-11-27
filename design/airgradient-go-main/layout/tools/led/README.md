# Tools of the LED step (2026-11-26)

Part 1 is `../../relayout_2026-11-26_led_part1.json` (intake.md step 48). Its run is
`Reports/GO-v3-new-layout-2026-11-21/led-2026-11-26/pipeline_part1.sh`. Part 2 is `../../relayout_2026-11-26_led_part2.json`
(step 49).

- `led_plan.py OUT.json`: part 2's routes as a `../hand/hand.py` plan, every point by hand, every bend 45 degrees.
  The docstring and comments hold the clearances.
  - Check: `KPY ../hand/hand.py check BOARD OUT.json`. Apply: `KPY ../hand/hand.py apply BOARD OUT.json`.
- `mcu_top.py`: part 1. It moves MCU_TX/RX onto F.Cu round U18's top, which clears the B.Cu north of U20.
- `no_via_under.py o.json U20`: part 1. No router via under U20's body.
- `fanout.py`, `corridor.py`, `led12_corridor.json`: earlier trials, not used. `led_plan.py` replaces them.

What part 2 found:
- The neck between BT1's screw hole and AE1.1's 2 mm area holds 0.64 mm on In2. That fits LED4's three 0.12 mm lines or
  the 0.15 mm +3.3V track that ran there, not both.
  - That track was the top band's only +3.3V link to the rest of the plane. Without it the DC solver reports
    "LED1.1 is not joined". DRC shows the same thing as a single unconnected item.
  - Under the screw hole there is 0.22 mm between hole clearance and edge clearance. The pour cannot fill it (zone
    clearance 0.25, minimum width 0.25), but a 0.2 mm track fits.
- U20's top row is 0.4 mm pitch. Vias for six neighbouring pins need two rows. In this layout the rows are 0.15 mm apart
  (y 62.75/62.60): ring to hole between rows 0.427 mm, against 0.425 mm needed. LED3's lines then pass above the rows.
- Free In2 routing (part 1) cut the +3.3V plane into islands. Planned lanes that hug the notch and the board edges keep it
  whole, apart from the island-free strips the fill drops.

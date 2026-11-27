# Tools of the bend fixes (2026-11-26)

How `../../relayout_2026-11-26_bends2.json` was made (intake.md step 58). Starting board: 993c923e.

- `check_bends.py BOARD OUTDIR`: the bend checker one of the nine check agents wrote (read-only; writes
  `findings.csv`, `summary.txt`, `junctions3.csv` into OUTDIR). Beyond `../angles/angles.py` it reads:
  - a turn other than 0 or 45 degrees that stands inside a via's ring but not in its centre;
  - a 45-degree piece shorter than the track is wide between two bends, which looks like a square corner;
  - junctions of three or more ends away from pads and vias.
  A finding is `fix` when part of the corner shows beside the pad or via, `note` when 95 % or more lies under it.
  Its `TODAY` list names the nets routed on 2026-11-26: it only sets the `today` column.
- `bends_plan.py OUT.json`: the twelve redraws as a `../hand/hand.py` plan. Its docstring says what each one was.

Result on the board after step 58: turns to fix 0; short pieces to fix 1, the USB shell's track inside USB1.3 and
USB1.4, left as it is.

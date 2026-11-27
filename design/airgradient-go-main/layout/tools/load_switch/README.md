# Tools of the load switch step (2026-11-26)

`ls_finish.py BOARD` draws `../../relayout_2026-11-26_load_switch.json` (intake.md step 47) by hand on board 51c71991.
Its docstring says what moves and why.

Facts about this corner that cost time:
- No via fits under the R76/C89 column or under U25's west pads: U16 (the S12, on B.Cu) has large pads at x 146.62-149.12.
  Vias fit only in the rows between those pads: y 110.17-110.96 (pads 4 and 3) and y 112.71-113.50 (pads 3 and 2).
- In2 under U25 is Pack+. The +3.3V plane comes as far as x ~148.3 at y 110.5.
- PMID has a 0.5 mm In2 strip along y 114.4-114.85 under C50/R77, and a via there cuts it.

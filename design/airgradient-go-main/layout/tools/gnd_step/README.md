# Tools of the GND step (2026-11-25)

How `../../relayout_2026-11-25_gnd.json` was made; `relayout_2026-11-25_gnd.py` replays it. `run_gnd.sh DIR` runs the whole
step on a copy (DIR holds the start board, 080c786a, with its project files) from the scratch folder these files sat in;
the paths at its top name the routed board ccd19ab5 (`Reports/GO-v3-new-layout-2026-11-21/routed-board-2026-11-23/`).

| Script | Job |
|---|---|
| `gnd_open.py` | GND pads not joined to In1/In4, by KiCad's own connectivity (`GetConnectedItems` reaches a plane zone) |
| `gnd_copy.py` | ccd19ab5's GND leads, pad to first via, for pads whose part stands where it stood; no via in an inner power strip, none in a small pad |
| `prune_g.py` | `../epaper_router/prune.py` with the group from `GROUP`: copies that clash per DRC or hang on nothing go |
| `gnd_hand.py` | U4 (EPAD rows and gap vias, west-column spine), U17 (pins into the EP, out to the BMS via), U20 (pin 37, EP vias) |
| `gnd_obst2.py` | `../display_gnd/gnd_obst.py`, but only GND copper already joined to a plane counts as a target |
| `pad_via_rule7.py` | `../epaper_router/pad_via_rule.py` with 0.07 mm (0.05 plus the router grid) |
| `gnd_fix.py` | lead ends the router left at odd angles, loops, one via near VDD_BAK, one near a pad: redrawn |
| `gnd_checks.py` | pours' pieces and fill against the start, new vias against pads and inner power strips |

Traps met: (1) every GND track as a target let pads join copper that reached no plane; (2) a via copied from the routed board
cut PMID's In2 strip in two, which DRC does not report (the zone just fills around it): compare every zone's fill pieces;
(3) `apply_grp.py` joins the pad centre to the path start with the lead width: on fine pads that clashes, hence the 0.15 mm
second pass and `gnd_fix.py`; (4) `loops.py` names pads by number, so U4's nine EPAD pads (all '61') show as loops.

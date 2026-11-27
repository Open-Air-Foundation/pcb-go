# hand.py: hand routing by plan (2026-11-26)

`KPY hand.py check BOARD PLAN.json [...]` checks the clearances of a plan's new copper against the board. It writes
nothing. `KPY hand.py apply BOARD PLAN.json [...]` removes, draws, refills the zones and saves. The plan format is in the
docstring.

- New copper is unlocked and ungrouped. New vias are free vias.
- Remove entries match by net, layer and both end points within 0.002 mm, and a duplicate piece needs its own entry.
  Apply stops if one is not found.
- The check reads clearance, hole clearance, hole-to-hole and edge clearance as the board's rules set them (0.1/0.2/0.2/
  0.2 mm). It adds AE1's 2.0 mm on every layer (R-V3-31) and rule 7 (no via within 0.05 mm of a pad except at its centre).
- Zones are not obstacles. After apply, count each plane's pieces and run the DC solver. KiCad DRC stays the final word.
- In the LED step the check found every clearance problem before apply; DRC then agreed (0 new).

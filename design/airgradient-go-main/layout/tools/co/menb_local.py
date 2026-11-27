"""CO_MENB between R70.1 and U22.2 on In3 (2026-11-26; Tanapat: "ใช้ IN3 แทน"). usage: python3 menb_local.py OUT.json
- U22.2 is walled in on F.Cu by SCL's exit and pin 1's GND track, so it takes a via in its centre (B.Cu: MOSI 0.46 mm,
  BAT+_RS 0.2 mm; In2: CO_CE's diagonal 0.5 mm).
- R70.1 cannot take one (B.Cu VDD_BAK runs under it). A 0.15 mm F.Cu stub goes west to a via at (144.60, 104.60): VDD_BAK
  (B.Cu) 0.15 mm, VOUT's In2 diagonal 0.215 mm.
- In3 between them: west along y 102.5, then 45 degrees down to R70.1's via. It stays on the same side of ePaper BUSY's
  In3 diagonal as both ends, and 0.2 mm from CO_CE's via.
The other link, to U17.10, is not drawn: U17.10 has no way out on any layer (see the CO handoff)."""
import json, sys
plan = {"remove": [], "tracks": [], "vias": []}
plan["vias"] += [{"net": "/CO_MENB", "at": [149.11, 102.5], "d": 0.3, "drill": 0.15}, {"net": "/CO_MENB", "at": [144.6, 104.6], "d": 0.3, "drill": 0.15}]
plan["tracks"] += [{"net": "/CO_MENB", "layer": "In3.Cu", "w": 0.15, "pts": [[149.11, 102.5], [146.7, 102.5], [144.6, 104.6]]},
                   {"net": "/CO_MENB", "layer": "F.Cu", "w": 0.15, "pts": [[145.59, 104.9], [144.9, 104.9], [144.6, 104.6]]}]
json.dump(plan, open(sys.argv[1], "w"), indent=1)

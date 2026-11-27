"""Schematic ECO 2026-11-27 (R-V3-60): the page arranged again; no connection changes.
Tanapat: "จัดหน้า schematic ใหม่ทั้งหมดให้ดูง่าย อนุญาติให้ย้ายของเดิมได้".
usage: python3 sch_eco_2026-11-27_page_layout.py board.kicad_sch      (once, with the schematic closed in KiCad)
Before: one A2 sheet, 12 frames; CONTROLLER and POWER held most of the board each, three frames held notes only,
notes stood away from their circuits, and sch_lint.py counted 120 warnings (texts on parts, labels on pins).
After: one A1 sheet, 16 frames named by function, in four zones from left to right: power (USB-C input, charger,
battery with gauge and protection, power path and 3.3 V, +5 V switch, always-on 2.8 V, load switch and jumpers),
MCU (with expander, watchdog and buzzer, memory module), display with GNSS and LEDs, sensors with the CO read-out.
Each note stands by its circuit. A2 cannot hold this without the circuits lying inside one another's outline.
Three steps, each a tool in this folder:
1. sch_tidy_text.py --labels: net labels lying over the pin or part they are attached to are turned round.
2. sch_page_layout.py with sch_page_layout_2026-11-27.json: every island of the drawing (what is wired together)
   moves as one piece into its frame; old frames and titles go, new ones are drawn.
3. sch_tidy_text.py --fields: Reference and Value texts that overlapped something get a clear place.
Then sch_netlist_same.py compares the netlist with the one before: the script stops unless they are the same.
Not changed: the wiring inside each island, symbols (RD-16 findings are library drawings), the two off-grid points
(TP4, IO28 at SW2). The block specs in design/airgradient-go-main/blocks/ describe the old page: records only.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

here, sch = Path(__file__).parent, Path(sys.argv[1]).resolve()
assert not (sch.parent / ("~" + sch.name + ".lck")).exists(), "close the schematic in KiCad first"
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    for name in ("sym-lib-table", "fp-lib-table"):
        shutil.copy(sch.parent / name, d / name)
    a, b, c = d / "a.kicad_sch", d / "b.kicad_sch", d / sch.name
    run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True)
    run(here / "sch_tidy_text.py", sch, a, "--labels")
    run(here / "sch_page_layout.py", a, here / "sch_page_layout_2026-11-27.json", b)
    run(here / "sch_tidy_text.py", b, c, "--fields")
    run(here / "sch_netlist_same.py", sch, c)
    shutil.copy(c, sch)
print("written:", sch.name)

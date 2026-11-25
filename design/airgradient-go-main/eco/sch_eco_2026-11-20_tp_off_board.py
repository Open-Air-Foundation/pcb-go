"""Schematic ECO 2026-11-20 (R-V3-46): the 16 test points get 'exclude from board' (on_board no).

They were schematic-only already (no room on the board, review of 2026-11-11), but only because their
footprints had been left out: every 'Update PCB from Schematic' brought them back. With the flag the import
leaves them out and the board matches the schematic part for part.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys

path = sys.argv[1]
t = open(path).read()
changed = []
for ref in sorted(set(re.findall(r'\(reference "(TP\d+)"\)', t))):
    m = re.search(r'\(property "Reference" "%s"' % re.escape(ref), t)
    start = t.rfind("\n\t(symbol", 0, m.start())
    head = t[start:m.start()]
    if "(on_board no)" in head:
        continue
    if head.count("(on_board yes)") != 1:
        sys.exit(f"{ref}: on_board yes not found")
    t = t[:start] + head.replace("(on_board yes)", "(on_board no)") + t[m.start():]
    changed.append(ref)
if not changed:
    sys.exit("already applied")
open(path, "w").write(t)
print("off the board:", ", ".join(changed))

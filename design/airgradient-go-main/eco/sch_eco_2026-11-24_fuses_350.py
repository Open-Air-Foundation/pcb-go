"""Schematic ECO 2026-11-24 (R-V3-50): F1 and F2 BSMD1206-260-6V -> BSMD1206L-350 (BHFUSE, C960022), same 1206 land
(Tanapat: "ต้องการชาร์จที่ 2A แก้ fuse"). Why: the 2.6 A part holds 2.03 A at 50 C and 1.87 A at 60 C (BHFUSE BSMD1206
series rev 2025 p5), against 1.89 A input / 2.0 A cell current while charging on a board that warms 16 to 26 K; the 3.5 A
part holds 2.65 A at 50 C and 2.45 A at 60 C (BSMD1206L series rev 2025 p3).
Changes Value, Datasheet, Description and LCSC Part of both symbols, and the charger's input note.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import sys

path = sys.argv[1]
t = open(path).read()
if t.count('"BSMD1206-260-6V"') != 2:
    sys.exit("not applied: expected two symbols with value BSMD1206-260-6V, found %d" % t.count('"BSMD1206-260-6V"'))

pairs = [
    ('(property "Value" "BSMD1206-260-6V"', '(property "Value" "BSMD1206L-350"', 2),
    ('"https://lcsc.com/product-detail/Resettable-Fuses_BHFUSE_C976306.html"',
     '"https://lcsc.com/product-detail/Resettable-Fuses_BHFUSE_C960022.html"', 2),
    ('(property "LCSC Part" "C976306"', '(property "LCSC Part" "C960022"', 2),
    ('"PTC 2.6 A hold / 5.2 A trip, 6 V (R-V3-16)"', '"PTC 3.5 A hold / 7 A trip, 6 V, 2.45 A hold at 60 C (R-V3-16, R-V3-50)"', 1),
    ('"PTC 2.6 A hold / 5.2 A trip, 6 V, in the cell\'s minus lead (R-V3-42)"',
     '"PTC 3.5 A hold / 7 A trip, 6 V, 2.45 A hold at 60 C, in the cell\'s minus lead (R-V3-42, R-V3-50)"', 1),
    ("F1 BSMD1206-260-6V: hold 2.6 A at 25 C,\\n>= 2.1 A at 40 C; carries up to ~2.05 A.",
     "F1 BSMD1206L-350: hold 3.5 A at 25 C,\\n2.45 A at 60 C (R-V3-50); carries up to ~2.05 A.", 1),
]
for old, new, n in pairs:
    assert t.count(old) == n, (old, t.count(old))
    t = t.replace(old, new)
assert "C976306" not in t and "BSMD1206-260" not in t
open(path, "w").write(t)
print("applied: F1, F2 -> BSMD1206L-350 (C960022), note updated")

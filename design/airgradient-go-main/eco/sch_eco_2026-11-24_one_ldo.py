"""Schematic ECO 2026-11-24 (R-V3-49): U24 out; U9 (TPS7A0228, 2.8 V) is the one always-on LDO, for the GNSS backup and
the CO read-out (Tanapat: "ลบ u24 ออกแล้วใช้ u9 เป็น ldo ตัวเดียว"; then, asked: keep 2.8 V, move U9 to the CO block).

  - out: U24 (TPS7A2030, VDD_CO 3.0 V) with C84 and C85, their Pack+, VDD_CO and GND symbols, wires and junctions;
  - the eight remaining VDD_CO power symbols become VDD_BAK, so the CO block's supply pins join U9's output;
  - the CO block's note says where its supply now comes from.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys

path = sys.argv[1]
t = open(path).read()
if '(property "Reference" "U24"' not in t:
    sys.exit("already applied: U24 gone")


def block(s: str, start_pat: str, indent: str = "\n\t(symbol\n"):
    i = s.index(start_pat)
    a = s.rindex(indent, 0, i + len(indent))
    depth, k, instr, esc = 0, a + 1, False, False
    while True:
        ch = s[k]
        if instr:
            esc = (ch == "\\") and not esc
            if ch == '"' and not esc:
                instr = False
        elif ch == '"':
            instr = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return a, k + 1
        k += 1


for ref in ("U24", "C84", "C85", "#PWR106", "#PWR102", "#PWR108", "#PWR107", "#PWR105"):
    a, b = block(t, '(property "Reference" "%s"' % ref)
    t = t[:a] + t[b:]
n = 0
for a_, b_ in (("317.5 354.33", "304.8 354.33"), ("335.28 349.25", "335.28 346.71"), ("317.5 346.71", "304.8 346.71"),
               ("317.5 349.25", "317.5 354.33"), ("335.28 344.17", "337.82 344.17"), ("335.28 349.25", "342.9 349.25")):
    m = re.search(r"\n\t\(wire\n\t\t\(pts\n\t\t\t\(xy %s\) \(xy %s\)\n\t\t\)(?:.|\n)*?\n\t\)" % (re.escape(a_), re.escape(b_)), t)
    assert m, (a_, b_)
    t = t[:m.start()] + t[m.end():]
    n += 1
for xy in ("304.8 346.71", "342.9 349.25", "335.28 349.25", "304.8 354.33"):
    m = re.search(r"\n\t\(junction\n\t\t\(at %s\)(?:.|\n)*?\n\t\)" % re.escape(xy), t)
    assert m, xy
    t = t[:m.start()] + t[m.end():]
    n += 1
renamed = len(re.findall(r'\(property "Value" "VDD_CO"', t))
assert renamed == 8, renamed
t = t.replace('(property "Value" "VDD_CO"', '(property "Value" "VDD_BAK"')
old = "CO AFE (R-V3-17, 24, 26), not fitted\\nU24: VDD_CO 3.0 V from Pack+, always on\\nU22 0x48: TIA 120k, zero 20 % of VDD_CO"
new = "CO AFE (R-V3-17, 24, 26, 49), not fitted\\nSupply: VDD_BAK 2.8 V from U9, always on\\nU22 0x48: TIA 120k, zero 20 % of VDD_BAK"
assert t.count(old) == 1
t = t.replace(old, new)
assert '"VDD_CO"' not in t
open(path, "w").write(t)
print("applied: U24, C84, C85 and 5 symbols out, %d wires/junctions out, %d VDD_CO symbols now VDD_BAK" % (n, renamed))

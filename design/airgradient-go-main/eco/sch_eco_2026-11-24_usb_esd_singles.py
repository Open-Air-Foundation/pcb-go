"""Schematic ECO 2026-11-24 (R-V3-48): U21 (TPD2E2U06, both USB lines in one SOT-553) becomes one ESD diode per line,
D7 on USB_D+ and D8 on USB_D-, TI TPD1E05U06DPYR (C436349, X1SON-2 0.6 x 1 mm), so the pair can run coupled past them.

Tanapat, 2026-11-24: "เปลี่ยน U21 เป็น diode แยกแต่ละตัว diffpair จะได้วิ่งคู่กันได้ดีขึ้น". Part chosen after the comparison
in requirements.md R-V3-48 (the first choice, Vishay VBUS05N1-DD1, is bidirectional and clamps about +-33 V at 16 A).
Datasheet: documents/peripherals/TI_TPD1E05U06_usb-esd_SLVSBO7O.pdf, pin 1 I/O, pin 2 GND (Table 4-1, p3).

  - out: U21, its two no-connect flags (pins 1 and 2), its library symbol;
  - in:  D7 at (106.68, 77.47), I/O on the end of the USB_D+ wire (now to x 106.68), GND to a PGND symbol;
         D8 at (96.52, 72.39), I/O on the end of the USB_D- wire (now to x 96.52), GND to U21's PGND symbol, moved.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys
import uuid
from pathlib import Path

path = sys.argv[1]
t = open(path).read()
if '(reference "D7")' in t:
    sys.exit("already applied: D7 present")
ROOT = "/63bfc1c7-4623-455a-8f83-dca1d491c7db"
KICAD_SYM = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/Power_Protection.kicad_sym")
U = lambda: str(uuid.uuid4())


def block(s: str, start_pat: str, indent: str = "\n\t(symbol\n"):
    """(start, end) of the top-level item that holds start_pat."""
    i = s.index(start_pat)
    a = s.rindex(indent, 0, i + len(indent))
    depth, k = 0, a + 1
    instr = esc = False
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


def shift_at(text: str, dx: float, dy: float) -> str:
    return re.sub(r"\(at ([-\d.]+) ([-\d.]+)", lambda m: "(at %s %s" % (fmt(float(m.group(1)) + dx), fmt(float(m.group(2)) + dy)), text)


def fmt(v: float) -> str:
    return ("%.4f" % v).rstrip("0").rstrip(".")


# --- U21 and its no-connects out
a, b = block(t, '(property "Reference" "U21"')
u21 = t[a:b]
t = t[:a] + t[b:]
for x, y in ((109.22, 77.47), (109.22, 82.55)):
    m = re.search(r"\n\t\(no_connect\n\t\t\(at %s %s\)\n\t\t\(uuid \"[^\"]+\"\)\n\t\)" % (re.escape(fmt(x)), re.escape(fmt(y))), t)
    assert m, ("no_connect", x, y)
    t = t[:m.start()] + t[m.end():]
# --- wires to the new pins
for old, new in (("(xy 93.98 77.47) (xy 91.44 77.47)", "(xy 96.52 77.47) (xy 91.44 77.47)"),
                 ("(xy 93.98 82.55) (xy 91.44 82.55)", "(xy 106.68 82.55) (xy 91.44 82.55)")):
    assert t.count(old) == 1, old
    t = t.replace(old, new)
# --- U21's PGND symbol moves to D8's GND pin; a copy of it for D7
a, b = block(t, '(property "Reference" "#PWR0173"')
pgnd = t[a:b]
t = t[:a] + shift_at(pgnd, 0, 72.39 - 87.63) + t[b:]
used = [int(n) for n in re.findall(r'\(reference "#PWR(\d+)"\)', t)]
ref = "#PWR%04d" % (max(used) + 1)
new_pgnd = shift_at(pgnd, 111.76 - 101.6, 77.47 - 87.63).replace('"#PWR0173"', '"%s"' % ref)
new_pgnd = re.sub(r'\(uuid "[^"]+"\)', lambda m: '(uuid "%s")' % U(), new_pgnd)


# --- D7, D8 from U21's text: same field set, the TI part's values
def diode(refdes: str, x: float, y: float) -> str:
    s = u21
    s = s.replace('(lib_id "Power_Protection:TPD2E2U06DRL")', '(lib_id "Power_Protection:TPD1E05U06DPY")')
    s = shift_at(s, x - 101.6, y - 80.01)
    s = re.sub(r'(\(property "Reference" ")U21("\s*\(at )[-\d.]+ [-\d.]+', r"\g<1>%s\g<2>%s %s" % (refdes, fmt(x - 2.54), fmt(y - 3.175)), s)
    s = re.sub(r'(\(property "Value" ")TPD2E2U06DRLR("\s*\(at )[-\d.]+ [-\d.]+', r"\g<1>TPD1E05U06DPYR\g<2>%s %s" % (fmt(x + 1.27), fmt(y - 3.175)), s)
    s = s.replace('"Package_TO_SOT_SMD:SOT-553"', '"Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm"')
    s = s.replace('"http://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf"', '"https://www.ti.com/lit/ds/symlink/tpd1e05u06.pdf"')
    s = s.replace('(property "Description" "TPD2E2U06DRLR"', '(property "Description" "1-line USB ESD, unidirectional, 0.42 pF, 5.5 V, X1SON-2"')
    s = s.replace('"C1972959"', '"C436349"')
    s = re.sub(r'\n\t\t\(pin "[345]"\n\t\t\t\(uuid "[^"]+"\)\n\t\t\)', "", s)
    s = s.replace('(reference "U21")', '(reference "%s")' % refdes)
    s = re.sub(r'\(uuid "[^"]+"\)', lambda m: '(uuid "%s")' % U(), s)
    assert s.count('(pin "') == 2 and '"U21"' not in s, refdes
    return s


at = t.index("\n\t(sheet_instances")
t = t[:at] + diode("D7", 106.68, 77.47) + diode("D8", 96.52, 72.39) + new_pgnd + t[at:]
# --- library symbols: TPD2E2U06DRL out, TPD1E05U06DPY in (from KiCad's library, one tab deeper)
a, b = block(t, '(symbol "Power_Protection:TPD2E2U06DRL"', "\n\t\t(symbol ")
lib = KICAD_SYM.read_text()
la, lb = block(lib, '(symbol "TPD1E05U06DPY"\n', "\n\t(symbol ")
sym = lib[la:lb].replace('(symbol "TPD1E05U06DPY"\n', '(symbol "Power_Protection:TPD1E05U06DPY"\n', 1)
sym = sym.replace("\n", "\n\t")
t = t[:a] + sym + t[b:]
assert '"Power_Protection:TPD2E2U06DRL"' not in t
open(path, "w").write(t)
print("applied: U21 out; D7 (USB_D+), D8 (USB_D-) TPD1E05U06DPYR in; %s added" % ref)

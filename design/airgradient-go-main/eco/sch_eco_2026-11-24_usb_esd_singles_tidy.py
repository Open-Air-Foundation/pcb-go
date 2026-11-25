"""Drawing tidy after sch_eco_2026-11-24_usb_esd_singles.py (R-V3-48): Tanapat showed D8's PGND text on top of D7's
reference and value, and D7's value running into U4's pin labels. Nothing changes electrically; the uuids stay, so the
board's links to D7/D8 hold.

D7 and D8 turn a quarter (I/O pin from the left, GND pin down), one above the other at x 97.79: D8 on USB_D- at y 72.39,
D7 on USB_D+ at y 88.9 (its label below R11's value). Each label sits 2.54 mm left of its pin, each PGND symbol under its diode, reference and value
to the right (they end at x 118.4, short of the pin labels from x 120.6).
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys

path = sys.argv[1]
t = open(path).read()
if "(at 97.79 88.9 270)" in t:
    sys.exit("already applied")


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


def fmt(v: float) -> str:
    return ("%.4f" % v).rstrip("0").rstrip(".")


def shift_at(text: str, dx: float, dy: float) -> str:
    return re.sub(r"\(at ([-\d.]+) ([-\d.]+)", lambda m: "(at %s %s" % (fmt(float(m.group(1)) + dx), fmt(float(m.group(2)) + dy)), text)


def edit(ref: str, fn):
    global t
    a, b = block(t, '(property "Reference" "%s"' % ref)
    t = t[:a] + fn(t[a:b]) + t[b:]


def diode(x: float, y: float):
    def fn(s: str) -> str:
        s = re.sub(r"\n\t\t\(at [-\d.]+ [-\d.]+ 0\)", "\n\t\t(at %s %s 270)" % (fmt(x), fmt(y)), s, count=1)
        # every field to the symbol's centre first; reference and value then to the right, horizontal on the sheet
        # (a field's angle is drawn turned by the symbol's quarter turn, so 90 here reads level), left-justified
        s = re.sub(r'(\(property "[^"]+" "[^"]*"\s*\(at )[-\d.]+ [-\d.]+ [-\d.]+', lambda m: "%s%s %s 0" % (m.group(1), fmt(x), fmt(y)), s)
        for name, yy in (("Reference", y - 1.27), ("Value", y + 1.27)):
            s = re.sub(r'(\(property "%s" "[^"]*"\s*\(at )[-\d.]+ [-\d.]+ 0\)' % name, lambda m: "%s%s %s 90)" % (m.group(1), "101.6", fmt(yy)), s)
            i = s.index('(property "%s"' % name)
            e = s.index("(effects", i)
            f = s.index("\n\t\t\t)", e)
            body = s[e:f]
            if "(justify" not in body:
                s = s[:f] + "\n\t\t\t\t(justify left)" + s[f:]
        return s
    return fn


edit("D8", diode(97.79, 72.39))
edit("D7", diode(97.79, 88.9))
edit("#PWR0173", lambda s: shift_at(s, 97.79 - 101.6, 77.47 - 72.39))
edit("#PWR0184", lambda s: shift_at(s, 97.79 - 111.76, 93.98 - 77.47))
for old, new in (("(xy 96.52 77.47) (xy 91.44 77.47)", "(xy 92.71 72.39) (xy 90.17 72.39)"),
                 ("(xy 106.68 82.55) (xy 91.44 82.55)", "(xy 92.71 88.9) (xy 90.17 88.9)"),
                 ('(label "USB_D-"\n\t\t(at 91.44 77.47 180)', '(label "USB_D-"\n\t\t(at 90.17 72.39 180)'),
                 ('(label "USB_D+"\n\t\t(at 91.44 82.55 180)', '(label "USB_D+"\n\t\t(at 90.17 88.9 180)')):
    assert t.count(old) == 1, old
    t = t.replace(old, new)
open(path, "w").write(t)
print("tidied: D8 (97.79, 72.39), D7 (97.79, 88.9), both turned 270; labels, wires and PGND symbols moved")

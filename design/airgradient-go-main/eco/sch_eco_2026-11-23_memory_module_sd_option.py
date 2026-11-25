"""Schematic ECO 2026-11-23, after sch_eco_2026-11-23_memory_module.py (R-V3-47, option B): a microSD socket still fits.

Tanapat chose to keep the land usable for a TF-CARD XG8P socket instead of the module. The module's symbol got pins 1 (DAT2)
and 8 (DAT1), its footprint pads 1 and 8 without paste, so the Memory module frame is drawn again:
  - U26 with its new pin places (the embedded library symbol is refreshed), the same nets as before, plus SD_DAT2 and SD_DAT1;
  - not fitted, for a socket only: R3 100K on NAND CS (IO7 must not float, MINI-1 v1.4 sec. 4.4 p19), R54 and R58 10K on
    DAT2 and DAT1 (SD pull-ups), C71 0.1 uF and C42 1 uF at the socket's VDD. With the module fitted none of them is needed:
    it carries its own pull-ups and decoupling. Refs and values as before R-V3-47.
Text-level edit with the schematic closed in KiCad:  python3 <this file> board.kicad_sch
It clears the frame and draws it again, so it may run more than once."""
import re
import sys
import uuid
from pathlib import Path

path = sys.argv[1]
t = open(path).read()
if '(reference "U26")' not in t:
    sys.exit("run sch_eco_2026-11-23_memory_module.py first")
ROOT = "/63bfc1c7-4623-455a-8f83-dca1d491c7db"
LIB_SYM = Path(__file__).resolve().parents[3] / "libraries/airgradient-go-memory/airgradient-go-memory.kicad_sym"
U = lambda: str(uuid.uuid4())
BOX = (421, 246, 545, 300)


def block(s: str, start: int) -> int:
    """index one past the parenthesis that closes the one at start, strings skipped"""
    depth, instr, esc = 0, False, False
    for k in range(start, len(s)):
        ch = s[k]
        if instr:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                instr = False
            continue
        if ch == '"':
            instr = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return k + 1
    raise ValueError("unbalanced")


def top_items(s: str):
    root = s.index("(kicad_sch")
    out, k = [], root + 1
    end = block(s, root) - 1
    while True:
        k = s.find("(", k)
        if k < 0 or k >= end:
            return out
        e = block(s, k)
        out.append((k, e))
        k = e


# 1. the embedded GO_Memory_Module from the library (pins 1 and 8 added, pins laid out again)
lib = open(LIB_SYM).read()
a = lib.index('\t(symbol "GO_Memory_Module"')
emb = lib[a:block(lib, a)].replace('(symbol "GO_Memory_Module"', '(symbol "airgradient-go-memory:GO_Memory_Module"', 1)
emb = "\n".join("\t" + ln if ln else ln for ln in emb.split("\n"))
a = t.index('(symbol "airgradient-go-memory:GO_Memory_Module"')
t = t[:a] + emb.lstrip("\t") + t[block(t, a):]

# 2. clear the Memory module frame but its texts
inside = lambda x, y: BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]
cut = []
for a, b in top_items(t):
    item = t[a:b]
    kind = item[1:].split(None, 1)[0]
    if kind == "wire":
        pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy ([\d.\-]+) ([\d.\-]+)\)", item)]
        if pts and all(inside(*p) for p in pts):
            cut.append((a, b))
    elif kind in ("symbol", "junction", "label", "no_connect"):
        at = re.search(r"\(at ([\d.\-]+) ([\d.\-]+)", item)
        if at and inside(float(at.group(1)), float(at.group(2))):
            ref = re.search(r'\(reference "([^"]+)"\)', item)
            if kind == "symbol" and not (ref.group(1) in ("U26", "R3", "R54", "R58", "C71", "C42") or ref.group(1).startswith("#PWR")):
                sys.exit(f"{ref.group(1)} in the frame, not expected")
            cut.append((a, b))
for a, b in reversed(cut):
    t = t[:t.rfind("\n", 0, a)] + t[b:]
print(f"cleared {len(cut)} items in the Memory module frame")


def n(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def prop(name, val, x, y, hide=False, justify=None):
    h = "\n\t\t\t(hide yes)" if hide else ""
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    return (f'\t\t(property "{name}" "{val}"\n\t\t\t(at {n(x)} {n(y)} 0){h}\n\t\t\t(show_name no)\n'
            f'\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t\t){j}\n\t\t\t)\n\t\t)\n')


def symbol(lib_id, ref, x, y, props, pins, dnp=False):
    s = (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {n(x)} {n(y)} 0)\n\t\t(unit 1)\n\t\t(body_style 1)\n'
         f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n'
         f'\t\t(dnp {"yes" if dnp else "no"})\n\t\t(uuid "{U()}")\n')
    s += "".join(props)
    for p in pins:
        s += f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
    s += (f'\t\t(instances\n\t\t\t(project "airgradient-go-main"\n\t\t\t\t(path "{ROOT}"\n'
          f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return s


pwr = iter(range(175, 199))


def power(kind, x, y):
    ref = f"#PWR0{next(pwr)}"
    if kind == "+3.3V":
        return symbol("power:VDD", ref, x, y, [prop("Reference", ref, x, y + 3.81, hide=True), prop("Value", "+3.3V", x + 1.524, y - 2.286, justify="left"),
                                              prop("Footprint", "", x, y, hide=True), prop("Datasheet", "", x, y, hide=True),
                                              prop("Description", 'Power symbol creates a global label with name \\"VDD\\"', x, y, hide=True)], ["1"])
    return symbol("power:Earth", ref, x, y, [prop("Reference", ref, x, y + 6.35, hide=True), prop("Value", "PGND", x + 2.54, y + 1.27, justify="left"),
                                            prop("Footprint", "", x, y, hide=True), prop("Datasheet", "", x, y, hide=True),
                                            prop("Description", 'Power symbol creates a global label with name \\"Earth\\"', x, y, hide=True)], ["1"])


def wire(a, b):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {n(a[0])} {n(a[1])}) (xy {n(b[0])} {n(b[1])})\n\t\t)\n\t\t(stroke\n'
            f'\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def label(name, x, y, rot):
    j = "right bottom" if rot == 180 else "left bottom"
    return (f'\t(label "{name}"\n\t\t(at {n(x)} {n(y)} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


PARTS = {   # value, footprint, LCSC, datasheet: the parts as they were before R-V3-47
    "10K": ("Resistor_SMD:R_0402_1005Metric", "C327797", "https://lcsc.com/product-detail/Others_Huaxin-S-T-MR04X1002FTL_C327797.html"),
    "100K": ("Resistor_SMD:R_0402_1005Metric", "C60491", "https://lcsc.com/product-detail/Chip-Resistor-Surface-Mount_100KR-1003-1_C60491.html"),
    "0.1uF/25V": ("Capacitor_SMD:C_0402_1005Metric", "C100072", "https://www.lcsc.com/product-detail/C100072.html"),
    "1uF/50V": ("Capacitor_SMD:C_0402_1005Metric", "C7500380", "https://www.lcsc.com/product-detail/C7500380.html"),
}


def passive(lib_id, ref, value, x, y, desc):
    fp, lcsc, ds = PARTS[value]
    return symbol(lib_id, ref, x, y, [prop("Reference", ref, x + 2.54, y - 1.27, justify="left"),
                                      prop("Value", value, x + 2.54, y + 1.27, justify="left"),
                                      prop("Footprint", fp, x, y, hide=True), prop("Datasheet", ds, x, y, hide=True),
                                      prop("Description", desc, x, y, hide=True), prop("LCSC Part", lcsc, x, y, hide=True)],
                  ["1", "2"], dnp=True)


# 3. U26 and its labels; pins from sch_writer info (y down): /CS, CLK, DI at x-10.16 y-5.08/-2.54/0, DO, DAT2, DAT1 at
#    x+10.16 y-5.08/0/+2.54, VDD y-15.24, GND y+15.24
X, Y = 500.38, 271.78
L, R = X - 10.16, X + 10.16
new = [symbol("airgradient-go-memory:GO_Memory_Module", "U26", X, Y, [
           prop("Reference", "U26", X + 1.27, Y - 16.51, justify="left"),
           prop("Value", "GO_Memory_Module", X + 1.27, Y + 16.51, justify="left"),
           prop("Footprint", "airgradient-go-memory:GO_Memory_Module_Land", X, Y, hide=True),
           prop("Datasheet", "", X, Y, hide=True),
           prop("Description", "GO memory module: W25N512GV 512 Mbit SPI NAND on a castellated board over TF1's land "
                               "(PCB/airgradient-go-memory, R-V3-47); a microSD socket fits the same land", X, Y, hide=True)],
           ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"])]
for name, dy in (("NAND CS", -5.08), ("NAND SCLK", -2.54), ("NAND MOSI", 0.0)):
    new += [wire((L, Y + dy), (L - 7.62, Y + dy)), label(name, L - 7.62, Y + dy, 180)]
for name, dy in (("NAND MISO", -5.08), ("SD_DAT2", 0.0), ("SD_DAT1", 2.54)):
    new += [wire((R, Y + dy), (R + 7.62, Y + dy)), label(name, R + 7.62, Y + dy, 0)]
new += [wire((X, Y - 15.24), (X, Y - 20.32)), power("+3.3V", X, Y - 20.32),
        wire((X, Y + 15.24), (X, Y + 20.32)), power("PGND", X, Y + 20.32)]

# 4. for a microSD socket only, not fitted: standing parts, pin 1 up (Device:R / Device:C, pins at y -/+3.81)
TOP = 256.54
for ref, lib_id, value, x, below, desc in (
        ("R3", "Device:R", "100K", 434.34, "NAND CS", "NAND CS pull-up for a microSD socket: IO7 must not float (MINI-1 v1.4 sec. 4.4 p19); the module has its own"),
        ("C71", "Device:C", "0.1uF/25V", 444.5, None, "microSD socket VDD decoupling; the module has its own"),
        ("C42", "Device:C", "1uF/50V", 459.74, None, "microSD socket VDD decoupling; the module has its own")):
    new += [passive(lib_id, ref, value, x, TOP, desc), power("+3.3V", x, TOP - 3.81),
            wire((x, TOP + 3.81), (x, TOP + 6.35))]
    new += [label(below, x, TOP + 6.35, 0)] if below else [power("PGND", x, TOP + 6.35)]
BOT = 284.48
for ref, x, net in (("R54", 523.24, "SD_DAT2"), ("R58", 535.94, "SD_DAT1")):
    new += [passive("Device:R", ref, "10K", x, BOT, f"{net} pull-up for a microSD socket (not on the module)"),
            power("+3.3V", x, BOT - 3.81), wire((x, BOT + 3.81), (x, BOT + 6.35)), label(net, x, BOT + 6.35, 0)]

# 5. the note says what is fitted
NOTE = ('(text "Memory module U26 (R-V3-47): W25N512GV with its\\n0.1 uF + 1 uF and 100K pull-ups (/CS, /WP, /HOLD)\\n'
        'on the module (PCB/airgradient-go-memory), soldered on\\nTF1\'s land; SPI through R64, R66, R67 (33R), /CS on IO7.\\n'
        'For a microSD socket instead: fit R3, R54, R58, C71, C42."')
t = re.sub(r'\(text "Memory module U26 \(R-V3-47\)[^"]*"', lambda m: NOTE, t, count=1)
i = t.rfind("\n\t(sheet_instances")
t = t[:i] + "\n" + "".join(new) + t[i:]
open(path, "w").write(t)
print("U26 redrawn; R3, R54, R58, C71, C42 added, not fitted")

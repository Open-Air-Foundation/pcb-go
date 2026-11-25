"""Schematic ECO 2026-11-23 (R-V3-47): the NAND goes onto the memory module, which takes TF1's place.

The memory module (PCB/airgradient-go-memory: W25N512GV with its 0.1 uF + 1 uF and 100K pull-ups on /CS, /WP, /HOLD) is
soldered by its castellations onto TF1's land. On the main board:
  - out: U1 W25N512GV, C15, C19, R2, R3, R14 (now on the module), U2 ZDSD512 and C14, C18 (its unfitted alternative),
    TF1 with R50 to R58, C42, C71 (the unfitted microSD socket and its parts);
  - in:  U26 GO_Memory_Module (airgradient-go-memory:GO_Memory_Module_Land, TF1's land) on the NAND bus directly:
    /CS on NAND CS (IO7), DI on NAND MOSI, CLK on NAND SCLK, DO on NAND MISO, after R64/R66/R67 (33R, kept: review F7);
  - U17 P6 (SD_CS, only ever wired to R53) gets a no-connect flag.
Everything inside the NAND frame (x 15-125, y 110-195) and the SD Card frame (x 421-545, y 246-300) is removed but the
frames and texts; the SD Card frame title becomes the module's.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys
import uuid
from pathlib import Path

path = sys.argv[1]
t = open(path).read()
if '(reference "U26")' in t:
    sys.exit("already applied: U26 present")
ROOT = "/63bfc1c7-4623-455a-8f83-dca1d491c7db"
LIB_SYM = Path(__file__).resolve().parents[3] / "libraries/airgradient-go-memory/airgradient-go-memory.kicad_sym"
U = lambda: str(uuid.uuid4())
GONE = {"U1", "U2", "TF1", "C14", "C15", "C18", "C19", "C42", "C71", "R2", "R3", "R14",
        "R50", "R51", "R52", "R53", "R54", "R55", "R56", "R57", "R58"}
NAND_BOX, SD_BOX = (15, 110, 125, 195), (421, 246, 545, 300)


def top_items(s: str):
    """(start, end) of every item one level inside the root (kicad_sch ...), parentheses in strings skipped."""
    out, depth, start, instr, esc = [], 0, None, False, False
    for k, ch in enumerate(s):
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
            if depth == 2:
                start = k
        elif ch == ")":
            if depth == 2:
                out.append((start, k + 1))
            depth -= 1
    return out


def inside(box, x, y):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def removable(item: str):
    kind = item[1:].split(None, 1)[0]
    if kind == "wire":
        pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy ([\d.\-]+) ([\d.\-]+)\)", item)]
        return any(all(inside(b, *p) for p in pts) for b in (NAND_BOX, SD_BOX))
    if kind in ("symbol", "junction", "label", "no_connect"):
        at = re.search(r"\(at ([\d.\-]+) ([\d.\-]+)", item)
        x, y = float(at.group(1)), float(at.group(2))
        if not any(inside(b, x, y) for b in (NAND_BOX, SD_BOX)):
            return False
        if kind == "symbol":
            ref = re.search(r'\(reference "([^"]+)"\)', item).group(1)
            if not (ref in GONE or ref.startswith("#PWR")):
                sys.exit(f"{ref} stands in a box but is not on the list")
        return True
    return False


spans = top_items(t)
cut = [(a, b) for a, b in spans if removable(t[a:b])]
refs = sorted(set(re.findall(r'\(reference "([A-Z]+\d+)"\)', "".join(t[a:b] for a, b in cut))))
if set(refs) != GONE:
    sys.exit(f"removed refs differ from the list: {sorted(set(refs) ^ GONE)}")
for a, b in reversed(cut):
    line_start = t.rfind("\n", 0, a)
    t = t[:line_start] + t[b:]
print(f"removed {len(cut)} items: {', '.join(refs)} and their wires, labels and power symbols")

# U17 P6: the SD_CS label and its wire from the pin end (236.22, 189.23) give way to a no-connect flag
P6 = (236.22, 189.23)
lab = re.search(r'\n\t\(label "SD_CS"\n\t\t\(at 247\.65 189\.23 180\)', t)
if not lab:
    sys.exit("SD_CS label at U17 P6 not found")
end = t.index("\n\t)\n", lab.start() + 1) + 3
t = t[:lab.start()] + t[end:]
wires = [(a, b) for a, b in top_items(t) if t[a:b].startswith("(wire")
         and all(abs(float(y) - P6[1]) < 0.01 and P6[0] - 0.01 <= float(x) <= 247.66
                 for x, y in re.findall(r"\(xy ([\d.\-]+) ([\d.\-]+)\)", t[a:b]))]
if not wires:
    sys.exit("wire from U17 P6 to SD_CS not found")
for a, b in reversed(wires):
    t = t[:t.rfind("\n", 0, a)] + t[b:]


def prop(name, val, x, y, hide=False, justify=None):
    h = "\n\t\t\t(hide yes)" if hide else ""
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    return (f'\t\t(property "{name}" "{val}"\n\t\t\t(at {x} {y} 0){h}\n\t\t\t(show_name no)\n'
            f'\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t\t){j}\n\t\t\t)\n\t\t)\n')


def symbol(lib_id, ref, x, y, props, pins):
    s = (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {x} {y} 0)\n\t\t(unit 1)\n\t\t(body_style 1)\n'
         f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n'
         f'\t\t(dnp no)\n\t\t(uuid "{U()}")\n')
    s += "".join(props)
    for p in pins:
        s += f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
    s += (f'\t\t(instances\n\t\t\t(project "airgradient-go-main"\n\t\t\t\t(path "{ROOT}"\n'
          f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return s


def power(lib_id, value, desc, ref, x, y):
    return symbol(lib_id, ref, x, y, [prop("Reference", ref, x, y + 3.81, hide=True),
                                       prop("Value", value, x + 1.524, y - 2.286 if "VDD" in lib_id else y + 1.27, justify="left"),
                                       prop("Footprint", "", x, y, hide=True), prop("Datasheet", "", x, y, hide=True),
                                       prop("Description", desc, x, y, hide=True)], ["1"])


def wire(a, b):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})\n\t\t)\n\t\t(stroke\n'
            f'\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def label(name, x, y, rot):
    j = "right bottom" if rot == 180 else "left bottom"
    return (f'\t(label "{name}"\n\t\t(at {x} {y} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def text(s, x, y):
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n'
            f'\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def no_connect(x, y):
    return f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{U()}")\n\t)\n'


# the module's symbol, embedded as KiCad embeds library symbols
lib = open(LIB_SYM).read()
a = lib.index('\t(symbol "GO_Memory_Module"')
d, k = 0, a
while True:
    if lib[k] == "(":
        d += 1
    elif lib[k] == ")":
        d -= 1
        if d == 0:
            break
    k += 1
emb = lib[a:k + 1].replace('(symbol "GO_Memory_Module"', '(symbol "airgradient-go-memory:GO_Memory_Module"', 1)
emb = "\n".join("\t" + ln if ln else ln for ln in emb.split("\n"))
ls = t.index("(lib_symbols")
t = t[:ls] + "(lib_symbols\n" + emb + t[ls + len("(lib_symbols"):]

# U26 where TF1 stood; pins (sch_writer info): /CS, CLK, DI on the left at x-10.16, DO right, VDD top, GND bottom
X, Y = 500.38, 269.24
L, R = X - 10.16, X + 10.16
new = [symbol("airgradient-go-memory:GO_Memory_Module", "U26", X, Y, [
           prop("Reference", "U26", X + 1.27, Y - 13.97, justify="left"),
           prop("Value", "GO_Memory_Module", X + 1.27, Y + 13.97, justify="left"),
           prop("Footprint", "airgradient-go-memory:GO_Memory_Module_Land", X, Y, hide=True),
           prop("Datasheet", "", X, Y, hide=True),
           prop("Description", "GO memory module: W25N512GV 512 Mbit SPI NAND on a castellated board over TF1's land "
                               "(PCB/airgradient-go-memory, R-V3-47)", X, Y, hide=True)],
           ["2", "3", "4", "5", "6", "7", "9", "10", "11", "12"]),
       wire((L, Y - 2.54), (L - 7.62, Y - 2.54)), label("NAND CS", L - 7.62, Y - 2.54, 180),
       wire((L, Y), (L - 7.62, Y)), label("NAND SCLK", L - 7.62, Y, 180),
       wire((L, Y + 2.54), (L - 7.62, Y + 2.54)), label("NAND MOSI", L - 7.62, Y + 2.54, 180),
       wire((R, Y - 2.54), (R + 7.62, Y - 2.54)), label("NAND MISO", R + 7.62, Y - 2.54, 0),
       wire((X, Y - 12.7), (X, Y - 17.78)),
       power("power:VDD", "+3.3V", 'Power symbol creates a global label with name \\"VDD\\"', "#PWR0175", X, Y - 17.78),
       wire((X, Y + 12.7), (X, Y + 17.78)),
       power("power:Earth", "PGND", 'Power symbol creates a global label with name \\"Earth\\"', "#PWR0176", X, Y + 17.78),
       no_connect(*P6),
       text("Memory module U26 (R-V3-47): W25N512GV with its\n0.1 uF + 1 uF and 100K pull-ups (/CS, /WP, /HOLD)\non the module (PCB/airgradient-go-memory),\nsoldered on TF1's land. SPI through R64, R66,\nR67 (33R); /CS on IO7. microSD parts removed.", 428.0, 289.56),
       text("NAND moved to the memory module U26 (Memory module frame, R-V3-47).", 25.0, 150.0)]
t = t.replace('(text "SD Card"', '(text "Memory module"', 1)
i = t.rfind("\n\t(sheet_instances")
t = t[:i] + "\n" + "".join(new) + t[i:]
open(path, "w").write(t)
print("U26 placed at", (X, Y), "; U17 P6 no-connect")

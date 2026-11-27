"""Move some of the titled frames of a one-sheet schematic into sub-sheets, and bring the board along.
usage: python3 sch_split_sheets.py FLAT.kicad_sch SHEETS.json OUT_DIR BOARD_IN.kicad_pcb BOARD_OUT.kicad_pcb RENAMES.csv
Needs kisch.py of the schematic-design skill and kicad-cli. Run with schematic and board closed in KiCad.
SHEETS.json maps the title of each frame that leaves to its sheet's name: {"LED DRIVER AND LEDS": "LEDs", ...}; the
file is the name in lower case (leds.kicad_sch). The frames not named stay on the sheet, which becomes the root and
keeps FLAT's name; OUT_DIR may be FLAT's folder. The root gets a box for each new sheet where its frame stood:
lay the page out again afterwards (sch_page_layout.py knows a sheet box as the piece "sheet:Name").

Schematic:
- Everything inside a named frame goes to that frame's sheet, moved as a whole; nothing in it is redrawn and every
  label stays the local label it was. The frame's title is the page heading. The page is the smallest of A4, A3, A2
  that holds it clear of the title block.
- A label name that such a sheet shares with the rest (the root or another sheet) is a port of the sheet: at the
  page's left a hierarchical label, a short wire and a local label of that name, which joins the sheet's other
  labels of that name. On the root the sheet's box has a pin of that name with a label on it, which joins the
  root's labels of that name, so the net is still called /NAME.
- A label name used inside one new sheet only is not a port. KiCad then calls its net /Sheet/NAME.
- A label whose net is a power net in the flat netlist (label and power symbol of one name on one wire: PMID,
  Pack+) gets a global label in the port column instead, so the net keeps its global name on every sheet. Power
  symbols are global already.
- Symbols keep their identifiers; their instance path gets the sheet in it.
Board (text edits, no copper moves): each footprint's link (path, sheetname, sheetfile) follows its symbol, and every
net that got a new name is renamed wherever the board names it. RENAMES.csv lists old and new name.
The script stops unless, pin for pin, the nets of the new schematic are the nets of the old one.
"""
import collections
import csv
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude/skills/schematic-design/scripts"))
import kisch  # noqa: E402

FLAT, SHEETS, OUT = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
BOARD_IN, BOARD_OUT, RENAMES = Path(sys.argv[4]), Path(sys.argv[5]), Path(sys.argv[6])
KC = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
G, U = 1.27, 2.54
PAPERS = [("A4", 297.0, 210.0), ("A3", 420.0, 297.0), ("A2", 594.0, 420.0)]
Y0, PORT_X, PORT_STUB, PORT_PITCH = 25.4, 55.88, 5.08, 5.08   # ports: label text runs left of PORT_X, the stub right of it


def netlist(sch):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([KC, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", tmp + "/n.net", str(sch)], check=True, capture_output=True)
        text = Path(tmp + "/n.net").read_text()
    return {blk.split('(name "', 1)[1].split('")', 1)[0]: frozenset(re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk))
            for blk in text.split("\n\t\t(net\n")[1:]}


sh = kisch.load_sheet(FLAT)
src, root = sh.src, sh.root
board_text = BOARD_IN.read_text()
flat_nets = netlist(FLAT)
project, root_uuid = FLAT.stem, sh.root_uuid
frames = sorted(sh.frames, key=lambda f: (f.box[0], f.box[1]))
titles = [f.title for f in frames]
assert set(SHEETS) <= set(titles), ("SHEETS.json names a frame the sheet does not have", sorted(set(SHEETS) - set(titles)))
moving = [t for t in titles if t in SHEETS]
fname = lambda t: SHEETS[t].lower() + ".kicad_sch"
is_global = lambda name: "/" + name not in flat_nets and name in flat_nets


def frame_at(x, y):
    hit = [f for f in frames if f.box[0] <= x <= f.box[2] and f.box[1] <= y <= f.box[3]]
    assert len(hit) == 1, (x, y, len(hit))
    return hit[0].title


def apply(node, edits):
    out = src[node.start:node.end]
    for a, b, t in sorted(edits, reverse=True):
        assert node.start <= a and b <= node.end
        out = out[:a - node.start] + t + out[b - node.start:]
    return out


def shifted(n, dx, dy):
    a = n.atoms()
    return (n.start, n.end, "(%s %s)" % (n.head, " ".join([kisch.fmt(float(a[0]) + dx), kisch.fmt(float(a[1]) + dy)] + a[2:])))


def note_box(t):
    size, hj, vj, _ = kisch._effects(t.node)
    lines = t.text.split("\n")
    w, h = max(kisch.text_width(ln, size) for ln in lines), size + (len(lines) - 1) * size * 1.62
    x0, y0 = t.x - {"left": 0, "right": w}.get(hj, w / 2), t.y - {"top": 0, "bottom": h}.get(vj, h / 2)
    return (x0, y0, x0 + w, y0 + h)


def effects(tabs, size=1.27, justify="", bold=False):
    t = "\t" * tabs
    return "(effects\n%s\t(font\n%s\t\t(size %s %s)%s\n%s\t)%s\n%s)" % (
        t, t, kisch.fmt(size), kisch.fmt(size), "\n%s\t\t(bold yes)" % t if bold else "", t, "\n%s\t(justify %s)" % (t, justify) if justify else "", t)


# ---- what goes where ---------------------------------------------------------------------------------------------
items, boxes = collections.defaultdict(list), collections.defaultdict(list)
where, token = collections.defaultdict(set), {}
for lb in sh.labels:
    assert lb.kind == "label", lb.text
    where[lb.text].add(frame_at(lb.x, lb.y))
    token[lb.text] = re.match(r'\(label ("(?:[^"\\]|\\.)*")', src[lb.node.start:lb.node.end]).group(1)
ports = {t: sorted(n for n, fs in where.items() if t in fs and (len(fs) > 1 or is_global(n))) for t in SHEETS}
sheet_of_symbol = {}
for s in sh.symbols:
    t = frame_at(s.x, s.y)
    if t not in SHEETS:
        continue
    items[t].append(("symbol", s.node, s))
    sheet_of_symbol[s.uuid] = t
    boxes[t] += [b for b in [s.extent_box()] if b] + [f.box for f in s.fields() if not f.hidden and f.value]
for w in root.nodes("wire"):
    p = [tuple(xy.nums()[:2]) for xy in w.first("pts").nodes("xy")]
    t = frame_at(*p[0])
    if t not in SHEETS:
        continue
    items[t].append(("wire", w, None))
    boxes[t].append((min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)))
for kind in ("junction", "no_connect"):
    for n in root.nodes(kind):
        if frame_at(*n.first("at").nums()[:2]) in SHEETS:
            items[frame_at(*n.first("at").nums()[:2])].append(("at", n, None))
for lb in sh.labels:
    t = frame_at(lb.x, lb.y)
    if t not in SHEETS:
        continue
    items[t].append(("at", lb.node, None))
    boxes[t].append(lb.box)
for tx in sh.texts:
    t = frame_at(tx.x, tx.y)
    if tx.text in titles or t not in SHEETS:
        continue
    items[t].append(("at", tx.node, None))
    boxes[t].append(note_box(tx))

head = "\n\t".join(root.first(h).text(src) for h in ("version", "generator", "generator_version"))
title_block, fonts = root.first("title_block").text(src), root.first("embedded_fonts").text(src)
lib_nodes = {n.atom(0): n for n in root.first("lib_symbols").nodes("symbol")}
sheet_uuid = {t: kisch.det_uuid("split", SHEETS[t], "sheet") for t in moving}
OUT.mkdir(parents=True, exist_ok=True)
papers = {}
for t in moving:
    bx = kisch.box_union(boxes[t])
    w, h = bx[2] - bx[0], max(bx[3] - bx[1], len(ports[t]) * PORT_PITCH)
    x0 = 25.4 if not ports[t] else PORT_X + PORT_STUB + 2.54 + max(kisch.text_width(n, 1.27) for n in ports[t]) + 10.16
    paper = next(p for p in PAPERS if x0 + w <= p[1] - 12.7 and Y0 + h <= p[2] - 12.7 and not (x0 + w > p[1] - 124 and Y0 + h > p[2] - 48))
    papers[t] = paper[0]
    dx, dy = math.ceil((x0 - bx[0]) / G) * G, math.ceil((Y0 - bx[1]) / G) * G
    used, body = set(), ""
    for kind, node, obj in sorted(items[t], key=lambda it: it[1].start):
        edits = [shifted(xy, dx, dy) for xy in node.first("pts").nodes("xy")] if kind == "wire" else [shifted(node.first("at"), dx, dy)]
        if kind == "symbol":
            edits += [shifted(p.first("at"), dx, dy) for p in node.nodes("property")]
            paths = [p for prj in node.first("instances").nodes("project") for p in prj.nodes("path")]
            assert len(paths) == 1 and paths[0].atom(0) == "/" + root_uuid, obj.ref
            a = paths[0].start + src[paths[0].start:paths[0].end].index('"')
            edits.append((a, a + len(root_uuid) + 3, '"/%s/%s"' % (root_uuid, sheet_uuid[t])))
            used |= {x for x in (node.value("lib_name"), obj.lib_id) if x in lib_nodes}
        body += "\t" + apply(node, edits) + "\n"
    for i, name in enumerate(ports[t]):                 # the port column
        y = Y0 + 2.54 + i * PORT_PITCH
        uid = lambda what: kisch.det_uuid("split", SHEETS[t], what, name)
        body += ('\t(%s %s\n\t\t(shape bidirectional)\n\t\t(at %s %s 180)\n\t\t%s\n\t\t(uuid "%s")\n\t)\n'
                 % ("global_label" if is_global(name) else "hierarchical_label", token[name], kisch.fmt(PORT_X), kisch.fmt(y), effects(2, 1.27, "right"), uid("port")))
        body += ('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)\n'
                 % (kisch.fmt(PORT_X), kisch.fmt(y), kisch.fmt(PORT_X + PORT_STUB), kisch.fmt(y), uid("port-wire")))
        body += ('\t(label %s\n\t\t(at %s %s 0)\n\t\t%s\n\t\t(uuid "%s")\n\t)\n'
                 % (token[name], kisch.fmt(PORT_X + PORT_STUB), kisch.fmt(y), effects(2, 1.27, "left bottom"), uid("port-label")))
    heading = ('\t(text %s\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0)\n\t\t%s\n\t\t(uuid "%s")\n\t)\n'
               % (kisch.q(t), kisch.fmt(25.4), kisch.fmt(13.97), effects(2, 3.81, "left top", True), kisch.det_uuid("split", SHEETS[t], "heading")))
    libs = "".join("\n\t\t" + lib_nodes[n].text(src) for n in lib_nodes if n in used)
    (OUT / fname(t)).write_text('(kicad_sch\n\t%s\n\t(uuid "%s")\n\t(paper "%s")\n\t%s\n\t(lib_symbols%s\n\t)\n%s%s\t%s\n)\n'
                                % (head, kisch.det_uuid("split", SHEETS[t], "file"), paper[0], title_block, libs, heading, body, fonts))

# ---- the root: what stays, and where each frame stood a box for its sheet, its ports as pins with a label on each ---
out, cuts = "", []
for page, f in enumerate([f for f in frames if f.title in SHEETS], start=2):
    t = f.title
    cuts += [node for _, node, _ in items[t]] + [f.node] + [tx.node for tx in sh.texts if tx.text == t]
    x0, y0 = math.ceil((f.box[0] + 10.16) / U) * U, math.ceil((f.box[1] + 15.24) / U) * U
    names = [n for n in ports[t] if not is_global(n)]
    w, h = 30.48, max(12.7, 5.08 + len(names) * U)
    s = ('\t(sheet\n\t\t(at %s %s)\n\t\t(size %s %s)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(dnp no)\n'
         '\t\t(stroke\n\t\t\t(width 0.1524)\n\t\t\t(type solid)\n\t\t)\n\t\t(fill\n\t\t\t(color 0 0 0 0.0000)\n\t\t)\n\t\t(uuid "%s")\n'
         % (kisch.fmt(x0), kisch.fmt(y0), kisch.fmt(w), kisch.fmt(h), sheet_uuid[t]))
    s += '\t\t(property "Sheetname" %s\n\t\t\t(at %s %s 0)\n\t\t\t%s\n\t\t)\n' % (kisch.q(SHEETS[t]), kisch.fmt(x0), kisch.fmt(y0 - 0.7), effects(3, 1.27, "left bottom"))
    s += '\t\t(property "Sheetfile" %s\n\t\t\t(at %s %s 0)\n\t\t\t%s\n\t\t)\n' % (kisch.q(fname(t)), kisch.fmt(x0), kisch.fmt(y0 + h + 0.6), effects(3, 1.27, "left top"))
    labels = ""
    for i, name in enumerate(names):
        px, py = x0 + w, y0 + 5.08 + i * U
        s += '\t\t(pin %s bidirectional\n\t\t\t(at %s %s 0)\n\t\t\t(uuid "%s")\n\t\t\t%s\n\t\t)\n' % (
            token[name], kisch.fmt(px), kisch.fmt(py), kisch.det_uuid("split", SHEETS[t], "pin", name), effects(3, 1.27, "right"))
        labels += '\t(label %s\n\t\t(at %s %s 0)\n\t\t%s\n\t\t(uuid "%s")\n\t)\n' % (
            token[name], kisch.fmt(px), kisch.fmt(py), effects(2, 1.27, "left bottom"), kisch.det_uuid("split", SHEETS[t], "label", name))
    s += '\t\t(instances\n\t\t\t(project %s\n\t\t\t\t(path "/%s"\n\t\t\t\t\t(page "%d")\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n' % (kisch.q(project), root_uuid, page)
    out += s + labels
edits = [(src.rfind("\n", 0, n.start), n.end, "") for n in cuts]
ins = src.rfind("\n", 0, root.first("sheet_instances").start)
edits.append((ins, ins, "\n" + out.rstrip("\n")))
root_text = src
for a, b, t in sorted(edits, reverse=True):
    root_text = root_text[:a] + t + root_text[b:]
(OUT / FLAT.name).write_text(root_text)

# ---- the same nets, pin for pin? ---------------------------------------------------------------------------------
new_nets = netlist(OUT / FLAT.name)
by_pins = {v: k for k, v in new_nets.items()}
assert set(flat_nets.values()) == set(new_nets.values()), "the split changed a connection"
renames = sorted((old, by_pins[p]) for old, p in flat_nets.items() if by_pins[p] != old)
with RENAMES.open("w", newline="") as fh:
    csv.writer(fh).writerows([("net before", "net after", "pins")] + [(a, b, len(flat_nets[a])) for a, b in renames])
print("root + %d sheets %s; %d ports; nets %d, renamed %d" % (len(moving), dict(collections.Counter(papers.values())), sum(len(v) for v in ports.values()),
                                                              len(new_nets), len(renames)))

# ---- the board ----------------------------------------------------------------------------------------------------
linked = [0]


def link(m):
    t = sheet_of_symbol.get(m.group(1))
    if t is None:
        return m.group(0)
    linked[0] += 1
    return '(path "/%s/%s")%s(sheetname %s)%s(sheetfile %s)' % (sheet_uuid[t], m.group(1), m.group(2), kisch.q("/" + SHEETS[t] + "/"), m.group(3), kisch.q(fname(t)))


board_text = re.sub(r'\(path "/([0-9a-f-]{36})"\)(\s*)\(sheetname "/"\)(\s*)\(sheetfile "[^"]*"\)', link, board_text)
table = {kisch.q(a): kisch.q(b) for a, b in renames}
count = collections.Counter()


def rename(m):
    if m.group(2) in table:
        count[m.group(2)] += 1
        return m.group(1) + table[m.group(2)]
    return m.group(0)


board_text = re.sub(r'(\((?:net|net_name|last_netname) )("(?:[^"\\]|\\.)*")', rename, board_text)
BOARD_OUT.write_text(board_text)
print("board: %d footprints linked to their sheets; %d net names changed in %d places" % (linked[0], len(count), sum(count.values())))

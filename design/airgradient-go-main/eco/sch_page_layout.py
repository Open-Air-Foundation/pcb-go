"""Arrange a one-sheet schematic into titled frames; no connection changes.
usage: python3 sch_page_layout.py IN.kicad_sch PLAN.json OUT.kicad_sch [--sizes]
Needs kisch.py of the schematic-design skill (~/.claude/skills/schematic-design/scripts). Run with the schematic
closed in KiCad; compare the netlists of IN and OUT afterwards (sch_netlist_same.py).

The drawing is cut into islands: symbols, wires, junctions, labels and no-connect flags that touch each other. An
island moves as one piece, by a multiple of 1.27 mm, so what is wired stays wired and what is joined by a label or a
power symbol stays joined by name. A note (free text) is a piece of its own; a note that hangs from its bottom
line (justify bottom) is turned into one that starts at its top line, in the same place.

PLAN.json:
  "paper": "A1"                       paper size written to the sheet
  "page": {"h": [node, ...]}          a tree of splits: {"h": [...]} side by side, {"v": [...]} one above the other;
                                      a leaf is a block: {"title": "...", "rows": [...]}. Sizes come from the content;
                                      the space left over is shared out in proportion. "bottom": Y limits a node.
                                      {"space": [w, h]} keeps an area free with no frame (the title block's corner).
  rows                                a list of rows from top to bottom. A row is a list of items from left to right;
                                      a list inside a row stacks its items downwards, a list inside that is a row again.
                                      {"row": [...], "gap": G} and {"stack": [...], "gap": G} name the direction.
  item                                "U5" = the island holding U5; "U22+C79+C81" = islands kept as they stand to each
                                      other; "note:Charger input" = the note whose text starts so; "sheet:LEDs" =
                                      the box of the sub-sheet of that name, with the labels on its pins.
Every island and every note must appear exactly once. Old frames and their titles are removed.
"""
import collections
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude/skills/schematic-design/scripts"))
import kisch  # noqa: E402

SRC, PLAN, OUT = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
PAPERS = {"A1": (841.0, 594.0), "A2": (594.0, 420.0), "A3": (420.0, 297.0)}
PW, PH = PAPERS[PLAN["paper"]]
G, U = 1.27, 2.54
GX, GY = PLAN.get("gap_x", 10.16), PLAN.get("gap_y", 7.62)
M, TITLE_H, TITLE_SIZE = PLAN.get("margin", 7.62), 7.62, PLAN.get("title_size", 3.81)
X0, Y0 = 12.7, 12.7
X1, Y1 = X0 + math.floor((PW - 2 * X0) / U) * U, Y0 + math.floor((PH - 2 * Y0) / U) * U
up = lambda v, g=U: math.ceil(v / g - 1e-6) * g

sh = kisch.load_sheet(SRC)
src = sh.src

# ---- islands ---------------------------------------------------------------------------------------------------
K = lambda p: (round(p[0] * 100), round(p[1] * 100))
parent = {}


def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def union(a, b):
    parent[find(a)] = find(b)


wires = [(tuple(xy.nums()[:2]) for xy in w.first("pts").nodes("xy")) for w in sh.root.nodes("wire")]
wires = [tuple(w) for w in wires]
wire_nodes = sh.root.nodes("wire")
assert all(len(w) == 2 for w in wires)


def touch(p):
    """Join point p to every wire it lies on."""
    for a, b in wires:
        if (abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) < 1e-3
                and min(a[0], b[0]) - 1e-3 <= p[0] <= max(a[0], b[0]) + 1e-3 and min(a[1], b[1]) - 1e-3 <= p[1] <= max(a[1], b[1]) + 1e-3):
            union(("p", K(p)), ("p", K(a)))


junction_nodes, nc_nodes = sh.root.nodes("junction"), sh.root.nodes("no_connect")
at2 = lambda n: tuple(n.first("at").nums()[:2])
for i, (a, b) in enumerate(wires):
    union(("p", K(a)), ("p", K(b)))
    union(("w", i), ("p", K(a)))
for a, b in wires:
    touch(a)
    touch(b)
for i, n in enumerate(junction_nodes):
    union(("j", i), ("p", K(at2(n))))
    touch(at2(n))
for i, s in enumerate(sh.symbols):
    for pin in s.pins():
        union(("s", i), ("p", K((pin.x, pin.y))))
        touch((pin.x, pin.y))
for i, lb in enumerate(sh.labels):
    union(("l", i), ("p", K((lb.x, lb.y))))
    touch((lb.x, lb.y))
for i, n in enumerate(nc_nodes):
    union(("n", i), ("p", K(at2(n))))
sheet_nodes = sh.root.nodes("sheet")                  # a sub-sheet's box is a piece like a symbol; its pins join labels
for i, n in enumerate(sheet_nodes):
    for pin in n.nodes("pin"):
        union(("sh", i), ("p", K(at2(pin))))
        touch(at2(pin))

islands = collections.defaultdict(lambda: {"nodes": [], "boxes": [], "refs": []})
for i, s in enumerate(sh.symbols):
    isl = islands[find(("s", i))]
    isl["nodes"].append(("symbol", s.node))
    isl["refs"].append(s.ref)
    isl["boxes"] += [b for b in [s.extent_box()] if b] + [f.box for f in s.fields() if not f.hidden and f.value]
for i, (a, b) in enumerate(wires):
    isl = islands[find(("w", i))]
    isl["nodes"].append(("wire", wire_nodes[i]))
    isl["boxes"].append((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
for i, n in enumerate(junction_nodes):
    islands[find(("j", i))]["nodes"].append(("at", n))
for i, n in enumerate(nc_nodes):
    isl = islands[find(("n", i))]
    isl["nodes"].append(("at", n))
    isl["boxes"].append((at2(n)[0] - 0.7, at2(n)[1] - 0.7, at2(n)[0] + 0.7, at2(n)[1] + 0.7))
for i, lb in enumerate(sh.labels):
    isl = islands[find(("l", i))]
    isl["nodes"].append(("at", lb.node))
    isl["boxes"].append(lb.box)
for i, n in enumerate(sheet_nodes):
    isl = islands[find(("sh", i))]
    isl["nodes"].append(("sheet", n))
    isl["refs"].append("sheet:" + n.prop("Sheetname").atom(1))
    (x, y), (w, h) = at2(n), n.first("size").nums()[:2]
    isl["boxes"].append((x, y - 3.0, x + w, y + h + 3.0))
by_ref = {r: key for key, isl in islands.items() for r in isl["refs"]}
old_titles = {f.title for f in sh.frames}
title_nodes = [t for t in sh.texts if t.text in old_titles]
notes = [t for t in sh.texts if t.text not in old_titles]
assert len(title_nodes) == len(sh.frames), (len(title_nodes), len(sh.frames))

def note_box(t):
    """KiCad stacks the lines of a note 1.62 x the text size apart; with 'bottom' the last line sits at the anchor."""
    size, hj, vj, _ = kisch._effects(t.node)
    lines = t.text.split("\n")
    w, h = max(kisch.text_width(ln, size) for ln in lines), size + (len(lines) - 1) * size * 1.62
    x0 = t.x - {"left": 0, "right": w}.get(hj, w / 2)
    y0 = t.y - {"top": 0, "bottom": h}.get(vj, h / 2)
    return (x0, y0, x0 + w, y0 + h), vj


# ---- the plan's leaves -----------------------------------------------------------------------------------------
used_islands, used_notes = collections.Counter(), collections.Counter()


def leaf(name):
    """-> (box, [(kind, node)], is_note)"""
    if name.startswith("note:"):
        hit = [t for t in notes if t.text.startswith(name[5:])]
        assert len(hit) == 1, (name, len(hit))
        used_notes[id(hit[0])] += 1
        box, vj = note_box(hit[0])
        return box, [("note" if vj == "bottom" else "at", hit[0].node)]
    boxes, nodes = [], []
    for ref in name.split("+"):
        assert ref in by_ref, "no part " + ref
        used_islands[by_ref[ref]] += 1
        boxes += islands[by_ref[ref]]["boxes"]
        nodes += islands[by_ref[ref]]["nodes"]
    return kisch.box_union(boxes), nodes


def norm(item, horiz):
    """-> ("leaf", name) or ("row"|"stack", gap, [children])"""
    if isinstance(item, str):
        return ("leaf", item)
    if isinstance(item, dict):
        kind = "row" if "row" in item else "stack"
        return (kind, item.get("gap", GX if kind == "row" else GY), [norm(c, kind != "row") for c in item[kind]])
    return ("row" if horiz else "stack", GX if horiz else GY, [norm(c, not horiz) for c in item])


leaves = {}


def size(n):
    if n[0] == "leaf":
        if n[1] not in leaves:
            leaves[n[1]] = leaf(n[1])
        b = leaves[n[1]][0]
        return b[2] - b[0], b[3] - b[1]
    s = [size(c) for c in n[2]]
    if n[0] == "row":
        return sum(w for w, _ in s) + n[1] * (len(s) - 1), max(h for _, h in s)
    return max(w for w, _ in s), sum(h for _, h in s) + n[1] * (len(s) - 1)


moves = []                                            # (kind, node, dx, dy)


def place(n, x, y):
    if n[0] == "leaf":
        b, nodes = leaves[n[1]]
        dx, dy = up(x - b[0], G), up(y - b[1], G)
        moves.extend((kind, node, dx, dy) for kind, node in nodes)
        return
    for c in n[2]:
        w, h = size(c)
        place(c, x, y)
        if n[0] == "row":
            x += w + n[1]
        else:
            y += h + n[1]


# ---- the page tree ---------------------------------------------------------------------------------------------
def prepare(node):
    if "space" in node:
        node["_min"] = (up(node["space"][0]), up(node["space"][1]))
    elif "title" in node:
        node["_content"] = norm({"stack": node["rows"]}, False)
        w, h = size(node["_content"])
        node["_cw"], node["_ch"] = w, h
        node["_min"] = (up(max(w + 2 * M, node.get("w", 0))), up(max(h + TITLE_H + 2 * M, node.get("h", 0))))
    else:
        kind = "h" if "h" in node else "v"
        for c in node[kind]:
            prepare(c)
        mins = [c["_min"] for c in node[kind]]
        node["_min"] = (sum(w for w, _ in mins), max(h for _, h in mins)) if kind == "h" else (max(w for w, _ in mins), sum(h for _, h in mins))


frames, report = [], []


def share(total, mins):
    """Split total among children in proportion to their minimum sizes, on the 2.54 grid; the last takes the rest."""
    extra = total - sum(mins)
    out = [m + math.floor(extra * m / sum(mins) / U + 1e-6) * U for m in mins[:-1]]
    return out + [total - sum(out)]


def assign(node, x, y, w, h):
    if "bottom" in node:
        h = min(h, node["bottom"] - y)
    if "space" in node:
        return
    if "title" in node:
        frames.append((node["title"], x, y, x + w, y + h))
        iw, ih = w - 2 * M, h - TITLE_H - 2 * M
        ox, oy = math.floor(max(0, iw - node["_cw"]) / 2 / U) * U, math.floor(max(0, ih - node["_ch"]) / 2 / U) * U
        report.append((node["title"], node["_cw"], node["_ch"], iw, ih))
        place(node["_content"], x + M + ox, y + TITLE_H + M + oy)
        return
    kind = "h" if "h" in node else "v"
    kids = node[kind]
    if kind == "h":
        for c, cw in zip(kids, share(w, [c["_min"][0] for c in kids])):
            assign(c, x, y, cw, h)
            x += cw
    else:
        for c, ch in zip(kids, share(h, [c["_min"][1] for c in kids])):
            assign(c, x, y, w, ch)
            y += ch


prepare(PLAN["page"])
if "--sizes" in sys.argv:
    print("pieces (w x h): " + ", ".join("%s %.0fx%.0f" % (k[:18], v[0][2] - v[0][0], v[0][3] - v[0][1]) for k, v in leaves.items()))
print("page needs %.1f x %.1f of %.1f x %.1f" % (*PLAN["page"]["_min"], X1 - X0, Y1 - Y0))
assign(PLAN["page"], X0, Y0, X1 - X0, Y1 - Y0)
for t, cw, ch, iw, ih in report:
    print("  %-34s content %5.1f x %5.1f in %5.1f x %5.1f%s" % (t, cw, ch, iw, ih, "   TOO SMALL" if cw > iw + 0.01 or ch > ih + 0.01 else ""))
missing = sorted(min(isl["refs"]) for key, isl in islands.items() if used_islands[key] != 1)
assert not missing, ("islands not placed exactly once (one part of each)", missing)
lost = [t.text.split("\n")[0] for t in notes if used_notes[id(t)] != 1]
assert not lost, ("notes not placed exactly once", lost)
assert PLAN["page"]["_min"][0] <= X1 - X0 + 0.01 and PLAN["page"]["_min"][1] <= Y1 - Y0 + 0.01, "the page is too small"

# ---- write -----------------------------------------------------------------------------------------------------
edits = []                                            # (start, end, text)


def shift(n, dx, dy):
    a = n.atoms()
    edits.append((n.start, n.end, "(%s %s)" % (n.head, " ".join([kisch.fmt(float(a[0]) + dx), kisch.fmt(float(a[1]) + dy)] + a[2:]))))


for kind, node, dx, dy in moves:
    if kind == "wire":
        for xy in node.first("pts").nodes("xy"):
            shift(xy, dx, dy)
    elif kind == "note":                              # anchor to the top line, where the text already starts
        t = [t for t in notes if t.node is node][0]
        box, _ = note_box(t)
        shift(node.first("at"), dx, dy + box[1] - t.y)
        j = node.first("effects").first("justify")
        edits.append((j.start, j.end, "(justify %s top)" % [a for a in j.atoms() if a in ("left", "right")][0]))
    else:
        shift(node.first("at"), dx, dy)
        if kind in ("symbol", "sheet"):
            for p in node.nodes("property") + (node.nodes("pin") if kind == "sheet" else []):
                shift(p.first("at"), dx, dy)


def cut(n):
    edits.append((src.rfind("\n", 0, n.start), n.end, ""))


for f in sh.frames:
    cut(f.node)
for t in title_nodes:
    cut(t.node)
new = ""
for title, x0, y0, x1, y1 in frames:
    new += ('\n\t(rectangle\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n'
            '\t\t(uuid "%s")\n\t)' % (kisch.fmt(x0), kisch.fmt(y0), kisch.fmt(x1), kisch.fmt(y1), kisch.det_uuid("page-layout", title, "frame")))
    new += ('\n\t(text %s\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %s %s)\n\t\t\t\t(bold yes)\n\t\t\t)\n'
            '\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (kisch.q(title), kisch.fmt(x0 + U), kisch.fmt(y0 + 1.905), kisch.fmt(TITLE_SIZE), kisch.fmt(TITLE_SIZE),
                                                                    kisch.det_uuid("page-layout", title, "title")))
si = sh.root.first("sheet_instances")
ins = src.rfind("\n", 0, si.start)
edits.append((ins, ins, new))
paper = sh.root.first("paper")
edits.append((paper.start, paper.end, '(paper "%s")' % PLAN["paper"]))
out = src
for a, b, t in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
    out = out[:a] + t + out[b:]
OUT.write_text(out)
print("moved %d islands and %d notes into %d frames on %s -> %s" % (len(islands), len(notes), len(frames), PLAN["paper"], OUT.name))

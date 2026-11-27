"""Schematic netlist (kicad-cli sch export netlist --format kicadsexpr) vs the board: every (ref, pin) -> net, parts on
each side, DNP noted. usage: KPY net_vs_board.py sch.net BOARD"""
import sys, re, pcbnew
def parse(s):
    toks = re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()"]+', s); st = [[]]
    for t in toks:
        if t == "(": st.append([])
        elif t == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(t[1:-1].replace('\\"', '"') if t.startswith('"') else t)
    return st[0][0]
def kids(e, name): return [x for x in e if isinstance(x, list) and x and x[0] == name]
def val(e, name):
    k = kids(e, name); return k[0][1] if k and len(k[0]) > 1 else None
root = parse(open(sys.argv[1]).read())
comps = {}
for c in kids(kids(root, "components")[0], "comp"):
    ref = val(c, "ref"); dnp = any(val(p, "name") == "dnp" for p in kids(c, "property"))
    comps[ref] = dnp
sch = {}
for n in kids(kids(root, "nets")[0], "net"):
    nm = val(n, "name")
    for nd in kids(n, "node"): sch[(val(nd, "ref"), val(nd, "pin"))] = nm
b = pcbnew.LoadBoard(sys.argv[2])
brd = {}; fps = {}
for fp in b.GetFootprints():
    fps[fp.GetReference()] = fp
    for pd in fp.Pads():
        if pd.GetNumber(): brd.setdefault((fp.GetReference(), pd.GetNumber()), set()).add(pd.GetNetname())
sch_refs = set(comps)
print("schematic parts %d (DNP %d), board footprints %d" % (len(comps), sum(comps.values()), len(fps)))
print("schematic parts not on the board:", sorted(r for r in sch_refs - set(fps)))
print("board footprints not in the schematic:", sorted(r for r in set(fps) - sch_refs))
bad = []
for (r, p), n in sorted(sch.items()):
    if r not in fps: continue
    bn = brd.get((r, p))
    if bn is None: bad.append((r, p, n, "pin has no pad on the board")); continue
    ok = all(x == n or (x == "" and n.startswith("unconnected-")) for x in bn)
    if not ok: bad.append((r, p, n, "board " + ",".join(sorted(bn))))
for (r, p), bn in sorted(brd.items()):
    if r in sch_refs and (r, p) not in sch and any(bn): bad.append((r, p, "-", "board pad on %s, no such pin in the schematic" % ",".join(sorted(bn))))
print("pin/pad net mismatches:", len(bad))
for x in bad[:80]: print("  ", x)
dnp_board = [r for r in fps if comps.get(r) and not (fps[r].GetAttributes() & pcbnew.FP_DNP if hasattr(pcbnew, "FP_DNP") else False)]
print("DNP in schematic but not flagged DNP on the board:", sorted(dnp_board)[:50])

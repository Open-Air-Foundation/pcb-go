#!/usr/bin/env python3
"""Every net that joins an always-on driver or pull-up to a pin of a part that can sit on VDD_SW.

Reads a KiCad netlist (kicadsexpr, `kicad-cli sch export netlist --format kicadsexpr`) and lists, for the
two jumper cases of R-V3-40:
  case a: the board as built (JP1-JP6 bridged 1-2 = VDD_SW; JP7, JP8 bridged 1-2 = +3.3V);
  case b: all eight jumpers on VDD_SW.
For each signal pin of a switched part: what on the same net can push current into it while the rail is off
(a pull-up to an always-on supply, a pin of an always-on IC, a series resistor to such a pin), and resistors
that join a switched supply node straight to a driven net.

Usage: python3 backfeed_nets.py NETLIST [--out FILE]
"""
import argparse
import re
import sys

ALWAYS_ON_SUPPLIES = {"+3.3V", "VDD_BAK", "+5V"}
NODES_A = ["VDD_SGP", "VDD_SHT", "VDD_SPL", "VDD_S12", "VDD_GPS", "VDD_CN3"]
NODES_B = NODES_A + ["VDD_EXP", "VDD_ACC"]
POWER_LIKE = re.compile(r"^(GND|VDD_|\+|/?BAT|VBUS|PMID|VSYS)")


def tokens(text):
    for m in re.finditer(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', text):
        yield m.group(0)


def parse(text):
    stack = [[]]
    for t in tokens(text):
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop()
            stack[-1].append(x)
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    return stack[0][0]


def child(node, key):
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def load(path):
    tree = parse(open(path).read())
    nets, comps = {}, {}
    for n in child(tree, "nets")[1:]:
        nodes = []
        for x in n:
            if isinstance(x, list) and x[0] == "node":
                nodes.append({k[0]: k[1] for k in x[1:] if isinstance(k, list)})
        nets[child(n, "name")[1]] = nodes
    for c in child(tree, "components")[1:]:
        dnp = any(isinstance(p, list) and p[0] == "property" and child(p, "name") and child(p, "name")[1] == "dnp"
                  for p in c)
        comps[child(c, "ref")[1]] = {"value": child(c, "value")[1], "dnp": dnp}
    return nets, comps


def is_passive(ref):
    return re.match(r"^(R|C|L|JP|TP|D|F|NTC|FB)\d", ref) is not None


def analyse(nets, comps, nodes):
    pin_net = {(x["ref"], x["pin"]): n for n, xs in nets.items() for x in xs}
    switched_nets = {"VDD_SW", *nodes}
    switched_parts = sorted({x["ref"] for n in nodes for x in nets.get(n, [])
                             if not is_passive(x["ref"]) and not comps[x["ref"]]["dnp"]})

    def fitted(x):
        return not comps[x["ref"]]["dnp"]

    def always_on_ic(ref):
        return not is_passive(ref) and ref not in switched_parts and ref != "U25" and not comps[ref]["dnp"]

    rows = []
    for part in switched_parts:
        for (ref, pin), net in sorted(pin_net.items()):
            if ref != part or net == "GND" or net in switched_nets or net.startswith("unconnected"):
                continue
            if net in ALWAYS_ON_SUPPLIES:
                rows.append((part, pin, net, "supply pin on an always-on rail", ""))
                continue
            sources = []
            for x in filter(fitted, nets[net]):
                r, p = x["ref"], x["pin"]
                if (r, p) == (ref, pin):
                    continue
                if r.startswith("R"):
                    other = next(pin_net[(r, q)] for q in ("1", "2") if q != p and (r, q) in pin_net)
                    if other in ALWAYS_ON_SUPPLIES:
                        sources.append(f"pull-up {r} {comps[r]['value']} to {other}")
                    elif other in switched_nets:
                        sources.append(f"{r} {comps[r]['value']} to switched {other} (no source)")
                    else:
                        drv = [f"{y['ref']}.{y['pin']} {y.get('pinfunction', '')}".strip()
                               for y in filter(fitted, nets[other]) if always_on_ic(y["ref"])]
                        ups = [f"{y['ref']} to {pin_net.get((y['ref'], '2' if y['pin'] == '1' else '1'))}"
                               for y in filter(fitted, nets[other])
                               if y["ref"].startswith("R") and y["ref"] != r]
                        if drv or ups:
                            sources.append(f"series {r} {comps[r]['value']} from {other}: " + ", ".join(drv + ups))
                elif always_on_ic(r):
                    sources.append(f"always-on pin {r}.{p} {x.get('pinfunction', '')}".strip())
                elif r in switched_parts:
                    sources.append(f"switched pin {r}.{p}")
            fn = next((x.get("pinfunction", "") for x in nets[net] if (x["ref"], x["pin"]) == (ref, pin)), "")
            feeding = [s for s in sources if s.startswith(("pull-up", "series", "always-on"))]
            rows.append((part, f"{pin} {fn}", net, "; ".join(sources) or "nothing else on the net",
                         "FEED" if feeding else ""))
    # resistors from a switched supply node to a net an always-on part drives
    for n in nodes:
        for x in filter(fitted, nets.get(n, [])):
            r = x["ref"]
            if not r.startswith("R"):
                continue
            other = next(pin_net[(r, q)] for q in ("1", "2") if q != x["pin"] and (r, q) in pin_net)
            drv = [f"{y['ref']}.{y['pin']} {y.get('pinfunction', '')}" for y in filter(fitted, nets[other])
                   if always_on_ic(y["ref"])]
            if drv:
                rows.append((r, "-", f"{n} <- {other}", f"{r} {comps[r]['value']} joins the switched node to "
                             + ", ".join(drv), "FEED"))
    return switched_parts, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("netlist")
    ap.add_argument("--out")
    a = ap.parse_args()
    nets, comps = load(a.netlist)
    out = []
    for case, nodes in (("a (as built: JP1-JP6 on VDD_SW, JP7-JP8 on +3.3V)", NODES_A),
                        ("b (all eight jumpers on VDD_SW)", NODES_B)):
        parts, rows = analyse(nets, comps, nodes)
        out.append(f"## case {case}")
        out.append(f"parts on the switched rail: {', '.join(parts)}")
        out.append("| part | pin | net | what else is on the net | feeds the off rail |")
        out.append("|---|---|---|---|---|")
        out += [f"| {p} | {pin} | {n} | {s} | {f} |" for p, pin, n, s, f in rows]
        feeding = sorted({n for _, _, n, _, f in rows if f})
        out.append(f"nets that can feed the off rail: {len(feeding)}: {', '.join(feeding)}")
        out.append("")
    text = "\n".join(out)
    if a.out:
        open(a.out, "w").write(text + "\n")
    print(text)


if __name__ == "__main__":
    sys.exit(main())

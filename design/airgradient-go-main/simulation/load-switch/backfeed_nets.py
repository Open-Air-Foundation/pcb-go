#!/usr/bin/env python3
"""Every net that joins an always-on driver or pull-up to a pin of a part that can sit on VDD_SW.

Reads a KiCad netlist (kicadsexpr, `kicad-cli sch export netlist --format kicadsexpr`) and lists, for each
jumper case:
  as built: read from the netlist. Every jumper JP1-JP8 is a SolderJumper-3 "Bridged12": the copper bridge
            joins pad 1 and pad 2, so the node on pad 2 is switched when pad 1 is on VDD_SW.
            (2026-11-30, board 8c3e6696: JP1-JP6 had pad 1 on VDD_SW. 2026-12-01, board 842d8600: only JP5.)
  all eight: every jumper on VDD_SW (hypothetical, not built; kept for reference).
For each signal pin of a switched part: what on the same net can push current into it while the rail is off
(a pull-up to an always-on supply, a pin of an always-on IC, a series resistor to such a pin, a diode to such
a net), and resistors that join a switched supply node straight to a driven net.

Verdicts in the last column:
  FEED     a path that conducts when the rail is off (pull-up, series resistor, forward diode)
  LEAK     only a reverse-biased diode or an Ioff stage sits in the path: leakage only, size it from the
           part's datasheet (none in documents/ for D9 RB751V40 or U27 SN74AUP1G34)
  BACKUP   a supply pin of a switched part on an always-on rail (TAU1113 AVDD_BAK)

Usage: python3 backfeed_nets.py NETLIST [--out FILE]
"""
import argparse
import re
import sys

ALWAYS_ON_SUPPLIES = {"+3.3V", "VDD_BAK", "+5V"}
JUMPER_NODES = ["VDD_SGP", "VDD_SHT", "VDD_SPL", "VDD_S12", "VDD_GPS", "VDD_CN3", "VDD_EXP", "VDD_ACC"]
# parts whose pins are high-impedance with their supply off (partial power-down, Ioff)
IOFF_PARTS = {"U27": "SN74AUP1G34 buffer with Ioff (CHANGES-2026-12-01 item 4); no datasheet in documents/"}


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
        fp = child(c, "footprint")
        comps[child(c, "ref")[1]] = {"value": child(c, "value")[1], "dnp": dnp, "footprint": fp[1] if fp else ""}
    return nets, comps


def jumper_nodes_as_built(nets, comps):
    """Nodes switched as built: pad 2 of each Bridged12 jumper whose pad 1 is on VDD_SW."""
    pin_net = {(x["ref"], x["pin"]): n for n, xs in nets.items() for x in xs}
    nodes, table = [], []
    for ref in sorted(r for r in comps if re.match(r"^JP\d+$", r)):
        p1, p2, p3 = (pin_net.get((ref, p)) for p in ("1", "2", "3"))
        bridged12 = "Bridged12" in comps[ref]["footprint"]
        on = p1 if bridged12 else "?"
        table.append(f"{ref}: pad 1 {p1}, pad 2 {p2}, pad 3 {p3}; footprint {'Bridged12' if bridged12 else comps[ref]['footprint']}"
                     f" -> {p2} on {on}")
        if bridged12 and p1 == "VDD_SW":
            nodes.append(p2)
    return nodes, table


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

    def drivers_on(net, skip=None):
        drv = [f"{y['ref']}.{y['pin']} {y.get('pinfunction', '')}".strip()
               for y in filter(fitted, nets[net]) if always_on_ic(y["ref"])]
        ups = [f"{y['ref']} to {pin_net.get((y['ref'], '2' if y['pin'] == '1' else '1'))}"
               for y in filter(fitted, nets[net])
               if y["ref"].startswith("R") and y["ref"] != skip
               and pin_net.get((y["ref"], "2" if y["pin"] == "1" else "1")) in ALWAYS_ON_SUPPLIES]
        series = []
        for y in filter(fitted, nets[net]):
            if y["ref"].startswith("R") and y["ref"] != skip:
                other = pin_net.get((y["ref"], "2" if y["pin"] == "1" else "1"))
                if other and other not in ALWAYS_ON_SUPPLIES and other not in switched_nets and other != "GND":
                    d2 = [f"{z['ref']}.{z['pin']} {z.get('pinfunction', '')}".strip()
                          for z in filter(fitted, nets[other]) if always_on_ic(z["ref"])]
                    if d2:
                        series.append(f"{y['ref']} {comps[y['ref']]['value']} from {other}: " + ", ".join(d2))
        return drv + ups + series

    rows = []
    for part in switched_parts:
        for (ref, pin), net in sorted(pin_net.items()):
            if ref != part or net == "GND" or net in switched_nets or net.startswith("unconnected"):
                continue
            fn = next((x.get("pinfunction", "") for x in nets[net] if (x["ref"], x["pin"]) == (ref, pin)), "")
            if net in ALWAYS_ON_SUPPLIES:
                rows.append((part, f"{pin} {fn}", net, "supply pin on an always-on rail", "BACKUP"))
                continue
            sources, verdict = [], ""
            for x in filter(fitted, nets[net]):
                r, p = x["ref"], x["pin"]
                if (r, p) == (ref, pin):
                    continue
                if r.startswith("R"):
                    other = next(pin_net[(r, q)] for q in ("1", "2") if q != p and (r, q) in pin_net)
                    if other in ALWAYS_ON_SUPPLIES:
                        sources.append(f"pull-up {r} {comps[r]['value']} to {other}")
                        verdict = "FEED"
                    elif other in switched_nets:
                        sources.append(f"{r} {comps[r]['value']} to switched {other} (no source)")
                    else:
                        d = drivers_on(other, skip=r)
                        if d:
                            sources.append(f"series {r} {comps[r]['value']} from {other}: " + ", ".join(d))
                            verdict = "FEED"
                elif r.startswith("D"):
                    other = next(pin_net[(r, q)] for q in ("1", "2") if q != p and (r, q) in pin_net)
                    role = x.get("pinfunction", "")
                    d = drivers_on(other)
                    if d:
                        # this net is on the diode's anode: a high driver on the cathode side reverse-biases it
                        blocked = role.upper().startswith("A")
                        sources.append(f"diode {r} {comps[r]['value']} ({role} here) from {other}: " + ", ".join(d)
                                       + (" -> reverse-biased when the driver is high: leakage only" if blocked
                                          else " -> forward when the driver is high"))
                        if not blocked:
                            verdict = "FEED"
                        elif verdict != "FEED":
                            verdict = "LEAK"
                elif always_on_ic(r):
                    sources.append(f"always-on pin {r}.{p} {x.get('pinfunction', '')}".strip())
                    verdict = "FEED"
                elif r in switched_parts:
                    sources.append(f"switched pin {r}.{p}")
            if part in IOFF_PARTS and verdict == "FEED":
                verdict = "LEAK"
                sources.append(f"blocked by {part}'s Ioff stage ({IOFF_PARTS[part]})")
            rows.append((part, f"{pin} {fn}", net, "; ".join(sources) or "nothing else on the net", verdict))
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
    built, table = jumper_nodes_as_built(nets, comps)
    out = ["## jumpers as read from the netlist (Bridged12: pad 1 joined to pad 2)"] + [f"- {t}" for t in table] + [""]
    for case, nodes in ((f"as built: {', '.join(built) or 'nothing'} on VDD_SW", built),
                        ("all eight jumpers on VDD_SW (hypothetical, not built)", JUMPER_NODES)):
        parts, rows = analyse(nets, comps, nodes)
        out.append(f"## case {case}")
        out.append(f"parts on the switched rail: {', '.join(parts)}")
        out.append("| part | pin | net | what else is on the net | verdict |")
        out.append("|---|---|---|---|---|")
        out += [f"| {p} | {pin} | {n} | {s} | {f} |" for p, pin, n, s, f in rows]
        for tag in ("FEED", "LEAK", "BACKUP"):
            hit = sorted({n for _, _, n, _, f in rows if f == tag})
            out.append(f"nets with verdict {tag}: {len(hit)}: {', '.join(hit)}")
        out.append("")
    text = "\n".join(out)
    if a.out:
        open(a.out, "w").write(text + "\n")
    print(text)


if __name__ == "__main__":
    sys.exit(main())

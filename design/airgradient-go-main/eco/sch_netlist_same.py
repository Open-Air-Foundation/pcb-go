"""Do two schematics have the same netlist? usage: python3 sch_netlist_same.py A.kicad_sch B.kicad_sch
Exports both with kicad-cli and compares, net by net, the name and the set of (reference, pin); also the list of
parts with value and footprint. Exit status 1 when anything differs."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KC = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"


def netlist(sch):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "n.net"
        subprocess.run([KC, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), sch], check=True, capture_output=True)
        t = out.read_text()
    nets = {}
    for blk in t.split("\n\t\t(net\n")[1:]:
        name = re.search(r'\(name "((?:[^"\\]|\\.)*)"\)', blk).group(1)
        nets[name] = frozenset(re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk))
    parts = {}
    for blk in t.split("\n\t\t(comp\n")[1:]:
        ref = re.search(r'\(ref "([^"]+)"\)', blk).group(1)
        parts[ref] = (re.search(r'\(value "((?:[^"\\]|\\.)*)"\)', blk).group(1), (re.search(r'\(footprint "([^"]*)"\)', blk) or [None, ""])[1])
    return nets, parts


(na, pa), (nb, pb) = netlist(sys.argv[1]), netlist(sys.argv[2])
diff = sorted(n for n in set(na) | set(nb) if na.get(n) != nb.get(n))
pdiff = sorted(r for r in set(pa) | set(pb) if pa.get(r) != pb.get(r))
print("nets %d / %d, pins %d / %d, parts %d / %d; nets that differ: %d, parts that differ: %d"
      % (len(na), len(nb), sum(map(len, na.values())), sum(map(len, nb.values())), len(pa), len(pb), len(diff), len(pdiff)))
for n in diff[:20]:
    print("   %s: only in A %s | only in B %s" % (n, sorted(na.get(n, set()) - nb.get(n, set()))[:6], sorted(nb.get(n, set()) - na.get(n, set()))[:6]))
sys.exit(1 if diff or pdiff else 0)

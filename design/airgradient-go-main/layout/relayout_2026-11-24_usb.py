"""Re-layout C, 2026-11-24: USB D+ / D- from USB1 through the ESD array U21 to R27/R28 and on to U4 (Tanapat: "ต่อไปทำ usb-,
usb+"; then "ทำเลย แก้ทั้งสองอย่าง": the length compensation out of the coupled run, and a net class and pair rules),
group 'usb'. usage: <KiCad python> relayout_2026-11-24_usb.py BOARD.kicad_pcb [RULES.dru] [--netclass-only]
Also writes, beside the board: the .kicad_dru from RULES.dru (default: project_rules.dru beside this script; the repository
ignores *.kicad_dru), and net class 'USB' (0.2 mm, gap 0.3 mm, via 0.4/0.2) for the four USB nets in the .kicad_pro. The
net class is skipped while KiCad holds the project open (its lock file exists: KiCad would write its own copy back);
--netclass-only writes just the net class afterwards, without touching the copper again.

Rules (pcb-layout-rules high-speed.md, rf-antenna.md):
- HS-10 90 ohm differential: 0.2 mm tracks, 0.3 mm gap on B.Cu over In4 GND2 (prepreg 0.1164 mm, er 4.16 from the board's
  stack-up) give 46.9 ohm single and 90 ohm differential by the IPC-2141 microstrip formulas (solder mask takes 2-3 ohm off).
- HS-11 skew: D- spends 0.88 mm more than D+ getting from USB1 through U21 (its via is below the pad row, and it goes round
  U21's pad column). D+ takes it up where the two are apart anyway: a 45-degree dip between its via and U21 pad 5, so the
  coupled run stays straight.
- HS-14 two via pairs: one at USB1, one at R27/R28.  HS-21: a GND via within 5 mm of every signal via.
- HS-15 no stubs: both lines pass through U21's pads (D+ in at pad 5's corner and out west, D- in at pad 3's corner and out
  north); the A/B pad pairs at USB1 meet in a Y at their via (D+ above the pad row, D- below it, as the earlier board had it).
- HS-17 45-degree bends with 0.5 mm pitch kept through the turns.  HS-18 In4 solid under the whole B.Cu run: the run stays
  1.7 mm south of L2's no-plane area.
- RF-22 nothing under the crystal on any layer: the run north passes east of Y1 (0.3 mm outside its courtyard).
At USB1, to make room above the pad row for the D+ via, the unfused VBUS from A4B9 to F1 moves down to y 128.7.
C31/C32 (not fitted) hang on R27/R28's USB_D pads by 0.93 mm stubs; their GND vias come with the GND step.
"""
import json
import math
import shutil
import sys
from pathlib import Path

import pcbnew

args = [a for a in sys.argv[1:] if not a.startswith("--")]
path = args[0]
rules = Path(args[1]) if len(args) > 1 else Path(__file__).with_name("project_rules.dru")
DP, DM, W = "/USB_D+", "/USB_D-", 0.2


def write_netclass():
    """Net class 'USB' for the interactive router; skipped while KiCad has the project open."""
    pro_path = Path(path).with_suffix(".kicad_pro")
    if pro_path.with_name("~" + pro_path.name + ".lck").exists():
        print("net class skipped: %s is open in KiCad; close KiCad and run again with --netclass-only" % pro_path.name)
        return
    pro = json.loads(pro_path.read_text())
    ns = pro["net_settings"]
    usb = dict(next(c for c in ns["classes"] if c["name"] == "Default"), name="USB", track_width=0.2, diff_pair_width=0.2,
               diff_pair_gap=0.3, via_diameter=0.4, via_drill=0.2, priority=0)
    ns["classes"] = [c for c in ns["classes"] if c["name"] != "USB"] + [usb]
    ns["netclass_patterns"] = [p for p in ns.get("netclass_patterns") or [] if p["netclass"] != "USB"] + \
        [{"netclass": "USB", "pattern": n} for n in (DP, DM, "/USB+", "/USB-")]
    pro_path.write_text(json.dumps(pro, indent=2, ensure_ascii=False) + "\n")
    print("net class USB written to %s" % pro_path.name)


if "--netclass-only" in sys.argv:
    write_netclass()
    sys.exit(0)

b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
on = lambda p, q: math.dist(p, q) < 0.02
grp = pcbnew.PCB_GROUP(b)
grp.SetName("usb")
b.Add(grp)
LAY = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}


def add(item, group=grp):
    item.SetLocked(True)
    b.Add(item)
    group.AddItem(item)


def track(pts, w, net, layer="F", group=grp):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(LAY[layer]); t.SetNet(b.FindNet(net))
        add(t, group)


def via(x, y, net, size=0.4, drill=0.2):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(False)
    add(v)


# unfused VBUS from USB1 A4B9: off the top of the pad row, down to y 128.7 and into F1 pad 1
old = [(150.66, 129.95), (151.21, 129.4), (153.25, 129.4), (154.14, 128.51)]
gone = 0
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "Net-(F1-Pad1)" and any(on(e, q) for e in (P(t.GetStart()), P(t.GetEnd())) for q in old):
        b.Delete(t); gone += 1
assert gone == 5, gone
charger = next(g for g in b.Groups() if g.GetName() == "charger-power")
track([(150.66, 130.69), (150.66, 129.2), (151.16, 128.7), (153.4, 128.7), (153.9, 128.2)], 0.6, "Net-(F1-Pad1)", "F", charger)

# --- USB1 (F.Cu): A6/B6 meet above the pad row at the D+ via, B7/A7 below it at the D- via; a GND via beside the D- via
track([(152.812, 130.688), (152.812, 130.0), (153.312, 129.5)], W, DP)
track([(153.812, 130.688), (153.812, 130.0), (153.312, 129.5)], W, DP)
via(153.312, 129.5, DP)
track([(152.312, 130.688), (152.312, 131.45), (152.812, 131.95)], W, DM)
track([(153.312, 130.688), (153.312, 131.45), (152.812, 131.95)], W, DM)
via(152.812, 131.95, DM)
via(152.1, 132.45, "GND", 0.5, 0.3)
# --- B.Cu: D+ dips 0.36 mm below its via on the way to U21 pad 5 (2.398 mm instead of 1.514), through U21, west along
#     y 126.4 / 126.9, north east of Y1 along x 127.45 / 126.95, west along y 115.51 / 116.01 to the vias by R28 / R27
d = 0.36
track([(153.312, 129.5), (153.312 + d, 129.5 + d), (154.312 - d, 129.5 + d), (154.312, 129.5), (154.312, 128.4),
       (153.6, 128.4), (153.6, 126.85), (153.15, 126.4),
       (127.9, 126.4), (127.45, 125.95), (127.45, 116.253), (126.707, 115.51), (125.19, 115.51), (124.75, 115.07)], W, DP, "B")
track([(152.812, 131.95), (152.2, 131.338), (152.2, 127.75), (152.55, 127.4), (152.887, 127.4), (152.887, 127.1),
       (152.687, 126.9), (127.693, 126.9), (126.95, 126.157), (126.95, 116.46), (126.5, 116.01), (124.75, 116.01)], W, DM, "B")
track([(154.312, 127.4), (155.1, 127.4)], 0.25, "GND", "B")
via(155.1, 127.4, "GND", 0.5, 0.3)
# --- up to R28 / R27 (F.Cu), the C32 / C31 stubs, and R28 / R27 to U4 pins 24 / 23 (nets /USB+ and /USB-)
via(124.75, 115.07, DP)
via(124.75, 116.01, DM)
track([(124.75, 115.07), (124.007, 115.07), (124.007, 114.14)], W, DP)
track([(124.75, 116.01), (124.007, 116.01), (124.007, 116.94)], W, DM)
track([(122.992, 115.07), (121.52, 115.07)], W, "/USB+")
track([(122.992, 116.01), (121.52, 116.01)], W, "/USB-")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
L = {DP: 0.0, DM: 0.0}
for t in grp.GetItems():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() in L:
        L[t.GetNetname()] += t.GetLength() / 1e6
stub = {DP: 0.93 + 0.707 + 0.688, DM: 0.93 + 0.707 + 0.762}      # C32/C31 stub and the other connector leg
for n in L:
    L[n] -= stub[n]
print("done; USB1 pad to R pad: D+ %.3f mm, D- %.3f mm, skew %.3f mm" % (L[DP], L[DM], abs(L[DP] - L[DM])))

# the pair rules for DRC, and the net class
shutil.copyfile(rules, Path(path).with_suffix(".kicad_dru"))
print("rules copied from %s" % rules)
write_netclass()

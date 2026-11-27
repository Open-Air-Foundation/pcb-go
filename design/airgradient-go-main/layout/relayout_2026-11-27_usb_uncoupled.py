"""Re-layout C, 2026-11-27: the USB pair's uncoupled length back under its 9 mm limit (9.14 -> 8.76 mm).
Tanapat, with the DRC item "Differential uncoupled length too long (usb_pair maximum uncoupled length 9.0000 mm;
actual 9.1401 mm)": "ตรวจแล้วแก้หน่อย".
usage: <KiCad python> relayout_2026-11-27_usb_uncoupled.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-27_gnd_stitch_under.py). Run once: it stops if the copper is not as before.

Where the 9.14 mm came from: the pair is Tanapat's hand route of 2026-11-24 (intake.md step 11), with two bumps of
KiCad's length tuner on D+. KiCad's figure is the longer net's whole length minus the coupled length; it counts both
legs of each Y at USB1 and the stubs to C31/C32. Parts of it: the Y legs, D- alone from its via south of USB1's pad
row up to D+'s via (2.45 mm), the bumps, the split to R27/R28. The limit is a house rule (project_rules.dru).
What changes:
- D-'s via moves 0.15 mm north, (152.812, 131.950) -> (152.812, 131.800): its two legs lose 0.15 mm each, and so
  does its run alone under the pad row. The legs pass the corners of pad A6 (D+) at 0.14 mm (0.25 before).
- D+ must lose what D-'s path lost, 0.30 mm: the tuner's two bumps are 0.075 mm lower (0.554 -> 0.479 mm). The ten
  tracks and arcs stay members of the tuning pattern; its stored target length follows (47.5676 -> 47.2676 mm), so
  a later re-tune in KiCad keeps this state.
Checks (scratch copies; KiCad's own figures from probe rules):
- Uncoupled 9.1401 -> 8.7598 mm. Lengths D+ 48.9627 -> 48.6627, D- 49.0371 -> 48.5871 mm; KiCad's skew 0.074 ->
  0.076 mm (limit 0.13; it counts both legs). One path, pad to R27/R28: D- longer by 0.0004 mm before and after.
- DRC: that one item gone, nothing new; unconnected 0, parity 0. angles.py, bend check, necks, zones: intake.md.
"""
import json
import re
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
DY, TOP, DL = 75_000, 125_700_000, 0.3        # bumps lower by DY; members' points north of TOP move; DL = 4 * DY

moved = 0
for t in b.GetTracks():
    g = t.GetParentGroup()
    if t.GetNetname() != "/USB_D+" or g is None or g.GetName() != "Tuning Pattern" or t.Type() == pcbnew.PCB_VIA_T:
        continue
    down = lambda p: pcbnew.VECTOR2I(p.x, p.y + DY) if p.y < TOP else pcbnew.VECTOR2I(p.x, p.y)
    s, e = down(t.GetStart()), down(t.GetEnd())
    if t.Type() == pcbnew.PCB_ARC_T:
        a = t if hasattr(t, "GetMid") else pcbnew.Cast_to_PCB_ARC(t)
        a.SetMid(down(a.GetMid()))
    moved += (s.y != t.GetStart().y) or (e.y != t.GetEnd().y)
    t.SetStart(s)
    t.SetEnd(e)
assert moved == 10, ("the tuning pattern on /USB_D+ is not as expected", moved)


def key(t):
    if t.Type() == pcbnew.PCB_VIA_T:
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {}
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_ARC_T:
        have.setdefault(json.dumps(key(t)), []).append(t)
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", len(missing), missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)].pop())
not_free = [json.dumps(k) for k in d.get("not_free", [])]
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(json.dumps(k) not in not_free)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)

# The tuning pattern's stored lengths are text in the board file; pcbnew's Python has no setter for them.
text = Path(path).read_text()
i = text.index('(last_netname "/USB_D+")')
i0, i1 = text.rindex("(generated", 0, i), text.index("(members", i)
block = text[i0:i1]
for name in ("last_tuning_length", "target_length", "target_length_max", "target_length_min"):
    m = re.search(r"\(%s ([0-9.]+)\)" % name, block)
    assert m, name
    digits = len(m.group(1).split(".")[1])
    block = block.replace(m.group(0), "(%s %s)" % (name, ("%%.%df" % digits) % (float(m.group(1)) - DL)))
Path(path).write_text(text[:i0] + block + text[i1:])
print("done: %d removed, %d added, %d members of the tuning pattern moved" % (len(d["remove"]), len(d["add"]), moved))

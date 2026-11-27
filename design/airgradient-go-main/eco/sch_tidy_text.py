"""Move texts that sit on something else; no connection changes.
usage: python3 sch_tidy_text.py IN.kicad_sch OUT.kicad_sch [--labels] [--fields]      (default: both)
Needs kisch.py, sch_lint.py and sch_writer.py of the schematic-design skill. Run with the schematic closed in KiCad.

It reads the findings of sch_lint.py and acts on two kinds:
--labels  a net label whose text lies over the pin or the body it is attached to (RD-04) is turned round, so the
          text runs away from the part. The label's point stays where it is. A label that is still flagged
          afterwards is turned back.
--fields  a Reference or Value that overlaps a part, a text or a wire (RD-02, RD-14, RD-04) gets a new place from
          sch_writer's autoplace_fields; both fields of that part are placed again. Power symbols try three places
          for their value: the library's, right of the symbol, left of it. A part whose findings do not go away
          keeps its old places, and so does one whose new place would be more than 2.6 mm from the part (a
          value there reads as its neighbour's).
"""
import re
import sys
from pathlib import Path

SKILL = Path.home() / ".claude/skills/schematic-design/scripts"
sys.path.insert(0, str(SKILL))
import kisch  # noqa: E402
import sch_lint  # noqa: E402
import sch_writer  # noqa: E402

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
DO_LABELS = "--labels" in sys.argv or "--fields" not in sys.argv
DO_FIELDS = "--fields" in sys.argv or "--labels" not in sys.argv
TMP = OUT.with_suffix(".tidy_tmp.kicad_sch")


def load(text):
    TMP.write_text(text)
    for name in ("sym-lib-table", "fp-lib-table"):               # the lint resolves libraries beside the sheet
        src = SRC.parent / name
        if src.exists() and not (TMP.parent / name).exists():
            (TMP.parent / name).write_text(src.read_text())
    sheet = kisch.load_sheet(TMP)
    return sheet, sch_lint.lint(sheet, None, 40.0)


def apply(text, edits):
    for a, b, t in sorted(edits, reverse=True):
        text = text[:a] + t + text[b:]
    return text


LABEL = re.compile(r"^label '(.+)' (sits on|overlaps) ")
FIELD = re.compile(r"^(\S+) (Reference|Value) '")
warn = lambda fs: [f for f in fs if f.severity == "warning"]
text = SRC.read_text()
sheet, found = load(text)
print("before: %d warnings" % len(warn(found)))

if DO_LABELS:
    def flagged(fs):
        return {(m.group(1).replace("{slash}", "/"), f.where) for f in fs if f.rule == "RD-04" for m in [LABEL.match(f.message)] if m}

    def flip_edits(sheet, keys):
        out = []
        for lb in sheet.labels:
            if (lb.text.replace("{slash}", "/"), (round(lb.x, 2), round(lb.y, 2))) in keys:
                at = lb.node.first("at")
                a = at.atoms()
                out.append((at.start, at.end, "(at %s %s %d)" % (a[0], a[1], (int(float(a[2])) + 180) % 360)))
                j = lb.node.first("effects").first("justify")
                side = [x for x in j.atoms() if x in ("left", "right")][0]
                out.append((j.start, j.end, "(justify %s)" % " ".join({"left": "right", "right": "left"}.get(x, x) for x in j.atoms())))
                assert side
        return out

    want = flagged(found)
    text2 = apply(text, flip_edits(sheet, want))
    sheet2, found2 = load(text2)
    still = flagged(found2) & want
    if still:                                                    # turn those back
        text2 = apply(text2, flip_edits(sheet2, still))
        sheet2, found2 = load(text2)
    print("labels turned round: %d (turned back: %d) -> %d warnings" % (len(want) - len(still), len(still), len(warn(found2))))
    text, sheet, found = text2, sheet2, found2

if DO_FIELDS:
    def per_ref(fs):
        out = {}
        for f in fs:
            m = FIELD.match(f.message) if f.rule in ("RD-02", "RD-14", "RD-04") else None
            if m:
                out[m.group(1)] = out.get(m.group(1), 0) + 1
        return out

    def field_text(p, spec, size):
        lines = sch_writer._effects(size, spec.hj, spec.vj)
        return "(at %s %s %d)" % (kisch.fmt(spec.x), kisch.fmt(spec.y), spec.angle), "\n\t\t".join(lines)

    moved = kept = 0
    for ref in sorted(per_ref(found)):
        sheet, found = load(text)
        before = per_ref(found).get(ref, 0)
        if not before:
            continue
        p = [s for s in sheet.symbols if s.ref == ref and s.lib][0]
        obs = sch_writer.Obstacles()
        for s in sheet.symbols:
            if s.lib and s is not p:
                obs.bodies += [b for b in [s.body_box()] if b] + s.pin_boxes()
                obs.texts += [f.box for f in s.fields() if not f.hidden and f.value]
        obs.bodies += p.pin_boxes()
        obs.texts += [lb.box for lb in sheet.labels] + [t.box for t in sheet.texts]
        obs.wires = [(w.a, w.b) for w in sheet.wires]
        size = kisch._effects(p.node.prop("Value"))[0]
        if p.is_power:
            lib = sch_writer.power_fields(p, p.ref, p.value)
            val = [f for f in lib if f.name == "Value"][0]
            ext = p.extent_box()
            cy = (ext[1] + ext[3]) / 2
            cands = [val]
            for x, hj in ((ext[2] + 0.8, "left"), (ext[0] - 0.8, "right")):
                ang, h, v = sch_writer._stored_for_display(p, p.value, x, cy, hj, "center")
                cands.append(sch_writer.FieldSpec("Value", p.value, round(x, 4), round(cy, 4), ang, h, v, False))
            score = lambda f: obs.text_penalty(p.field_text_box(p.value, size, f.x, f.y, f.angle, f.hj, f.vj)) + sum(
                obs._area(p.field_text_box(p.value, size, f.x, f.y, f.angle, f.hj, f.vj), b, 0.1) for b in [p.body_box()] if b)
            specs = [min(cands, key=score)]
        else:
            specs, _ = sch_writer.autoplace_fields(p, p.ref, p.value, obs)
        edits, far = [], 0.0
        ext = p.extent_box()
        for spec in specs:
            fb = p.field_text_box(spec.value, size, spec.x, spec.y, spec.angle, spec.hj, spec.vj)
            far = max(far, max(fb[0] - ext[2], ext[0] - fb[2], fb[1] - ext[3], ext[1] - fb[3]))
            prop = p.node.prop(spec.name)
            at_text, eff_text = field_text(p, spec, size)
            edits.append((prop.first("at").start, prop.first("at").end, at_text))
            edits.append((prop.first("effects").start, prop.first("effects").end, eff_text))
        trial = apply(text, edits)
        _, found_t = load(trial)
        if far <= 2.6 and per_ref(found_t).get(ref, 0) < before and len(warn(found_t)) < len(warn(found)):
            text, moved = trial, moved + 1
        else:
            kept += 1
    sheet, found = load(text)
    print("parts with fields placed again: %d (kept as they were: %d) -> %d warnings" % (moved, kept, len(warn(found))))

TMP.unlink()
OUT.write_text(text)

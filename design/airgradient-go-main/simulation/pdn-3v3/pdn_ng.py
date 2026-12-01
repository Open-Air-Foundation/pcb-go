"""Run a bench of this folder with the values of pdn-3v3.json, some of them overridden; read its .meas results.

The include is written the way ee-review's assert_check.py writes pdn-3v3.values.inc (one .param per value, at its
nominal), into a temporary folder with a copy of the bench, so the files of this folder are not touched.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "": 1.0, "R": 1.0, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}
NUMBER = re.compile(r"^(?P<num>[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)(?P<pre>[pnuµmRkKMG]?)(?P<tail>[0-9]*)(?P<unit>[A-Za-zΩ]*)$")
MEAS = re.compile(r"^\s*([A-Za-z_]\w*)\s*=\s*([-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)", re.M)
NGSPICE = shutil.which("ngspice") or "/opt/homebrew/bin/ngspice"


def number(raw) -> float:
    if isinstance(raw, (int, float)):
        return float(raw)
    m = NUMBER.match(re.split(r"[\s/]", str(raw).strip(), maxsplit=1)[0])
    num, pre, tail = m.group("num"), m.group("pre"), m.group("tail")
    if tail:
        num = f"{num}.{tail}"
    return float(num) * SI[pre]


def values(path: Path = HERE / "pdn-3v3.json") -> dict[str, float]:
    return {k: number(v) for k, v in json.loads(path.read_text())["values"].items()}


def run(bench: str, override: dict[str, float] | None = None, edit: dict[str, str] | None = None) -> dict[str, float]:
    vals = values()
    vals.update(override or {})
    text = (HERE / bench).read_text()
    for old, new in (edit or {}).items():
        assert old in text, old
        text = text.replace(old, new)
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "pdn-3v3.values.inc").write_text("\n".join(f".param {k}={v!r}" for k, v in vals.items()) + "\n")
        Path(tmp, bench).write_text(text)
        out = subprocess.run([NGSPICE, "-b", bench], cwd=tmp, capture_output=True, text=True, timeout=300)
    got = {k: float(v) for k, v in MEAS.findall(out.stdout)}
    if not got:
        raise RuntimeError(out.stdout[-2000:] + out.stderr[-2000:])
    return got

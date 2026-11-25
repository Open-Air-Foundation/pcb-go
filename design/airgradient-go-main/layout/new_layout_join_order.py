#!/usr/bin/env python3
"""The two join passes for the unfitted parts, repeated until none is shut in (new layout, 2026-11-21).

new_layout_join.py joins one net after the other and never takes a track back, so a net can close the only way
out of a pad that comes later (U22, the CO read-out, stands over the VBUS strip and has few ways out). This script
runs the pass and its tight pass on the board as the fitted passes left it; when nets are left over it starts
again from that board with those nets at the head of the list. The order that works is kept in
unfitted_order.txt, so that the next run starts with it.

usage, from the repository root: python3 new_layout_join_order.py BOARD [max_rounds]
needs KiCad's python and pcb_route.py as new_layout_route.sh names them (environment KPY, SKILL).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KPY = os.environ.get("KPY", "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3")
SKILL = os.environ.get("SKILL", str(Path.home() / ".claude/skills/pcb-design/scripts"))
ORDER = HERE / "unfitted_order.txt"
JOINS = HERE / "route_joins.json"


def run(*args) -> str:
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    return r.stdout + r.stderr


def left(out: str) -> list[str]:
    m = re.search(r"not joined: (\[.*\]|none)", out)
    return [] if not m or m.group(1) == "none" else json.loads(m.group(1).replace("'", '"'))


def main() -> int:
    board = Path(sys.argv[1])
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    order = [n for n in ORDER.read_text().split("\n") if n] if ORDER.exists() else []
    start_board, start_joins = board.with_suffix(".fitted.tmp"), JOINS.with_suffix(".fitted.tmp")
    shutil.copy(board, start_board)
    shutil.copy(JOINS, start_joins)
    try:
        for rnd in range(rounds):
            shutil.copy(start_board, board)
            shutil.copy(start_joins, JOINS)
            out = run(KPY, HERE / "new_layout_join.py", board, "--group", "joins-unfitted", *(["--nets", ",".join(order)] if order else []))
            if not order:
                m = re.search(r"^order: (.*)$", out, re.M)
                order = [re.sub(r"\(\d+\)$", "", t) for t in re.split(r"(?<=\)) ", m.group(1))] if m else []
            run(KPY, Path(SKILL) / "pcb_route.py", board, "--spec", JOINS, "--groups", "joins-unfitted")
            first = left(out)
            last = []
            if first:
                out = run(KPY, HERE / "new_layout_join.py", board, "--group", "joins-unfitted-tight", "--tight", "--nets", ",".join(first))
                run(KPY, Path(SKILL) / "pcb_route.py", board, "--spec", JOINS, "--groups", "joins-unfitted-tight")
                last = left(out)
            print(f"unfitted parts, round {rnd + 1}: {len(first)} nets left by the pass, {len(last)} by the tight pass" + (f": {', '.join(last)}" if last else ""), flush=True)
            if not last:
                ORDER.write_text("\n".join(order) + "\n")
                return 0
            order = last + [n for n in first if n not in last] + [n for n in order if n not in first]
        return 1
    finally:
        start_board.unlink()
        start_joins.unlink()


if __name__ == "__main__":
    sys.exit(main())

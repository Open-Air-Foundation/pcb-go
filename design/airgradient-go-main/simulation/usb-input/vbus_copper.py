"""DC resistance of the USB input copper on the 3.1 board, for the benches' R_pcb_usb_f1 and R_pcb_vbus.

usage: python3 vbus_copper.py board.json > vbus_copper.txt      (board.json: a dump of dump.py, zones filled)

The same two cases as the VBUS rows of the power-path check (power-path-2026-11-21, pp_vbus_compare.py, and the
2026-11-25 run on board 3.0): USB1's two VBUS contacts to F1 pad 1, and F1 pad 2 to U5 pin 18, at the input limit
IINREG = KILIM / R21 = 2500 / 1100 = 2.27 A typical (SLUSEG4C p11; R-V3-16). Copper at 20 C, solver pp_copper.py.
The ground return and the DC drops of the other nets belong to the pdn-3v3 area.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pp_copper import NetCopper

I_USB = 2.27
CASES = [
    ("USB1 to F1", "Net-(F1-Pad1)", [("USB1.A4B9", [("USB1", "A4B9")], -I_USB / 2), ("USB1.B4A9", [("USB1", "B4A9")], -I_USB / 2),
                                    ("F1", [("F1", "1")], I_USB)], "F1"),
    ("F1 to U5 pin 18", "VBUS", [("F1", [("F1", "2")], -I_USB), ("U5", [("U5", "18")], I_USB),
                                 ("at C12", [("C12", "2")], 0.0), ("at C30", [("C30", "2")], 0.0)], "U5"),
]
EARLIER = {"USB1 to F1": (1.8, 4.0), "F1 to U5 pin 18": (6.5, 14.7)}   # mOhm, mV on board 3.0 (electrical-2026-11-25)


def main() -> int:
    board = json.load(open(sys.argv[1]))
    print(f"USB input copper at {I_USB} A, copper at 20 C (board 3.1 35a7ebf)")
    for label, net, inject, end in CASES:
        res = NetCopper(board, net, 0.05).solve(inject)
        drop = res["drop"][end]
        worst_via = max((v["amps"] for v in res["vias"]), default=0.0)
        r0, d0 = EARLIER[label]
        print(f"  {label:18s} {net:14s} {drop / I_USB * 1e3:6.2f} mOhm  {drop * 1e3:6.1f} mV  {res['watts'] * 1e3:6.1f} mW  "
              f"vias {len(res['vias'])}, most current in one {worst_via:.2f} A  (3.0 board: {r0} mOhm, {d0} mV)")
        if "at C12" in res["drop"]:
            print(f"    drop F1 to C12 {res['drop']['at C12'] * 1e3:.1f} mV, F1 to C30 {res['drop']['at C30'] * 1e3:.1f} mV")
    return 0


if __name__ == "__main__":
    sys.exit(main())

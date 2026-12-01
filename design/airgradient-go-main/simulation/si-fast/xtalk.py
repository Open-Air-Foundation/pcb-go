"""Crosstalk from the SPI, chip-select and USB nets onto their neighbours on the 3.1 copper.
  python3 xtalk.py BOARD.json OUTDIR
Port of Reports/GO-v3-layout-2026-11-04/power-path-2026-11-06/xtalk.py: parallel runs on the same layer (gap <= 0.6 mm)
and broadside runs In3 under In2; the cross-section of each pair solved in 2D (fd2d.py, the six-layer stack-up); a
coupled LC ladder of the coupled length in ngspice, aggressor driven at the fast corner (40 mA, 0.5 ns), victim held
at one end by its own driver (or its pull-up) and loaded by its receiver at the other. Only the coupled stretch is
modelled: the rest of each line is left out, so the result is the noise injected, not its later reflections.
Writes xtalk.txt, xtalk.json and two benches for the assertion file (worst driven victim, worst weakly held victim)."""
import collections
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np

import fd2d

D = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
VDD = 3.31
# aggressor: source resistance in ohm (driver + series R) and 10-90 edge in ns; ESP32 at PAD_DRIVER 3 (16.5 ohm, module
# v1.4 Table 6-3) with an assumed 0.5 ns edge; W25N DO assumed 25 ohm, 1 ns; USB full speed: 22 ohm + driver, 4 ns
# (USB 2.0 TFR minimum, not in documents/)
AGG = {"/SCLK": (16.5, 0.5), "/ePaper SCLK": (49.5, 0.5), "/NAND SCLK": (49.5, 0.5), "/MOSI": (16.5, 0.5),
       "/ePaper MOSI": (49.5, 0.5), "/NAND MOSI": (49.5, 0.5), "/MISO": (58.0, 1.0), "/NAND MISO": (25.0, 1.0),
       "/ePaper CS": (16.5, 0.5), "/ePaper D{slash}C": (16.5, 0.5), "/NAND CS": (16.5, 0.5),
       "/USB_D+": (40.0, 4.0), "/USB_D-": (40.0, 4.0), "/USB+": (18.0, 4.0), "/USB-": (18.0, 4.0)}
PAIR_OF = {"/USB_D+": "/USB_D-", "/USB_D-": "/USB_D+", "/USB+": "/USB-", "/USB-": "/USB+"}
# victim: holding resistance at its driver end (ohm), whether that is a pull-up (weakly held), receiver's noise margin
# as a fraction of VDD and its source. Driven ESP32 outputs at the default 20 mA: 33 ohm (+ series R).
MARGIN_SSD = (0.2, "SSD1680 Rev 0.14 Table 11-1 p40: VIL 0.2 VDDIO, VIH 0.8 VDDIO")
MARGIN_ESP = (0.25, "ESP32-C5-MINI-1 v1.4 Table 6-3 p32: VIL 0.25 VDD, VIH 0.75 VDD")
MARGIN_W25 = (0.3, "W25N512GV Rev C p62: VIL 0.3 VCC, VIH 0.7 VCC")
MARGIN_TCA = (0.3, "TCA6408A SCPS192E p5 6.3: P-port VIL 0.3 VCCP, VIH 0.7 VCCP")
VICTIM = {
    "/ePaper SCLK": (66.0, False, MARGIN_SSD), "/ePaper MOSI": (66.0, False, MARGIN_SSD), "/ePaper CS": (33.0, False, MARGIN_SSD),
    "/ePaper D{slash}C": (33.0, False, MARGIN_SSD), "/ePaper RES": (50.0, False, MARGIN_SSD),
    "/ePaper BUSY": (500.0, False, MARGIN_ESP), "/SCLK": (33.0, False, MARGIN_SSD), "/MOSI": (33.0, False, MARGIN_SSD),
    "/MISO": (58.0, False, MARGIN_ESP), "/NAND MISO": (58.0, False, MARGIN_ESP), "/NAND MOSI": (66.0, False, MARGIN_W25),
    "/NAND SCLK": (66.0, False, MARGIN_W25), "/NAND CS": (33.0, False, MARGIN_W25),
    "/INT": (10e3, True, MARGIN_TCA), "/EXP_INT": (100e3, True, MARGIN_ESP), "/CHG_INT": (100e3, True, MARGIN_TCA),
    "/ACC_INT": (100.0, False, MARGIN_TCA), "/EN_SW": (50.0, False, MARGIN_TCA), "/SDA": (4.7e3, True, MARGIN_ESP),
    "/SCL": (4.7e3, True, MARGIN_ESP), "/MCU_TX": (532.0, False, MARGIN_ESP), "/MCU_RX": (532.0, False, MARGIN_ESP),
}
DEFAULT_VICTIM = (66.0, False, MARGIN_SSD)
WEAK_ASSUMED = {"/INT": "pull-up on the touch board, not on this board: 10 kOhm assumed"}
C_RX = 5.0                    # pF, receiver at the far end of the victim and of the aggressor (assumed)
PLANES = {"F": ["1"], "B": ["4"], "3": ["2", "4"]}
SKIP = {"GND", "+3.3V", "VDD_SW", "VBUS", "SYS", "PMID", "Pack+", "/BAT+", "/BAT+_RS", "/BAT-", "/CELL-", "/SW", "+5V", "VDD_BAK"}


def find_pairs():
    tr = D["tracks"]
    pairs = collections.defaultdict(lambda: [0.0, 9e9, 0.0, 0.0])
    for a in tr:
        if a["net"] not in AGG:
            continue
        (x1, y1), (x2, y2) = a["a"], a["b"]
        La = math.hypot(x2 - x1, y2 - y1)
        if La < 0.2:
            continue
        ux, uy = (x2 - x1) / La, (y2 - y1) / La
        for b in tr:
            if b["net"] == a["net"] or b["net"] in SKIP or PAIR_OF.get(a["net"]) == b["net"]:
                continue
            same = b["layer"] == a["layer"]
            broad = {a["layer"], b["layer"]} == {"3", "2"}
            if not (same or broad):
                continue
            (bx1, by1), (bx2, by2) = b["a"], b["b"]
            Lb = math.hypot(bx2 - bx1, by2 - by1)
            if Lb < 0.2 or abs(ux * (by2 - by1) - uy * (bx2 - bx1)) / Lb > 0.05:
                continue
            s1 = (bx1 - x1) * ux + (by1 - y1) * uy
            s2 = (bx2 - x1) * ux + (by2 - y1) * uy
            lo, hi = max(0, min(s1, s2)), min(La, max(s1, s2))
            if hi - lo < 0.2:
                continue
            dd = abs(-(bx1 - x1) * uy + (by1 - y1) * ux)
            gap = dd - (a["w"] + b["w"]) / 2
            if same and gap > 0.6:
                continue
            if broad and dd > 0.5:
                continue
            k = (a["net"], b["net"], a["layer"] if same else a["layer"] + "/" + b["layer"])
            p = pairs[k]
            p[0] += hi - lo
            p[1] = min(p[1], gap if same else dd)
            p[2], p[3] = a["w"], b["w"]
    return pairs


CACHE = {}


def matrices(layer, wa, wb, gap):
    k = (layer, round(wa, 3), round(wb, 3), round(gap, 3))
    if k not in CACHE:
        if "/" in layer:          # broadside: In3 aggressor under an In2 track, offset 'gap' centre to centre
            s = fd2d.stack()
            la, lb = layer.split("/")
            conds = [(-wa / 2, wa / 2, *s[la], 1), (gap - wb / 2, gap + wb / 2, *s[lb], 2), (-1.6, 1.6, *s["1"], 0), (-1.6, 1.6, *s["4"], 0)]
            C, Ca = fd2d.solve(fd2d.dielectrics(), conds, 1.6, top_open=False, bottom_open=False)
        else:
            C, Ca = fd2d.section(layer, [wa, gap, wb], PLANES[layer], er_mask=3.8 if layer in ("F", "B") else None)
        L = np.linalg.inv(Ca) / fd2d.C0 ** 2
        CACHE[k] = (C * 1e-3, L * 1e-3)          # per mm
    return CACHE[k]


def ladder(Lc, C, L, ra, tr, rv, sec=0.5):
    """Coupled ladder text: aggressor a0..an, victim v0..vn; source at a0, victim holder at v0, receivers at the far ends."""
    n = max(3, int(math.ceil(Lc / sec)))
    seg = Lc / n
    km = L[0, 1] / math.sqrt(L[0, 0] * L[1, 1])
    out = [f"Vg g 0 PWL(0 0 1n 0 {1 + tr * 1.25:.4f}n {{VDD}})", f"Ra g a0 {{RA}}", f"Rv v0 vh {{RV}}", "Vh vh 0 {VHOLD}"]
    for i in range(n):
        out += [f"La{i} a{i} a{i + 1} {L[0, 0] * seg * 1e9:.6f}n", f"Lv{i} v{i} v{i + 1} {L[1, 1] * seg * 1e9:.6f}n",
                f"K{i} La{i} Lv{i} {km:.6f}", f"Ca{i} a{i + 1} 0 {(C[0, 0] + C[0, 1]) * seg * 1e12:.6f}p",
                f"Cv{i} v{i + 1} 0 {(C[1, 1] + C[0, 1]) * seg * 1e12:.6f}p", f"Cm{i} a{i + 1} v{i + 1} {-C[0, 1] * seg * 1e12:.6f}p"]
    out += [f"Cal a{n} 0 {{C_RX}}", f"Cvl v{n} 0 {{C_RX}}", "Cvnear v0 0 {C_RX}"]
    return out, n


def run(Lc, C, L, ra, tr, rv, hold):
    lines, n = ladder(Lc, C, L, ra, tr, rv)
    par = [f".param VDD={VDD} RA={ra} RV={rv} VHOLD={hold} C_RX={C_RX * 1e-12}"]
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, "x.cir")
        d = os.path.join(tmp, "o")
        open(f, "w").write("\n".join(["* xt", *par, *lines, ".control", "tran 5p 40n", f"wrdata {d} v(v0) v(v{n})", ".endc", ".end"]))
        subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, timeout=120)
        a = np.loadtxt(d)
    return float(max(abs(a[:, 1] - hold).max(), abs(a[:, 3] - hold).max()))


def main():
    pairs = find_pairs()
    rows = []
    for (a, b, layer), (Lc, g, wa, wb) in pairs.items():
        rows.append((Lc / (1 + (max(g, 0.05) / 0.12) ** 2), a, b, layer, Lc, g, wa, wb))
    rows.sort(reverse=True)
    res = []
    lines = [f"{'aggressor':18s} {'victim':20s} {'lay':4s} {'Lc mm':>6s} {'gap':>6s} {'kL':>6s} {'kC':>6s} {'noise mV':>9s} {'margin mV':>9s}  holder"]
    for _, a, b, layer, Lc, g, wa, wb in rows[:24]:
        C, L = matrices(layer, wa, wb, max(g, 0.05) if "/" not in layer else g)
        ra, tr = AGG[a]
        rv, weak, (mfrac, msrc) = VICTIM.get(b, DEFAULT_VICTIM)
        hold = VDD if weak else 0.0
        v = run(Lc, C, L, ra, tr, rv, hold)
        kL = L[0, 1] / math.sqrt(L[0, 0] * L[1, 1])
        kC = -C[0, 1] / math.sqrt(C[0, 0] * C[1, 1])
        res.append(dict(aggressor=a, victim=b, layer=layer, Lc=Lc, gap=g, wa=wa, wb=wb, kL=kL, kC=kC, noise=v, margin=mfrac * VDD,
                        margin_src=msrc, weak=weak, rv=rv, ra=ra, tr=tr, C=C.tolist(), L=L.tolist()))
        lines.append(f"{a:18s} {b:20s} {layer:4s} {Lc:6.1f} {g:6.3f} {kL:6.3f} {kC:6.3f} {v * 1e3:9.0f} {mfrac * VDD * 1e3:9.0f}  "
                     f"{'pull-up' if weak else 'driver'} {rv:.0f} ohm")
    open(os.path.join(OUT, "xtalk.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(res, open(os.path.join(OUT, "xtalk.json"), "w"), indent=1)
    print("\n".join(lines))
    # benches for the assertion file: the driven and the weakly held victim with the least margin
    for kind, sel in (("driven", [r for r in res if not r["weak"]]), ("weak", [r for r in res if r["weak"]])):
        if not sel:
            continue
        r = min(sel, key=lambda r: r["margin"] - r["noise"])
        C, L = np.array(r["C"]), np.array(r["L"])
        lad, n = ladder(r["Lc"], C, L, r["ra"], r["tr"], r["rv"])
        txt = [f"* Crosstalk, {kind} victim with the least margin: {r['aggressor']} onto {r['victim']}, layer {r['layer']}, "
               f"{r['Lc']:.1f} mm at {r['gap']:.3f} mm", "* Generated by xtalk.py from the 3.1 copper (board dump) and fd2d.py.",
               ".include si-fast.values.inc",
               f".param RA={r['ra']} RV={r['rv']} VHOLD={'{VDD}' if r['weak'] else 0} C_RX={C_RX * 1e-12}", *lad,
               ".control", "tran 5p 40n", f"let hold = {'v(v0)[0]' if r['weak'] else '0'}",
               f"let nmax = vecmax(abs(v(v0) - hold))", f"let fmax = vecmax(abs(v(v{n}) - hold))",
               f"let xt_{kind} = max(nmax, fmax)", f"print xt_{kind}", ".endc", ".end"]
        open(os.path.join(OUT, f"xtalk_{kind}.cir"), "w").write("\n".join(txt) + "\n")
        print(f"bench xtalk_{kind}.cir: {r['aggressor']} -> {r['victim']} {r['noise'] * 1e3:.0f} mV, margin {r['margin'] * 1e3:.0f} mV ({r['margin_src']})")


if __name__ == "__main__":
    main()

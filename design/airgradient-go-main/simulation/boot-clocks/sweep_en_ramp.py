"""Sweep the assumed values of boot_en_ramp.cir: U7's POR level, the +3.3V capacitance, the soft-start slope.

The bench runs at the nominal values in boot-clocks.values.inc (written by assert_check.py). This script
copies the bench and that include into a scratch folder, replaces the swept .param lines, runs ngspice
and prints one row per case.

usage: python3 sweep_en_ramp.py SCRATCH_DIR [--ngspice /opt/homebrew/bin/ngspice] > sweep_en_ramp.txt
"""
import itertools, re, shutil, subprocess, sys, argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEAS = ['t_vdd28', 't_ramp', 't_en_rel', 't_stbl_margin', 'en_early_max', 'den_early_max', 't_rc_margin', 't_sw_before_boot']


def run(tmp, ngspice, over):
    inc = (HERE / 'boot-clocks.values.inc').read_text()
    for k, v in over.items():
        inc, n = re.subn(rf'^\.param {k}=.*$', f'.param {k}={v}', inc, flags=re.M)
        assert n == 1, k
    (tmp / 'boot-clocks.values.inc').write_text(inc)
    shutil.copy(HERE / 'boot_en_ramp.cir', tmp / 'boot_en_ramp.cir')
    out = subprocess.run([ngspice, '-b', 'boot_en_ramp.cir'], cwd=tmp, capture_output=True, text=True).stdout
    return {m: float(x) for m, x in re.findall(r'^(\w+)\s*=\s*([-+0-9.eE]+)', out, re.M) if m in MEAS}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('scratch'); ap.add_argument('--ngspice', default='ngspice')
    a = ap.parse_args()
    tmp = Path(a.scratch); tmp.mkdir(parents=True, exist_ok=True)
    print('V_por_tpl  C_3v3   S_ss    t_vdd28   t_ramp   t_en_rel  margin   en_early  den_early  rc_margin  sw_before_boot')
    for vpor, c, s in itertools.product([0.8, 1.2, 1.5, 1.8], ['35e-6', '46e-6', '80e-6'], [4400, 7000, 9600]):
        r = run(tmp, a.ngspice, {'V_por_tpl': vpor, 'C_3v3': c, 'S_ss': s})
        print(f"{vpor:<9}  {float(c)*1e6:>4.0f}uF {s:>6}  {r.get('t_vdd28', float('nan'))*1e6:7.1f}us {r.get('t_ramp', float('nan'))*1e6:6.1f}us "
              f"{r.get('t_en_rel', float('nan'))*1e3:7.2f}ms {r.get('t_stbl_margin', float('nan'))*1e3:7.2f}ms {r.get('en_early_max', float('nan')):7.3f}V "
              f"{r.get('den_early_max', float('nan')):8.3f}V {r.get('t_rc_margin', float('nan'))*1e6:8.1f}us {r.get('t_sw_before_boot', float('nan'))*1e3:8.2f}ms")


if __name__ == '__main__':
    main()

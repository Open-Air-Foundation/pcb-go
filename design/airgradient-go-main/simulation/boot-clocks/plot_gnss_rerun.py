"""Plot the 2026-12-01 GNSS benches: gnss_order.cir (VDD_BAK against VDD_GPS at power-up) and gnss_off.cir
(VDD_GPS after EN_SW goes low).

Copies the benches and boot-clocks.values.inc into a scratch folder, adds a control block that writes the
waveforms, runs ngspice and draws gnss_rerun1201.png beside this script.
usage: python3 plot_gnss_rerun.py SCRATCH_DIR [--ngspice /opt/homebrew/bin/ngspice]
"""
import argparse, shutil, subprocess
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument('scratch'); ap.add_argument('--ngspice', default='ngspice')
a = ap.parse_args()
tmp = Path(a.scratch); tmp.mkdir(parents=True, exist_ok=True)
shutil.copy(HERE / 'boot-clocks.values.inc', tmp)
for name, vecs in (('gnss_order', 'v(bak) v(baks) v(vdd) v(vddf)'), ('gnss_off', 'v(gps) v(gpss)')):
    cir = (HERE / f'{name}.cir').read_text().replace('.end\n', f'.control\nrun\nwrdata {name}.txt {vecs}\n.endc\n.end\n')
    (tmp / f'{name}_p.cir').write_text(cir)
    subprocess.run([a.ngspice, '-b', f'{name}_p.cir'], cwd=tmp, capture_output=True, text=True)
o = np.loadtxt(tmp / 'gnss_order.txt')
f = np.loadtxt(tmp / 'gnss_off.txt')
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
t = o[:, 0] * 1e3
ax[0].plot(t, o[:, 1], label='VDD_BAK, U9 typical')
ax[0].plot(t, o[:, 3], '--', label='VDD_BAK, U9 slowest (tSTR max)')
ax[0].plot(t, o[:, 5], label='VDD_GPS = +3.3V, nominal')
ax[0].plot(t, o[:, 7], '--', label='VDD_GPS = +3.3V, fast corner')
ax[0].axhline(1.44, color='grey', lw=0.6); ax[0].axhline(1.6, color='grey', lw=0.6, ls='--')
ax[0].text(2.0, 1.47, 'backup 0.8 x 1.8 V', fontsize=7); ax[0].text(2.0, 1.63, 'main 0.8 x 2.0 V', fontsize=7)
ax[0].set_xlim(0, 3); ax[0].set_xlabel('time after the cell is put in (ms)'); ax[0].set_ylabel('V')
ax[0].set_title('power-up order (TAU1113 Fig. 4: backup first)'); ax[0].legend(fontsize=7, loc='lower right'); ax[0].grid(lw=0.3)
ax[1].plot(f[:, 0], f[:, 1], label='VDD_GPS nominal (R80, 11.3 uF)')
ax[1].plot(f[:, 0], f[:, 3], '--', label='VDD_GPS slow corner (14.5 uF, 2 uA leakage)')
ax[1].axhline(0.3, color='grey', lw=0.6); ax[1].axvline(2.5, color='grey', lw=0.6, ls=':')
ax[1].text(2.55, 1.0, 'proposed firmware\noff time 2.5 s', fontsize=7)
ax[1].set_xlabel('time after EN_SW goes low (s)'); ax[1].set_ylabel('V'); ax[1].set_yscale('log'); ax[1].set_ylim(0.05, 4)
ax[1].set_title('switch-off: VDD_GPS below 0.3 V before re-power (Tuya 5.2.2)'); ax[1].legend(fontsize=7); ax[1].grid(lw=0.3, which='both')
plt.tight_layout(); plt.savefig(HERE / 'gnss_rerun1201.png', dpi=110)
print('wrote', HERE / 'gnss_rerun1201.png')

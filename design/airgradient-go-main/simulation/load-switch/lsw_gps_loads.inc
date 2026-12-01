* What hangs on VDD_SW as built on board 842d8600 (2026-12-01): JP5 bridged 1-2 joins VDD_SW to VDD_GPS;
* JP1-JP4, JP6-JP8 have pad 1 on +3.3V, so their nodes are not here. R80 51K is the discharge on VDD_SW.
* Node 'sw' is U25's output with C90 (lsw_switch_g.inc); 'gps' is U18 VCC (pin 8) with C65 and U27 VCC with C91.
* R_path_sw_g: all VDD_SW trace and via resistance (parasitics.json, 82.3 + 9.2 mOhm); R_gps_path: all VDD_GPS
* trace and via resistance (32.5 + 2.6 mOhm). Both upper bounds (sums of every segment). L_path_sw assumed.
R80 sw 0 {R80_dis}
Rpath sw fa {R_path_sw_g}
Lpath fa far {L_path_sw}
Rn_gps far gps {R_gps_path}
C65 gps c65 {C65_use}
Rc65 c65 0 5m
C91 gps c91 {C91_use}
Rc91 c91 0 30m
Cgint gps cgint {Cgint_use}
Rcgint cgint 0 20m
* TAU1113 VDD current: I_gnss_run from V_gnss_on (2.0 V, Tuya p8/p19) rising; stops below V_gnss_off (assumed).
* The hysteresis is a switch that sets the control node; the factor at the end only keeps the source quiet near 0 V.
Vone_g one_g 0 1
Sgps one_g ctl_g gps 0 SWGNSS
Rctl_g ctl_g 0 1meg
.model SWGNSS SW VT={(V_gnss_on+V_gnss_off)/2} VH={(V_gnss_on-V_gnss_off)/2} RON=1 ROFF=1e12
Bgps gps 0 I = {I_gnss_run}*v(ctl_g)*min(1, max(v(gps),0)/0.2)
* the module below its operating range (unpowered): one leakage, assumed
Rleak_gps gps 0 {R_leak_gps}
* VDD_BAK into VDD inside the module: none by Tuya p27 ('no diode between AVDD_BAK and VDD'); a parameter
Ibakvdd 0 gps {I_bak_vdd}

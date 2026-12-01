* What hangs on VDD_SW with the jumpers as built (case a: JP1-JP6 bridged 1-2 to VDD_SW).
* Node 'sw' is U25's output with C90; 'far' is the far end of the VDD_SW copper.
* R_path_sw: all VDD_SW trace and via resistance from the board (parasitics.json, 80.5 + 9.2 mOhm), an
* upper bound because the In3 pour is in parallel. L_path_sw: assumed.
Rpath sw fa {R_path_sw}
Lpath fa far {L_path_sw}
* VDD_SGP (JP1): C46 1 uF; R41 4.7 R to U10 VDD with C44 1 uF; SGP41 idle after VPOR 1.7 V (v1.0 p5, p11)
Rn_sgp far sgp 12.9m
C46 sgp c46 {C_1u}
Rc46 c46 0 10m
R41 sgp sgpv 4.7
C44 sgpv c44 {C_1u}
Rc44 c44 0 10m
Bsgp sgpv 0 I = {I_sgp_idle}*0.5*(1+tanh((v(sgpv)-1.7)/0.03))
* VDD_SHT (JP2): C39 0.1 uF; SHT4x power-up 50 uA above VPOR 1.08 V (v7.3 p9); heater by parameter
Rn_sht far sht 8.4m
C39 sht c39 {C_100n}
Rc39 c39 0 30m
Bsht sht 0 I = ({I_sht_pu}+{I_sht_heat})*0.5*(1+tanh((v(sht)-1.08)/0.03))
* VDD_SPL (JP3): C52, C57 0.1 uF; SPL07 has no datasheet here: draw assumed
Rn_spl far spl 12.0m
C52 spl c52 {C_100n}
Rc52 c52 0 30m
C57 spl c57 {C_100n}
Rc57 c57 0 30m
Bspl spl 0 I = {I_spl}*0.5*(1+tanh((v(spl)-1.5)/0.03))
* VDD_S12 (JP4): C50 1 uF; S12 draws up to its 20 mA peak (PSP15871 p3) while its internal
* capacitor charges (CCT 128 ms, p5); its start voltage is not given: V_s12_on assumed
Rn_s12 far s12 33.6m
C50 s12 c50 {C_1u}
Rc50 c50 0 10m
Bs12 s12 0 I = {I_s12_chg}*0.5*(1+tanh((v(s12)-{V_s12_on})/0.03))
* VDD_GPS (JP5): C65 10 uF and the module's own capacitance (assumed); TAU1113 21 mA from 2.0 V (p8)
Rn_gps far gps 26.2m
C65 gps c65 {C_10u}
Rc65 c65 0 5m
Cgint gps cgint {C_gnss_int}
Rcgint cgint 0 20m
Bgps gps 0 I = {I_gnss}*0.5*(1+tanh((v(gps)-{V_gnss_on})/0.03))
* VDD_CN3 (JP6): C40 1 uF; nothing plugged into CN3
Rn_cn3 far cn3 7.8m
C40 cn3 c40 {C_1u}
Rc40 c40 0 10m
Icn3 cn3 0 {I_cn3}

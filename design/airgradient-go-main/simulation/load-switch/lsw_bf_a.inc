* Back-feed model, case a (as built). U25 is off (ON/OFF held at 0 V by U17 P6).
* Everything that can feed the off rail is supplied from node 'bf' through Vbf, so i(Vbf) is the extra
* current the board draws from +3.3V with VDD_SW off (with the rail on and the bus idle these paths carry
* nothing: both ends of each pull-up sit at 3.3 V).
V33 p33 0 {V33_src}
Vbf p33 bf 0
XU25 bf sw en r1c1 r2pin TPS27081A KP1={KP1_u25} IOFF={I_u25_off}
R76 bf r1c1 {R76}
R77 r2pin 0 {R77}
C89 r1c1 sw {C89}
Ven en 0 0
C90 sw 0 {C90}
Rpath sw far {R_path_sw}
* the unpowered parts below their operating voltage: one leakage, assumed
Rleak far 0 {R_leak_sw}
* supply nodes (trace resistance from parasitics.json) and their capacitors
Rn_sgp far sgp 12.9m
C46 sgp 0 {C_1u}
R41 sgp sgpv 4.7
C44 sgpv 0 {C_1u}
Rn_sht far sht 8.4m
C39 sht 0 {C_100n}
Rn_spl far spl 12.0m
Cspl spl 0 {2*C_100n}
Rn_s12 far s12 33.6m
C50 s12 0 {C_1u}
Rn_gps far gps 26.2m
C65 gps 0 {C_10u}
Cgint gps 0 {C_gnss_int}
Rn_cn3 far cn3 7.8m
C40 cn3 0 {C_1u}
* what each part draws once its supply passes its start voltage
* SGP41 idle 34 uA typ after VPOR 1.7 V (v1.0 p5, p11)
Bsgp sgpv 0 I = {I_sgp_bf}*0.5*(1+tanh((v(sgpv)-1.7)/0.03))
* SHT4x idle 1 uA max above VPOR 1.08 V (v7.3 p9)
Bsht sht 0 I = 1u*0.5*(1+tanh((v(sht)-1.08)/0.03))
* SPL07: no datasheet; idle assumed 1 uA from 1.5 V
Bspl spl 0 I = 1u*0.5*(1+tanh((v(spl)-1.5)/0.03))
* S12: average 34 uA (PSP15871 p3) from an assumed start voltage V_s12_bf_on
Bs12 s12 0 I = {I_s12_bf}*0.5*(1+tanh((v(s12)-{V_s12_bf_on})/0.03))
* TAU1113: runs from 2.0 V (main supply minimum, Tuya p8) and draws 21 mA (p8); stops below V_gnss_off
* (assumed). The hysteresis makes it start, pull the rail down, stop and start again.
Sgps gps gl gps 0 SWGNSS
.model SWGNSS SW VT={(V_gnss_on+V_gnss_off)/2} VH={(V_gnss_on-V_gnss_off)/2} RON=0.1 ROFF=1e12
Rgl gl 0 {V_gnss_on/I_gnss}
* ESD diodes of the unpowered pins: assumed model, one per pin
.model DESD D IS={IS_esd} N={N_esd} RS={RS_esd}
* SDA: R26 4.7K from +3.3V; clamps into U10, U12, U13, U16 (CN3 has nothing plugged)
Vsda bf sdar 0
R26 sdar sda {R26_sda}
Vd_u10_sda sda d1 0
D_u10_sda d1 sgpv DESD
Vd_u12_sda sda d2 0
D_u12_sda d2 sht DESD
Vd_u13_sda sda d3 0
D_u13_sda d3 spl DESD
Vd_u16_sda sda d4 0
D_u16_sda d4 s12 DESD
* SCL: R30 4.7K
Vscl bf sclr 0
R30 sclr scl {R30_scl}
Vd_u10_scl scl d5 0
D_u10_scl d5 sgpv DESD
Vd_u12_scl scl d6 0
D_u12_scl d6 sht DESD
Vd_u13_scl scl d7 0
D_u13_scl d7 spl DESD
Vd_u16_scl scl d8 0
D_u16_scl d8 s12 DESD
* U0RXD: U4 RXD0 weak pull-up 45 kOhm (module v1.4 Table 6-3; on from reset, chip v1.5 Table 2-1)
* through R75 to U18 TXD1
Vrx bf rxw 0
Rwpu rxw u0rxd {R_wpu}
R75 u0rxd mcurx {R75_rx}
Vd_u18_txd mcurx d9 0
D_u18_txd d9 gps DESD

* Case b adds U17 (VDD_EXP) and U14 (VDD_ACC) to the off rail.
Rn_exp far exp 13.7m
Cexp exp 0 {2*C_100n}
Rn_acc far acc 14.7m
Cacc acc 0 {C_10u+2*C_100n}
* TCA6408A standby 1 uA typ above VPOR (SCPS192E p7); LIS2DH12 power-down 0.5 uA (Rev 6 p12)
Bexp exp 0 I = 1u*0.5*(1+tanh((v(exp)-1.4)/0.03))
Bacc acc 0 I = 0.5u*0.5*(1+tanh((v(acc)-1.71)/0.03))
* SDA clamps of U14 (Vin <= Vdd_IO + 0.3 V, Rev 6 Table 9) and U17 (IIOK for VO > VCCI, SCPS192E p5)
Vd_u14_sda sda d10 0
D_u14_sda d10 acc DESD
Vd_u17_sda sda d11 0
D_u17_sda d11 exp DESD
* SCL clamp of U14 only: U17 SCL has no upper clamp (IIK only for VI < 0, SCPS192E p5)
Vd_u14_scl scl d12 0
D_u14_scl d12 acc DESD
* EXP_RST: U4 IO27 kept high (CHANGES-v3 firmware note) feeds VDD_EXP straight through R60 100K;
* R_io27 is set by the bench: the pad driver while awake, released (1e12) in deep sleep
Vrst bf rst 0
Rio27 rst exprst {R_io27}
R60 exprst exp 100k
* U17 P-ports (EN_PM1/R38, CHG_INT/R62, INT, EN_SW/R33, ePaper RES): ESD diode to GND only
* (SCPS192E Figure 8-2), so no path into VCCP; U17 INT is open drain with no upper clamp.

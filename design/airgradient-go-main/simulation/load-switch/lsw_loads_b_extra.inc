* Case b adds JP7 and JP8 on VDD_SW: VDD_EXP (U17, C63, C70) and VDD_ACC (U14, C56, C60, C74).
Rn_exp far exp 13.7m
C63 exp c63 {C_100n}
Rc63 c63 0 30m
C70 exp c70 {C_100n}
Rc70 c70 0 30m
* TCA6408A 15 uA operating max (SCPS192E p7) above VPOR 1.4 V max
Bexp exp 0 I = 15u*0.5*(1+tanh((v(exp)-1.4)/0.03))
Rn_acc far acc 14.7m
C56 acc c56 {C_100n}
Rc56 c56 0 30m
C60 acc c60 {C_10u}
Rc60 c60 0 5m
C74 acc c74 {C_100n}
Rc74 c74 0 30m
* LIS2DH12: boot current not given; 185 uA (HR 1.344 kHz, Rev 6 Table 12 p17) taken as the draw
Bacc acc 0 I = {I_acc}*0.5*(1+tanh((v(acc)-1.71)/0.03))

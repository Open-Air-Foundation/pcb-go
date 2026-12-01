* U25 with R76, R77, C89 and C90, board 842d8600 (as lsw_switch.inc; U25's off-state leakage I_u25_off_hot).
* Nodes vin25 (+3.3V at U25), en (EN_SW), sw (VDD_SW at U25). Vsense25 carries Q1's current only.
Vsense25 vin25 vin25i 0
XU25 vin25i sw en r1c1 r2pin TPS27081A KP1={KP1_u25} IOFF={I_u25_off_hot}
R76 vin25 r1c1 {R76}
R77 r2pin 0 {R77}
C89 r1c1 sw {C89}
C90 sw c90 {C90_use}
Rc90 c90 ec90 30m
Lc90 ec90 0 0.4n
* EN_SW: R33 1M to +3.3V near U17, the line's capacitance, U17 P6 and its low-side driver
R33 u4 en {R33_pu}
Cen en 0 {C_en}
Sp6 en 0 p6ctl 0 SWP6
.model SWP6 SW VT=0.5 VH=0.1 RON=25 ROFF=1e12

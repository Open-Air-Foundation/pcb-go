* The two UART lines between U4 and U18 on board 842d8600, and what they push into VDD_GPS with the rail off.
* TX: U4 U0TXD (pin 39) -> R74 499R -> /MCU_TX -> D9 RB751V40 cathode; anode = Net-(D9-A) = U18 RXD1 (pin 3), with
*     R79 51K to VDD_GPS. D9 has no datasheet in documents/: forward drop assumed (IS_d9), reverse leakage is the
*     parameter I_d9_r at 3.3 V, drawn as a resistor across the diode (R_d9r = 3.3 V / I_d9_r).
* RX: U18 TXD1 (pin 2) -> U27 A (pin 2); U27 Y (pin 4) -> /MCU_RX -> R75 499R -> U4 U0RXD (pin 40), whose weak
*     pull-up (45 kOhm typ, module v1.4 Table 6-3 p32) is on from reset (chip v1.5 Table 2-1 p20). U27 has no
*     datasheet in documents/: with VCC = VDD_GPS off its output is high-Z (Ioff); the parameter I_u27_off at 3.3 V
*     is drawn as a resistor from Y to VCC (worst place for it to go).
* Node names: u33 (+3.3V for these sources, through Vbf so that i(Vbf) is their current), gps (VDD_GPS).
* U0TXD state by parameter R_txh (pull to +3.3V) and R_txl (pull to GND): driven high = R_tx_drv / 1e12.
Rtxh u33 u0txd {R_txh}
Rtxl u0txd 0 {R_txl}
R74 u0txd mcutx {R74_tx}
D9 rxd1 mcutx D9_RB751
.model D9_RB751 D IS={IS_d9} N=1.0 RS=5
Rd9r mcutx rxd1 {3.3/I_d9_r}
R79 gps rxd1 {R79_pu}
* U18 RXD1 input: ESD diode to VDD (assumed, as the earlier benches), input leakage 1 uA max (Tuya Table 7 p18) ignored
Desd_rxd1 rxd1 gps DESD
.model DESD D IS={IS_esd} N={N_esd} RS={RS_esd}
* U0RXD weak pull-up through R75 into U27 Y (Ioff)
Rwpu u33 u0rxd {R_wpu}
R75 u0rxd mcurx {R75_rx}
Ru27off mcurx gps {3.3/I_u27_off}

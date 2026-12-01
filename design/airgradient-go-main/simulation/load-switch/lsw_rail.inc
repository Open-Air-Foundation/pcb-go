* +3.3V rail for the load-switch benches (flat include; nodes p33u8, u4, vin25).
* U8 TPS63802: a source behind 5 mOhm and L_u8, fitted by fit_u8.py to SLVSEU9D Figure 10-21 (p25,
* MODE low as on GO, 0.9 A step, -139.41 mV). No control loop: it shows the first droop only.
Vr33 r33 0 {V33_src}
Rr33 r33 x33 5m
Lr33 x33 p33u8 {L_u8}
* output capacitors at U8 (C36, C37 22 uF 0805; C17, C24 0.1 uF), effective at 3.3 V: assumed
Cu8 p33u8 cu8 {C_u8_eff}
Rcu8 cu8 ecu8 3m
Lcu8 ecu8 0 0.5n
* copper U8 -> U4 and U8 -> U25 VIN (assumed; +3.3V has the In2 plane)
Rp4 p33u8 a4 {R_33_br}
Lp4 a4 u4 {L_33_br}
Rp25 p33u8 a25 {R_33_br}
Lp25 a25 vin25 {L_33_br}
* capacitance at U4 (C21 22 uF 0402 and the module's own), effective: assumed
Cu4 u4 cu4 {C_u4_eff}
Rcu4 cu4 ecu4 5m
Lcu4 ecu4 0 0.4n
* U4 load while awake: assumed
Iu4 u4 0 {I_u4_base}

* Parts added to board_bat.inc for the reversed-cell benches (DC).
* U3's ESD/substrate diodes from VSS to each pin that touches the cell side (SLUSBV9D 8.2.3.9 names
* the substrate diode; its saturation current is not published: IS_sub is an assumed, swept value).
Vid   vss  vssd  0
Du3a  vssd vpwr  dsub
Du3b  vssd vbat  dsub
Du3c  vssd srp   dsub
Du3d  vssd srn   dsub
Du3e  vssd packp dsub
* U5 BAT, U9 IN and U19 VIN2 to their ground (substrate diodes, same assumed model)
Du5   gnde pack  dsub
Du9   gnde packq dsub
Du19  gnde sys19 dsub
.model dsub d(is={IS_sub} n=1)
* off-state leakage of each FET half at its worst (SLPS494C p3: IS1S2 1.0 uA max at 9.6 V)
Rlk6a q6d cellm {9.6/I_leak_Q}
Rlk6b q6d batm  {9.6/I_leak_Q}
Rlk3c q3d rs    {9.6/I_leak_Q}
Rlk3d q3d packq {9.6/I_leak_Q}
* measured quantities
Bpkmin m_pkmin 0 V = min(min(v(pack),v(packq)),v(sys19)) - v(gnde)
Bvss6  m_vss6  0 V = abs(v(cellm)-v(batm))
Bvgs3n m_vgs3n 0 V = min(v(q3g1)-v(rs), v(q3g2)-v(packq))
* DC paths for the nodes between two capacitors in series (C75/C82, C73/C72): without them the DC
* matrix is singular and ngspice falls back to a transient op that does not settle
Rmid  mid   gnde  100g
Rm72  m72   packq 100g

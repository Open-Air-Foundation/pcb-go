* Battery side of the GO main board 3.1 (35a7ebf, board 8c3e6696) for the insertion benches.
* Floating: it touches the cell only at bt1p (BT1 pin 1, /BAT+) and bt1m (BT1 pin 2, /BT1-), so the
* bench chooses the reference node. Values come from battery.values.inc (battery.json).
* Topology from the netlist (sch.net); copper resistances quoted from the DC solver
* (Reports power-path-2026-11-24 and R-V3-57); loop inductances are named, assumed values.
*
* minus side: BT1- copper, F2, CELL- zone, Q6 (two halves, gates via R68), BAT- zone, NT1 to GND
Rbt1m   bt1m  f2a    {R_BT1m_cu}
Rf2     f2a   f2b    {R_F2_min}
Rcellm  f2b   cellm  {R_CELLm_cu}
M6a     q6d   q6g    cellm  nq6
M6b     q6d   q6g    batm   nq6
Rq6g    q6gr  q6g    0.073
Rr68    rs    q6gr   {R68}
Rbatm   batm  gndw   {R_BATm_cu}
* GND planes In1/In4 from NT1 (west strip) round the cell cut-out to the east strip (C82, U3, Q3)
Lext    gndw  gx     {L_ext}
Rgnd    gx    gnde   {R_gnd_cu}
* BAT+ at the contact: C75 in series with C82 to GND (R-V3-20)
Rbp     bt1p  batpc  0.5m
Cc75    batpc m75a   {C75}
Rc75    m75a  m75b   {ESR_mlcc}
Lc75    m75b  mid    {ESL_mlcc}
Cc82    mid   m82a   {C82}
Rc82    m82a  m82b   {ESR_mlcc}
Lc82    m82b  gnde   {ESL_mlcc}
* BAT+ from the contact to R8 and U3's filters
Lbatp   batpc bp1    {L_batp}
Rbatp   bp1   batp   {R_batp_cu}
Rr8     batp  rs0    {R8}
Rrs     rs0   rs     {R_rs_cu}
* U3 BQ27742-G1 filters (SLUSBV9D Fig 19 topology); VSS is the gauge's BAT- island (node vss)
Rr6     batp  vbat   {R6}
Cc9     vbat  c9a    {C9}
Rc9     c9a   vss    {ESR_mlcc}
Rr9     batp  vpwr   {R9}
Cc13    vpwr  c13a   {C13}
Rc13    c13a  vss    {ESR_mlcc}
* U3's supply current, about 167 uA at 4.2 V (SLUSBV9D 6.3 ICC), only while VPWR is above VSS
Bicc    vpwr  vss    I = max(v(vpwr,vss),0)/25k
Rr5     batp  srn    {R5}
Cc5     batp  srn    {C5}
Rr12    rs    srp    {R12}
Cc10    srp   batp   {C10}
Cc7     srp   srn    {C7}
Csrn    srn   vss    10p
Csrp    srp   vss    10p
Cc26    reg25 vss    {C26}
Rreg    reg25 vss    1meg
Rr13    packq packp  {R13}
Cc16    packp vss    {C16}
Rpkp    packp vss    10meg
* the gauge's BAT- track back to Q6 (B.Cu and F.Cu, 0.2 mm, about 61 mm)
Lbatm   vss   bm1    {L_batm}
Rbatmt  bm1   batm   {R_batm_track}
* Q3: CHG half (S1 on BAT+_RS), DSG half (S2 on Pack+); U3's charge pumps behind R_cp, then R17/R20
M3c     q3d   q3g1   rs     nhalf
M3d     q3d   q3g2   packq  nhalf
Bchg    chgp  vss    V = time > {t_por} ? 2*v(vpwr,vss)-0.2 : 0
Rcpc    chgp  chg    {R_cp}
Rr17    chg   q3g1   {R17}
Bdsg    dsgp  vss    V = time > {t_dsg} ? 2*v(vpwr,vss)-0.2 : 0
Rcpd    dsgp  dsg    {R_cp}
Rr20    dsg   q3g2   {R20}
Cc73    rs    m72    {C73}
Cc72    m72   packq  {C72}
* Pack+: C35 and U9 at Q3, copper to U5, C22 at U5 BAT
Cc35    packq c35a   {C35}
Rc35    c35a  gnde   {ESR_mlcc}
Rpack   packq pk1    {R_pack_cu}
Lpack   pk1   pack   5n
Cc22    pack  c22a   {C22}
Rc22    c22a  gnde   5m
* U5 BQ25628: BATFET, 20 mOhm (RBATFET 15-25 mOhm, SLUSEG4C p10) once BAT is above VBAT_UVLOZ
* (2.4 V typ, p9) with no VBUS, as a smooth switch; its body diode BAT -> SYS
Bbf     pack  sys    I = v(pack,sys)*50*0.5*(1+tanh((v(pack,gnde)-2.4)*20))
Dbf     pack  sys    dbody
Cc4     sys   c4a    {C4}
Rc4     c4a   gnde   5m
Cc11    sys   c11a   {C11}
Rc11    c11a  gnde   5m
Rsys    sys   sys19  {R_cu_sys}
Cc66    sys19 c66a   {C66}
Rc66    c66a  gnde   10m
.model dbody d(is=1e-9 n=1.2 rs=20m)
* measured quantities (differential, as each pin sees them)
Bu3max  m_u3max 0 V = max(max(v(vpwr),v(vbat)),max(max(v(srp),v(srn)),v(packp))) - v(vss)
Bu3min  m_u3min 0 V = min(min(v(vpwr),v(vbat)),min(min(v(srp),v(srn)),v(packp))) - v(vss)
Bpack   m_pack  0 V = v(pack) - v(gnde)
Bsys    m_sys   0 V = v(sys19) - v(gnde)
Bvgs6x  m_vgs6x 0 V = max(v(q6g)-v(cellm), v(q6g)-v(batm))
Bvgs6n  m_vgs6n 0 V = min(v(q6g)-v(cellm), v(q6g)-v(batm))
Bvds6   m_vds6  0 V = max(v(q6d)-v(cellm), v(q6d)-v(batm))
Bvgs3   m_vgs3  0 V = max(abs(v(q3g1)-v(rs)), abs(v(q3g2)-v(packq)))
* 1 while the sense voltage on R8 is above the lowest SCD trip (SLUSBV9D 6.13: 0.98*VSCD - 3.125 mV)
Bscd    m_scd   0 V = (v(batp)-v(rs0)) > {VSCD_DF*0.98-3.125m} ? 1 : 0
* keep floating sub-networks solvable
Rfl1    gnde  0  100g
Rfl2    vss   0  100g
Rfl3    q3d   0  100g
Rfl4    q6d   0  100g

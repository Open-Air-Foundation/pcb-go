"""Step 1 of the PCB ECO 2026-12-01 (GO main 3.1, GNSS-only load switch): pad nets that changed, done in one session
so no pad is ever saved sitting on copper of another net.
- JP1-JP4, JP6 turn 180 degrees about pad 2: pad 1 (bridged side) lands on the +3.3V copper, pad 3 on VDD_SW.
- Net-(U16-EN) becomes /S12_EN (its copper too); U17 pad 10 (P7) joins it.
- U18 pad 2 -> /GNSS/GNSS_TXD, pad 3 -> Net-(D9-A); the MCU_RX/MCU_TX pieces that touch those pads are removed."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM; mm = lambda v: v / 1e6
def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
for r in ["JP1", "JP2", "JP3", "JP4", "JP6"]:
    fp = b.FindFootprintByReference(r)
    p2 = [p for p in fp.Pads() if p.GetNumber() == "2"][0].GetPosition()
    assert abs(p2.x - fp.GetPosition().x) < 1000 and abs(p2.y - fp.GetPosition().y) < 1000, r
    before = {p.GetNumber(): (p.GetPosition().x, p.GetPosition().y, p.GetNetname()) for p in fp.Pads()}
    fp.Rotate(fp.GetPosition(), pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T))
    for p in fp.Pads():
        n = p.GetNumber()
        if n == "1": p.SetNet(net("+3.3V"))
        if n == "3": p.SetNet(net("VDD_SW"))
    after = {p.GetNumber(): (p.GetPosition().x, p.GetPosition().y, p.GetNetname()) for p in fp.Pads()}
    # pad 1 now stands where pad 3 stood with the same net, and the other way round
    assert abs(after["1"][0] - before["3"][0]) < 1000 and abs(after["1"][1] - before["3"][1]) < 1000 and after["1"][2] == before["3"][2], r
    assert abs(after["3"][0] - before["1"][0]) < 1000 and after["3"][2] == before["1"][2], r
    print(r, "rot", fp.GetOrientationDegrees(), "side", "B" if fp.IsFlipped() else "F")
old, new = b.FindNet("Net-(U16-EN)"), net("/S12_EN")
k = 0
for t in b.GetTracks():
    if t.GetNetCode() == old.GetNetCode():
        t.SetNet(new); k += 1
for r, n in [("R44", "1"), ("U16", "5"), ("U17", "10")]:
    [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n][0].SetNet(new)
print("S12_EN: copper pieces renamed", k)
u18 = b.FindFootprintByReference("U18")
for p in u18.Pads():
    if p.GetNumber() == "2": p.SetNet(net("/GNSS/GNSS_TXD"))
    if p.GetNumber() == "3": p.SetNet(net("Net-(D9-A)"))
GONE = [("/MCU_RX", (141.501559, 62.4025), (142.049, 62.4025)), ("/MCU_RX", (142.049, 62.4025), (144.0615, 60.39)),
        ("/MCU_TX", (142.05, 63.502), (144.912, 60.64)), ("/MCU_TX", (142.05, 63.502), (141.502, 63.502))]
near = lambda a, q: abs(mm(a.x) - q[0]) < 0.002 and abs(mm(a.y) - q[1]) < 0.002
for n, a, c in GONE:
    hit = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == n and
           ((near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)))]
    assert len(hit) == 1, (n, a, c, len(hit))
    b.Remove(hit[0])
print("removed", len(GONE), "MCU pieces at U18 pads 2/3")
pcbnew.SaveBoard(sys.argv[1], b)

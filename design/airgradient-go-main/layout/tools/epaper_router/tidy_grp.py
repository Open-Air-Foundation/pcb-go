"""Run pcb_tidy on the epaper group only: everything else locked for the run, lock states restored after.
usage: KPY tidy_grp.py BOARD"""
import sys, subprocess, json
import pcbnew
path = sys.argv[1]
KPY = sys.executable
NETS = {"/GDR", "/RESE", "Net-(C41-Pad2)", "Net-(C58-Pad2)", "Net-(C53-Pad2)", "/PREVGH", "Net-(C51-Pad2)", "/PREVGL", "/VCOM", "Net-(Q5-D)", "Net-(C48-Pad2)"}
b = pcbnew.LoadBoard(path)
grp = next(g for g in b.Groups() if g.GetName() == "epaper")
mine = {t.m_Uuid.AsString() for t in grp.GetItems()}
was_unlocked = [t.m_Uuid.AsString() for t in b.GetTracks() if not t.IsLocked() and t.m_Uuid.AsString() not in mine]
for t in b.GetTracks():
    if t.m_Uuid.AsString() in mine: t.SetLocked(False)
    else: t.SetLocked(True)
pcbnew.SaveBoard(path, b)
r = subprocess.run([KPY, "/Users/formylife/.claude/skills/pcb-design/scripts/pcb_tidy.py", path, "--pour-nets", "GND", "--chamfer", "0.3"], capture_output=True, text=True)
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "stdpbase" not in l and "Debug" not in l)[-3000:])
b = pcbnew.LoadBoard(path)
grp = next(g for g in b.Groups() if g.GetName() == "epaper")
wu = set(was_unlocked)
for t in b.GetTracks():
    u = t.m_Uuid.AsString()
    if u in wu: t.SetLocked(False)
    elif t.GetNetname() in NETS and not t.IsLocked():
        if t.GetParentGroup() is None: grp.AddItem(t)
        t.SetLocked(True)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("restored locks; %d items were unlocked before and stay so" % len(wu))

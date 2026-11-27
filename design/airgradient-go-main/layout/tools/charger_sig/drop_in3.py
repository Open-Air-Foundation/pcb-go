"""Drop the copied In3 pieces of group 'chg-sig' (In3 stays closed to signals: the VDD_SW pour). usage: KPY drop_in3.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); g = next(g for g in b.Groups() if g.GetName() == "chg-sig"); n = 0
for i in list(g.GetItems()):
    if i.GetClass() == "PCB_TRACK" and i.GetLayer() == pcbnew.In3_Cu: b.Delete(i); n += 1
pcbnew.SaveBoard(sys.argv[1], b); print("In3 pieces dropped:", n)

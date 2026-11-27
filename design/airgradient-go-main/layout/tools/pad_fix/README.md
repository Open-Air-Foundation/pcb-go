# Tools of the pad-entry step (2026-11-26)

How `../../relayout_2026-11-26_pad_entries.json` was made (after `relayout_2026-11-26_pad_centres.py`). Tanapat asked for
every pad of every part to be checked ("เช็คทุกตัวที่อยู่ใน pcb ทุก pad"), saw the audit, and said "แก้ทั้งหมด". On a copy in a
folder with the project files, in this order (scratch `step64/pipeline.sh`):

    KPY u22_sliver.py w/b.kicad_pcb                       # two GND pieces wholly inside U22.15, joined to nothing
    KPY ../angles/pad_centres.py w/b.kicad_pcb            # ends inside a pad, more than 0.01 mm off, carried to the centre
    KPY pad_fix_hand.py w/b.kicad_pcb stubs               # stubs left inside pads whose track already reaches the centre
    KPY ../angles/pad_centres.py w/b.kicad_pcb            # the ends those stubs blocked
    KPY pad_fix_hand.py w/b.kicad_pcb hand                # nine pads by hand (edge, through, T, crossing; the PMID via)
    KPY via_off_pad.py w/b.kicad_pcb --keep U5.15,U5.16,L1.1:in,U17.17,C9.1,R18.1 \
        --shrink "<signal nets>" --shrink-last "GND,+3.3V"  # vias off the pads (rule 7)
    KPY pad_fix_hand.py w/b.kicad_pcb vias                # C9.1 and R18.1 by hand

The audit itself (`pad_audit.py`, `via_pad.py`) is in `Reports/GO-v3-new-layout-2026-11-21/check-2026-11-26-c6b06365/pad_audit/`:
it groups the pieces touching each pad into tracks and says per track whether it reaches the centre (within 0.01 mm), ends
inside off it, ends on the edge, runs through, joins on a T inside, or crosses the pad without reaching the centre.

`via_off_pad.py` moves a via along one of the 8 grid directions to the first spot 0.051 mm clear of every pad and checks
the via against other-net copper on all layers (0.1 mm, holes 0.2 mm, hole to hole 0.2 mm) and the via keep-out areas.
The tracks on the via follow: lengthened or shortened along the move, a grid piece from the old spot, the last piece drawn
again, or the whole chain drawn again from the pad's centre; it keeps the choice with the fewest pieces in the end. A pad
the via joined only by lying on it gets a track from its centre. Last resort: the centre of the pad (a via in pad, filled
and capped as the order says).

Traps met, each found by the checks after a run, not before:
- a track can end anywhere inside a via's copper, not only at its centre (U7.1): count those ends as joined, and take the
  nearer end of a piece whose both ends lie in the via (FPC1.12), or the move leaves a free end;
- whether a pad stays joined must follow the track's chain to the pad's centre, through nodes inside the pad: looking at
  the first piece only drew a second track to the pad and closed loops (U15.1, FPC1.12); stopping at the pad's edge left
  ends inside pads (D3.1, C41.2);
- two pieces on the same chain must not both be edited (one redrawn, the other stubbed: a free end);
- judge() checks bends and clearance but not short 45-degree cuts: a stub from the old spot made one (R66.1 /MOSI);
- the hand stage must check the via itself on every layer: C9.1's first spot shorted /SCL on In3 (DRC caught it);
- `pad_centres.py` with 0.005 mm made 55 jogs of 3-10 um for ends the router grid had left 0.005-0.007 mm off: 0.01 mm.

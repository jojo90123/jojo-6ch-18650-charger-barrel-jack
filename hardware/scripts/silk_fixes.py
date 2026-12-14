#!/usr/bin/env python3
"""Apply final silk-position tweaks to the routed board (mirrors build_board.py)."""
import pcbnew
from pcbnew import FromMM as MM
PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
b = pcbnew.LoadBoard(PCB)
moves = {"J1": (115.3, 103.3)}
for n, (x, y) in zip((1, 2, 3), ((112.2, 117.0), (112.2, 133.4), (112.2, 149.8))):
    moves[f"U{n}"] = (x + 5.0, y + 9.05)
for ref, (x, y) in moves.items():
    b.FindFootprintByReference(ref).Reference().SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
for z in b.Zones():
    z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.18))
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)

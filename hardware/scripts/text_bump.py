#!/usr/bin/env python3
"""Raise silk text below 0.8 mm to 0.8 mm where DRC shows no new silk overlap/over-copper/edge issue."""
import json, subprocess, pcbnew
from pcbnew import FromMM as MM, ToMM as TM
PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
TRY_MIN = float(__import__("sys").argv[1]) if len(__import__("sys").argv) > 1 else 0.6


def texts(b):
    out = []
    for f in b.GetFootprints():
        for t in [f.Reference()] + [i for i in f.GraphicalItems() if isinstance(i, pcbnew.PCB_TEXT)]:
            if t.IsVisible() and t.GetLayer() == pcbnew.F_SilkS:
                out.append((f.GetReference() + ":" + t.GetText(), t))
    for d in b.GetDrawings():
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_SilkS:
            out.append(("board:" + d.GetText() + "@%.1f,%.1f" % (TM(d.GetPosition().x), TM(d.GetPosition().y)), d))
    return out


b = pcbnew.LoadBoard(PCB)
orig = {}
for key, t in texts(b):
    h = TM(t.GetTextHeight())
    if TRY_MIN - 1e-6 <= h < 0.8 - 1e-6:
        orig[key] = (t.GetTextHeight(), t.GetTextWidth(), t.GetTextThickness())
        t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        t.SetTextThickness(max(t.GetTextThickness(), MM(0.15)))
pcbnew.SaveBoard(PCB, b)
print("bumped", len(orig))
for it in range(6):
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "-o", "/tmp/fixwork/tb.json", PCB], capture_output=True)
    d = json.load(open("/tmp/fixwork/tb.json"))
    bad = set()
    for v in d["violations"]:
        if v["type"] in ("silk_overlap", "silk_over_copper", "silk_edge_clearance", "text_on_edge"):
            for i in v["items"]:
                bad.add(i["uuid"])
    b = pcbnew.LoadBoard(PCB)
    reverted = 0
    for key, t in texts(b):
        if key in orig and t.m_Uuid.AsString() in bad:
            h, w, th = orig[key]
            t.SetTextSize(pcbnew.VECTOR2I(w, h)); t.SetTextThickness(th)
            reverted += 1
            del orig[key]
    print("iter", it, "silk issues", len(bad), "reverted", reverted)
    if not reverted:
        break
    pcbnew.SaveBoard(PCB, b)
print("kept bumped:", sorted(orig))

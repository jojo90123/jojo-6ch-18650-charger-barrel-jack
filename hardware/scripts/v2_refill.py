#!/usr/bin/env python3
"""Refill all zones with the live project's netclasses and report GND islands with no pad/via."""
import os, sys, pcbnew
from pcbnew import ToMM as T
DST = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
b = pcbnew.LoadBoard(DST)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(DST)
anchors = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == "GND":
            for L in anchors:
                if p.IsOnLayer(L): anchors[L].append(p.GetPosition())
for t in b.GetTracks():
    if t.GetNetname() == "GND":
        if t.Type() == pcbnew.PCB_VIA_T:
            for L in anchors: anchors[L].append(t.GetPosition())
        else:
            anchors[t.GetLayer()].append(t.GetStart())
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != "GND": continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(L): continue
        poly = z.GetFilledPolysList(L)
        for i in range(poly.OutlineCount()):
            ok = any(poly.Contains(a, i) for a in anchors[L])
            if not ok:
                bb = poly.Outline(i).BBox()
                print("ISLAND", b.GetLayerName(L), f"({T(bb.GetLeft()):.2f},{T(bb.GetTop()):.2f})-({T(bb.GetRight()):.2f},{T(bb.GetBottom()):.2f})", "area mm2", round(poly.Outline(i).Area() / 1e12, 2))
print("refilled", DST)
sys.stdout.flush(); os._exit(0)

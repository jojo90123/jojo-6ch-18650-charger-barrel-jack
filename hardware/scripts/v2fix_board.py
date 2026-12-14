#!/usr/bin/env python3
"""Review-v2 fixes. Idempotent: always starts from backup_before_review_v2_fixes and writes the live board."""
import math, pcbnew
from pcbnew import FromMM as F, ToMM as T
SRC = "/workspace/charger6/backup_before_review_v2_fixes/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
DST = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
LIB = "/workspace/charger6/pcb/Charger.pretty"
import shutil
shutil.copy('/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pro', '/tmp/v2fix/src.kicad_pro')
shutil.copy(SRC, '/tmp/v2fix/src.kicad_pcb')
b = pcbnew.LoadBoard('/tmp/v2fix/src.kicad_pcb')
V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))
net = lambda n: b.FindNet(n)
log = []
TR = list(b.GetTracks())
kill = []

def near(p, x, y, tol=0.02):
    return abs(T(p.x) - x) < tol and abs(T(p.y) - y) < tol

def find_track(x0, y0, x1, y1, netname=None, layer=None):
    for t in TR:
        if t in kill: continue
        if t.Type() != pcbnew.PCB_TRACE_T: continue
        if netname and t.GetNetname() != netname: continue
        if layer is not None and t.GetLayer() != layer: continue
        s, e = t.GetStart(), t.GetEnd()
        if (near(s, x0, y0) and near(e, x1, y1)) or (near(s, x1, y1) and near(e, x0, y0)):
            return t
    raise SystemExit(f"track not found {netname} ({x0},{y0})-({x1},{y1})")

def find_via(x, y, netname=None):
    for t in TR:
        if t.Type() == pcbnew.PCB_VIA_T and near(t.GetPosition(), x, y) and (netname is None or t.GetNetname() == netname):
            return t
    raise SystemExit(f"via not found {netname} ({x},{y})")

def add_track(pts, netname, layer, w):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x0, y0)); t.SetEnd(V(x1, y1))
        t.SetWidth(F(w)); t.SetLayer(layer); t.SetNet(net(netname)); b.Add(t)

def add_via(x, y, netname, d=0.7, drill=0.35):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(F(d)); v.SetDrill(F(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net(netname)); b.Add(v)

# ---------------- C1: J1 generic DC-005 footprint, pads 2 AND 3 on GND ----------------
old = b.FindFootprintByReference("J1")
new = pcbnew.FootprintLoad(LIB, "DC005_RA")
new.SetFPID(old.GetFPID())
new.SetPosition(old.GetPosition()); new.SetOrientation(old.GetOrientation())
new.SetReference("J1"); new.SetValue(old.GetValue())
for attr in ("Position", "TextSize", "TextThickness", "Visible", "TextAngle"):
    getattr(new.Reference(), "Set" + attr)(getattr(old.Reference(), ("Is" if attr == "Visible" else "Get") + attr)())
for fld in old.GetFields():
    if fld.GetName() not in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
        new.SetField(fld.GetName(), fld.GetText())
b.Remove(old); b.Add(new)
for p in new.Pads():
    p.SetNet(net({"1": "VIN", "2": "GND", "3": "GND"}[p.GetNumber()]))
p1 = [p for p in new.Pads() if p.GetNumber() == "1"][0].GetPosition()
t = find_track(112.50, 113.80, 118.85, 113.80, "VIN")
if near(t.GetStart(), 112.50, 113.80): t.SetStart(p1)
else: t.SetEnd(p1)
log.append(f"J1 replaced; pad1 VIN @({T(p1.x):.2f},{T(p1.y):.2f}); pads 2+3 GND")
# move the stray sleeve '-' mark (was beside the old right-hand lug) next to the front lug
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText() == "-" and near(d.GetPosition(), 118.90, 113.80, 0.05):
        d.SetPosition(V(116.45, 107.62)); log.append("moved J1 '-' mark to (116.45,107.62)")

# ---------------- C2: C5 1 nF C0G; S1: U7 TC74HC4051AF ----------------
b.FindFootprintByReference("C5").SetValue("1nF")
b.FindFootprintByReference("U7").SetValue("TC74HC4051AF")

# ---------------- S2: U9 antenna keepout (top ~5 mm of module, between pad rows) ----------------
KX0, KY0, KX1, KY1 = 156.5, 176.2, 169.5, 181.3
for x, y in ((161.50, 178.00), (156.50, 177.50), (167.00, 176.50), (168.00, 181.50), (170.00, 172.50), (157.00, 182.50)):
    kill.append(find_via(x, y, "GND"))
log.append("removed 6 GND stitching vias in/next to antenna keepout")
# SCL: was F.Cu straight up through the antenna area. New: pad9 -> via -> B.Cu up the right edge (under the pad row) -> old via
kill.append(find_track(166.00, 171.68, 166.00, 181.08, "SCL", pcbnew.F_Cu))
kill.append(find_track(166.00, 181.08, 171.20, 186.28, "SCL", pcbnew.F_Cu))
add_track([(171.20, 186.28), (169.60, 186.28)], "SCL", pcbnew.F_Cu, 0.3)
add_via(169.60, 186.28, "SCL")
add_track([(169.60, 186.28), (170.40, 185.48), (170.40, 173.30), (169.60, 172.50), (166.82, 172.50), (166.00, 171.68)], "SCL", pcbnew.B_Cu, 0.3)
kill.append(find_via(166.00, 171.68, "SCL"))  # old F/B transition via now only on B.Cu
# SDA: B.Cu diagonal crossed the keepout; go left below it first
kill.append(find_track(159.26, 181.97, 156.10, 178.81, "SDA", pcbnew.B_Cu))
t = find_track(156.10, 178.81, 148.42, 178.81, "SDA", pcbnew.B_Cu)
if near(t.GetStart(), 156.10, 178.81): t.SetStart(V(152.64, 178.81))
else: t.SetEnd(V(152.64, 178.81))
add_track([(159.26, 181.97), (155.80, 181.97), (152.64, 178.81)], "SDA", pcbnew.B_Cu, 0.3)
add_via(150.10, 177.20, "GND", 0.6, 0.3); add_via(152.90, 177.40, "GND", 0.6, 0.3)  # re-stitch B.Cu GND pocket cut off by the reroute
log.append("SCL/SDA rerouted around keepout; 2 GND stitching vias added at (150.10,177.20),(152.90,177.40)")

# ---------------- S4: OR-ing Schottky D2 (B5819W) in U9 5V feed + warning silk ----------------
ni = pcbnew.NETINFO_ITEM(b, "5V_MCU"); b.Add(ni)
d2 = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Diode_SMD.pretty", "D_SOD-123")
d2.SetReference("D2"); d2.SetValue("B5819W")
d2.SetPosition(V(150.50, 196.44)); d2.SetOrientation(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T))
b.Add(d2)
pk = pa = None
for p in d2.Pads():
    if p.GetNumber() == "1": p.SetNet(net("5V_MCU")); pk = p.GetPosition()   # cathode -> U9
    else: p.SetNet(net("5V")); pa = p.GetPosition()                          # anode <- board 5V
d2.Reference().SetPosition(V(150.50, 194.85)); d2.Reference().SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
d2.Reference().SetTextSize(pcbnew.VECTOR2I(F(0.8), F(0.8))); d2.Reference().SetTextThickness(F(0.12))
d2.Value().SetVisible(False)
for p in b.FindFootprintByReference("U9").Pads():
    if p.GetNumber() == "5V": p.SetNet(net("5V_MCU"))
t = find_track(154.80, 196.44, 133.96, 196.44, "5V", pcbnew.F_Cu)
if near(t.GetStart(), 154.80, 196.44): t.SetStart(pa)
else: t.SetEnd(pa)
add_track([(T(pk.x), T(pk.y)), (154.80, 196.44)], "5V_MCU", pcbnew.F_Cu, 1.0)
log.append(f"D2 B5819W: A({T(pa.x):.2f},{T(pa.y):.2f}) on 5V, K({T(pk.x):.2f},{T(pk.y):.2f}) on 5V_MCU -> U9.5V")
txt = pcbnew.PCB_TEXT(b); txt.SetText("UNPLUG DC BEFORE USB"); txt.SetLayer(pcbnew.F_SilkS)
txt.SetPosition(V(142.00, 190.70)); txt.SetTextSize(pcbnew.VECTOR2I(F(0.9), F(0.9))); txt.SetTextThickness(F(0.15))
b.Add(txt)

for it in kill:
    b.Remove(it)
# keepout zone added last (SWIG track iteration breaks after adding it)
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True)
z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
o = z.Outline(); o.NewOutline()
for x, y in ((KX0, KY0), (KX1, KY0), (KX1, KY1), (KX0, KY1)):
    o.Append(F(x), F(y))
z.SetZoneName("U9_ANTENNA_KEEPOUT")
b.Add(z)
# ---------------- refill + save ----------------
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(DST)
print("\n".join(log)); print("saved", DST)
import os, sys; sys.stdout.flush(); os._exit(0)

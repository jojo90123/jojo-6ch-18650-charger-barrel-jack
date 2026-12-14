#!/usr/bin/env python3
"""Build the 6-channel ESP32 18650 charger PCB (74 x 98 mm, 2-layer, KiCad Y-down)."""
import json
import os
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM, ToMM

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "ESP32_6ch_charger")
AUTO = os.path.join(ROOT, "autoroute")
os.makedirs(OUT, exist_ok=True)
os.makedirs(AUTO, exist_ok=True)

PCB = os.path.join(OUT, "ESP32_6ch_charger.kicad_pcb")
PRO = os.path.join(OUT, "ESP32_6ch_charger.kicad_pro")
UNROUTED_PCB = os.path.join(AUTO, "unrouted.kicad_pcb")
UNROUTED_DSN = os.path.join(AUTO, "unrouted.dsn")
FPLIB = "/usr/share/kicad/footprints"
CUST = os.path.join(ROOT, "Charger.pretty")

X0, Y0 = 100.0, 100.0
W, H = 74.0, 98.0

POWER_NETS = ["VIN", "5V"] + [f"BAT{i}" for i in range(1, 7)] + [f"CELL{i}" for i in range(1, 7)]

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.m_MinClearance = MM(0.2)
ds.m_TrackMinWidth = MM(0.2)
ds.m_ViasMinSize = MM(0.6)
ds.m_MinThroughDrill = MM(0.3)
ds.m_HoleClearance = MM(0.25)
ds.m_CopperEdgeClearance = MM(0.3)
ds.m_SilkToPadClearance = MM(0.15)
ds.m_SilkToHoleClearance = MM(0.15)
ds.SetCopperLayerCount(2)

ns = ds.m_NetSettings
nc = ns.GetDefaultNetclass()
nc.SetClearance(MM(0.2))
nc.SetTrackWidth(MM(0.3))
nc.SetViaDiameter(MM(0.7))
nc.SetViaDrill(MM(0.35))

pwr = pcbnew.NETCLASS("Power")
pwr.SetClearance(MM(0.22))
pwr.SetTrackWidth(MM(1.0))
pwr.SetViaDiameter(MM(0.8))
pwr.SetViaDrill(MM(0.4))
ns.SetNetclass("Power", pwr)

pwr3 = pcbnew.NETCLASS("Power3V3")
pwr3.SetClearance(MM(0.2))
pwr3.SetTrackWidth(MM(0.5))
pwr3.SetViaDiameter(MM(0.7))
pwr3.SetViaDrill(MM(0.35))
ns.SetNetclass("Power3V3", pwr3)


def P(x, y):
    return VECTOR2I(MM(X0 + x), MM(Y0 + y))


nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


for n in ["GND", "VIN", "5V", "3V3", "SDA", "SCL", "COM", "MUX_A", "MUX_B", "MUX_C", "SW1", "SW2"]:
    net(n)
for i in range(1, 7):
    for s in ("BAT", "CELL", "GATE", "BASE", "SENSE", "CE", "PROG"):
        net(f"{s}{i}")

# Assign netclasses
for pn in POWER_NETS:
    ns.SetNetclassPatternAssignment(pn, "Power")
ns.SetNetclassPatternAssignment("3V3", "Power3V3")
ns.RecomputeEffectiveNetclasses()


def fp(lib, name, ref, value, x, y, rot=0, refpos=None, refsize=0.65, libpath=None, ref_visible=True):
    path = libpath or (CUST if lib == "Charger" else os.path.join(FPLIB, lib + ".pretty"))
    f = pcbnew.FootprintLoad(path, name)
    if f is None:
        raise RuntimeError(f"cannot load {lib}:{name} from {path}")
    f.SetFPIDAsString(f"{lib}:{name}")
    f.SetReference(ref)
    f.SetValue(value)
    board.Add(f)
    f.SetPosition(P(x, y))
    f.SetOrientationDegrees(rot)
    r = f.Reference()
    r.SetTextSize(VECTOR2I(MM(refsize), MM(refsize)))
    r.SetTextThickness(MM(max(0.11, refsize * 0.16)))
    r.SetTextAngleDegrees(0)
    r.SetKeepUpright(True)
    r.SetVisible(ref_visible)
    if refpos is not None:
        r.SetPosition(P(*refpos))
    f.Value().SetVisible(False)
    return f


def setnet(f, num, name):
    found = 0
    for p in f.Pads():
        if p.GetNumber() == str(num):
            p.SetNet(net(name))
            found += 1
    if not found:
        raise KeyError(f"{f.GetReference()} has no pad {num}")


def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, thick=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(thick if thick is not None else max(0.12, size * 0.15)))
    t.SetTextAngleDegrees(rot)
    board.Add(t)
    return t


def rect_silk(x, y, w, h, layer=pcbnew.F_SilkS, lw=0.12):
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(lw))
        board.Add(s)


# ---------------- Board outline (74 x 98 mm, rounded 1.5 mm, Y=0 top) ----------------
R = 1.5


def edge_seg(a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a))
    s.SetEnd(P(*b))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.1))
    board.Add(s)


def edge_arc(cx, cy, start, mid, end):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(P(cx, cy))
    s.SetArcGeometry(P(*start), P(*mid), P(*end))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.1))
    board.Add(s)


edge_seg((R, 0), (W - R, 0))
edge_seg((W, R), (W, H - R))
edge_seg((W - R, H), (R, H))
edge_seg((0, H - R), (0, R))
edge_arc(R, R,         (0, R),     (R - 0.707 * R, R - 0.707 * R), (R, 0))
edge_arc(W - R, R,     (W - R, 0), (W - R + 0.707 * R, R - 0.707 * R), (W, R))
edge_arc(W - R, H - R, (W, H - R), (W - R + 0.707 * R, H - R + 0.707 * R), (W - R, H))
edge_arc(R, H - R,     (R, H),     (R - 0.707 * R, H - R + 0.707 * R), (0, H - R))

# ============================================================
# Placement — KiCad Y-down (y=0 TOP, y=98 BOTTOM), matching pcb_top_layout.png
# ============================================================
parts = {}

# ----- Top power input row (y = 0 .. 16.5) -----
# J1: DC-005 barrel jack, origin at front face, opening at top edge (y=0)
# Pin 1 tip/+ = VIN, pin 2 sleeve = GND, pin 3 switch left unconnected.
parts["J1"] = fp("Charger", "DC005_RA", "J1", "DC-005", 12.5, 0.0, 0,
                 refpos=(15.3, 3.3), refsize=0.8)
setnet(parts["J1"], "1", "VIN")
setnet(parts["J1"], "2", "GND")
# Pin polarity at the jack (tip = +, sleeve = -)
text("+", 10.4, 15.6, size=1.2, thick=0.2)
text("-", 18.9, 13.8, size=1.2, thick=0.2)
# Input warning + centre-positive polarity symbol (left of J1, below H1)
text("INPUT", 3.7, 8.4, size=1.0, thick=0.16)
text("5V 2A", 3.7, 10.0, size=1.0, thick=0.16)
text("ONLY", 3.7, 11.6, size=1.0, thick=0.16)
text("+", 1.5, 14.0, size=1.0, thick=0.18)
text("-", 5.9, 14.0, size=1.0, thick=0.18)


def silk_seg(a, b, lw=0.15):
    sh = pcbnew.PCB_SHAPE(board)
    sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
    sh.SetStart(P(*a)); sh.SetEnd(P(*b))
    sh.SetLayer(pcbnew.F_SilkS); sh.SetWidth(MM(lw))
    board.Add(sh)


dot = pcbnew.PCB_SHAPE(board)
dot.SetShape(pcbnew.SHAPE_T_CIRCLE)
dot.SetCenter(P(3.7, 14.0)); dot.SetEnd(P(3.95, 14.0))
dot.SetFilled(True); dot.SetLayer(pcbnew.F_SilkS); dot.SetWidth(MM(0.15))
board.Add(dot)
arc = pcbnew.PCB_SHAPE(board)
arc.SetShape(pcbnew.SHAPE_T_ARC)
arc.SetArcGeometry(P(3.7 - 0.55, 14.0 - 0.6), P(3.7 + 0.8, 14.0), P(3.7 - 0.55, 14.0 + 0.6))
arc.SetLayer(pcbnew.F_SilkS); arc.SetWidth(MM(0.15))
board.Add(arc)
silk_seg((2.1, 14.0), (3.45, 14.0))   # + lead to centre dot
silk_seg((4.5, 14.0), (5.35, 14.0))   # sleeve ring to -
text("+ CENTER", 3.7, 16.3, size=0.8, thick=0.15)

# F1: JK30-250 PTC (13.2mm disk -> r=6.8 silk; y=9.2 puts top at 2.4, bottom at 16.0)
parts["F1"] = fp("Charger", "PTC_JK30-250", "F1", "JK30-250", 26.0, 9.2, 0,
                 refpos=(26.0, 14.6), refsize=0.8)
setnet(parts["F1"], "1", "VIN")
setnet(parts["F1"], "2", "5V")

# D1: SMBJ5.0A TVS
parts["D1"] = fp("Diode_SMD", "D_SMB", "D1", "SMBJ5.0A", 37.2, 13.8, 0,
                 refpos=(37.2, 16.6), refsize=0.75, libpath=os.path.join(FPLIB, "Diode_SMD.pretty"))
setnet(parts["D1"], "1", "5V")
setnet(parts["D1"], "2", "GND")

# C1: 220uF electrolytic (+ on left toward 5V)
parts["C1"] = fp("Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "C1", "220uF",
                 35.7, 7.2, 0, refpos=(36.95, 2.8), refsize=0.75,
                 libpath=os.path.join(FPLIB, "Capacitor_THT.pretty"))
setnet(parts["C1"], "1", "5V")
setnet(parts["C1"], "2", "GND")

# C2: 100nF 0805 on 5V, below C1
parts["C2"] = fp("Capacitor_SMD", "C_0805_2012Metric", "C2", "100nF",
                 44.0, 13.6, 0, refpos=(44.0, 15.3), refsize=0.6,
                 libpath=os.path.join(FPLIB, "Capacitor_SMD.pretty"))
setnet(parts["C2"], "1", "5V")
setnet(parts["C2"], "2", "GND")

# C12, C45, C36: 10uF TH ceramics on 5V rail (top-right)
for ref, xx in (("C12", 43.6), ("C45", 49.95), ("C36", 56.3)):
    f = fp("Charger", "C_TH_Ceramic_P5.08", ref, "10uF", xx, 7.2, 90,
           refpos=(xx, 2.6), refsize=0.75)
    setnet(f, "1", "5V")
    setnet(f, "2", "GND")
    parts[ref] = f

text("6-CH 18650 CHARGER", 42.0, 93.2, size=1.1, thick=0.17)

# ----- M3 mounting holes (plated, tied to GND) -----
for href, hx, hy in (("H1", 3.8, 3.8), ("H2", 70.2, 3.8), ("H3", 3.8, 66.8), ("H4", 70.2, 68.5)):
    h = fp("MountingHole", "MountingHole_3.2mm_M3_Pad", href, "M3", hx, hy, 0,
           ref_visible=False, libpath=os.path.join(FPLIB, "MountingHole.pretty"))
    setnet(h, "1", "GND")
    parts[href] = h

# ----- Channels (CH1/4 top, CH2/5 mid, CH3/6 bot) -----
CH_TOP = 17.0
CH_H = 16.4
LX = 12.2
RX = W - 12.2 - 18.5  # 43.3
y1 = CH_TOP            # 17.0
y2 = CH_TOP + CH_H     # 33.4
y3 = CH_TOP + 2 * CH_H # 49.8


def place_channel(n, x, y, mirror):
    """x,y = top-left of the 18.5 x 16.2 channel cluster in KiCad Y-down."""
    if not mirror:
        u_xy, u_rot = (x + 3.5, y + 5.0), 0
        q_xy, q_rot = (x + 11.4, y + 3.2), 0
        qn_xy, qn_rot = (x + 11.4, y + 6.9), 0
        xs = [x + 1.8, x + 5.3, x + 8.8]
        y_top, y_bot = y + 11.5, y + 14.1
        rp, rgs, rb = (xs[0], y_top), (xs[1], y_top), (xs[2], y_top)
        rh, rl, rce = (xs[0], y_bot), (xs[1], y_bot), (xs[2], y_bot)
        ch_lab = (x + 16.2, y + 1.4)
    else:
        u_xy, u_rot = (x + 18.5 - 3.5, y + 5.0), 180
        q_xy, q_rot = (x + 18.5 - 11.4, y + 3.2), 180
        qn_xy, qn_rot = (x + 18.5 - 11.4, y + 6.9), 180
        xs = [x + 18.5 - 1.8, x + 18.5 - 5.3, x + 18.5 - 8.8]
        y_top, y_bot = y + 11.5, y + 14.1
        rp, rgs, rb = (xs[0], y_top), (xs[1], y_top), (xs[2], y_top)
        rh, rl, rce = (xs[0], y_bot), (xs[1], y_bot), (xs[2], y_bot)
        ch_lab = (x + 2.3, y + 1.4)

    u_ref = (x + 5.0, y + 9.05) if not mirror else (u_xy[0], y + 9.25)
    U = fp("Charger", "TP4056_ESOP8_EP_ThermalVias", f"U{n}", "TP4056",
           u_xy[0], u_xy[1], u_rot, refpos=u_ref, refsize=0.65)
    setnet(U, "1", "GND")
    setnet(U, "2", f"PROG{n}")
    setnet(U, "3", "GND")
    setnet(U, "4", "5V")
    setnet(U, "5", f"BAT{n}")
    setnet(U, "8", f"CE{n}")
    setnet(U, "9", "GND")
    parts[f"U{n}"] = U

    Q = fp("Package_TO_SOT_SMD", "SOT-23", f"Q{n}", "AO3401A",
           q_xy[0], q_xy[1], q_rot, refpos=(q_xy[0], q_xy[1] - 2.1), refsize=0.6,
           libpath=os.path.join(FPLIB, "Package_TO_SOT_SMD.pretty"))
    setnet(Q, "1", f"GATE{n}")
    setnet(Q, "2", f"BAT{n}")
    setnet(Q, "3", f"CELL{n}")
    parts[f"Q{n}"] = Q

    QN = fp("Package_TO_SOT_SMD", "SOT-23", f"QN{n}", "MMBT3904",
            qn_xy[0], qn_xy[1], qn_rot, refpos=(qn_xy[0], qn_xy[1] + 2.2), refsize=0.55,
            libpath=os.path.join(FPLIB, "Package_TO_SOT_SMD.pretty"))
    setnet(QN, "1", f"BASE{n}")
    setnet(QN, "2", "GND")
    setnet(QN, "3", f"GATE{n}")
    parts[f"QN{n}"] = QN

    def r0805_lr(ref, val, xy, left_net, right_net, ref_dy):
        f = fp("Resistor_SMD", "R_0805_2012Metric", ref, val, xy[0], xy[1], 0,
               refpos=(xy[0], xy[1] + ref_dy), refsize=0.5,
               libpath=os.path.join(FPLIB, "Resistor_SMD.pretty"))
        setnet(f, "1", left_net)
        setnet(f, "2", right_net)
        parts[ref] = f
        return f

    if not mirror:
        r0805_lr(f"RP{n}",  "3.9k", rp,  "GND",         f"PROG{n}",  -1.25)
        r0805_lr(f"RGS{n}", "100k", rgs, f"GATE{n}",    f"BAT{n}",   -1.25)
        r0805_lr(f"RB{n}",  "100k", rb,  f"CELL{n}",    f"BASE{n}",  -1.25)
        r0805_lr(f"RH{n}",  "100k", rh,  f"CELL{n}",    f"SENSE{n}", +1.35)
        r0805_lr(f"RL{n}",  "100k", rl,  f"SENSE{n}",   "GND",       +1.35)
        r0805_lr(f"RCE{n}", "10k",  rce, f"CE{n}",      "3V3",       +1.35)
    else:
        r0805_lr(f"RP{n}",  "3.9k", rp,  f"PROG{n}",    "GND",       -1.25)
        r0805_lr(f"RGS{n}", "100k", rgs, f"BAT{n}",     f"GATE{n}",  -1.25)
        r0805_lr(f"RB{n}",  "100k", rb,  f"BASE{n}",    f"CELL{n}",  -1.25)
        r0805_lr(f"RH{n}",  "100k", rh,  f"SENSE{n}",   f"CELL{n}",  +1.35)
        r0805_lr(f"RL{n}",  "100k", rl,  "GND",         f"SENSE{n}", +1.35)
        r0805_lr(f"RCE{n}", "10k",  rce, "3V3",         f"CE{n}",    +1.35)

    text(f"CH{n}", ch_lab[0], ch_lab[1], size=1.15)

    # Local 10uF decoupling (VCC) and BAT caps, C15850; BAT54S clamp on SENSEn, C47546
    def cap(ref, xy, n1, n2, ref_xy):
        f = fp("Capacitor_SMD", "C_0805_2012Metric", ref, "10uF", xy[0], xy[1], 0,
               refpos=ref_xy, refsize=0.5, libpath=os.path.join(FPLIB, "Capacitor_SMD.pretty"))
        setnet(f, "1", n1)
        setnet(f, "2", n2)
        parts[ref] = f

    if os.environ.get("SKIP_CAPS"):
        pass
    elif not mirror:
        cv, cb = (x + 0.7, y + 9.05), (x + 6.2, y + 9.05)
        cb_ref = (cb[0] - 2.75, cb[1])
        if os.environ.get("CB_LEFT", "above") == "above":
            cb = (x + 3.5, y + 0.75)
            cb_ref = (cb[0] - 2.75, cb[1])
        cap(f"CV{n}", cv, "GND", "5V", (cv[0] - 2.75, cv[1]))
        if not os.environ.get("SKIP_CB") and os.environ.get("CB_LEFT") != "none":
            cap(f"CB{n}", cb, "GND", f"BAT{n}", cb_ref)
        ds_xy, ds_rot = (x + 15.8, y + 12.0), 0
    else:
        cv, cb = (x + 17.2, y + 0.97), (x + 12.3, y + 0.97)
        cap(f"CV{n}", cv, "5V", "GND", (cv[0] + 2.4, cv[1] - 1.1))
        if not os.environ.get("SKIP_CB"):
            cap(f"CB{n}", cb, f"BAT{n}", "GND", (cb[0] - 2.75, cb[1]))
        ds_xy, ds_rot = (x + 2.7, y + 12.0), 180
    if os.environ.get("SKIP_DS"):
        return
    DS = fp("Package_TO_SOT_SMD", "SOT-23", f"DS{n}", "BAT54S",
            ds_xy[0], ds_xy[1], ds_rot, refpos=(ds_xy[0], ds_xy[1] + 2.35), refsize=0.55,
            libpath=os.path.join(FPLIB, "Package_TO_SOT_SMD.pretty"))
    setnet(DS, "1", "GND")          # A1  -> clamps SENSE >= -Vf
    setnet(DS, "2", "3V3")          # K2  -> clamps SENSE <= 3V3 + Vf
    setnet(DS, "3", f"SENSE{n}")    # K1/A2
    parts[f"DS{n}"] = DS


for n, slot in ((1, y1), (2, y2), (3, y3)):
    place_channel(n, LX, slot, False)
for n, slot in ((4, y1), (5, y2), (6, y3)):
    place_channel(n, RX, slot, True)

# ----- Terminals (KF301-2P): + at TOP (cy - 2.5), - at BOTTOM (cy + 2.5) -----
for n, slot in ((1, y1), (2, y2), (3, y3)):
    cy = slot + 8.0
    f = fp("Charger", "KF301-2P", f"J_CH{n}", "KF301-2P", 3.75, cy, 0,
           refpos=(3.75, cy + 6.4 if n != 3 else cy - 6.5), refsize=0.65)
    setnet(f, "1", f"CELL{n}")  # top pin = +
    setnet(f, "2", "GND")       # bottom pin = -
    parts[f"J_CH{n}"] = f
    text(f"CH{n}", 9.5, cy - 6.3, size=1.35)
    text("+", 9.3, cy - 2.5, size=1.5)
    text("-", 9.3, cy + 2.5, size=1.5)

for n, slot in ((4, y1), (5, y2), (6, y3)):
    cy = slot + 8.0
    f = fp("Charger", "KF301-2P", f"J_CH{n}", "KF301-2P", W - 3.75, cy, 0,
           refpos=(W - 3.75, cy + 6.4 if n != 6 else cy - 6.5), refsize=0.65)
    setnet(f, "1", f"CELL{n}")  # top pin = +
    setnet(f, "2", "GND")       # bottom pin = -
    parts[f"J_CH{n}"] = f
    text(f"CH{n}", W - 9.5, cy - 6.3, size=1.35)
    text("+", W - 9.3, cy - 2.5, size=1.5)
    text("-", W - 9.3, cy + 2.5, size=1.5)

# ----- Middle ICs (centered in the 12.3 mm gap at x=37.0) -----
mid_cx = (LX + 18.5 + RX) / 2  # 37.0
parts["U7"] = fp("Package_SO", "SO-16_5.3x10.2mm_P1.27mm", "U7", "CD4051BNSR",
                 mid_cx, y1 + 8.0, 0, refpos=(mid_cx, y1 + 1.5), refsize=0.75,
                 libpath=os.path.join(FPLIB, "Package_SO.pretty"))
U7 = parts["U7"]
# KiCad has no SO-16_5.3x10.2mm .step; use the identical-body SOIC-16W_5.3 model (same as the pre-review board)
for _m in U7.Models():
    _m.m_Filename = "${KICAD9_3DMODEL_DIR}/Package_SO.3dshapes/SOIC-16W_5.3x10.2mm_P1.27mm.step"
setnet(U7, "1", "SENSE5"); setnet(U7, "2", "GND"); setnet(U7, "3", "COM")
setnet(U7, "4", "GND");    setnet(U7, "5", "SENSE6"); setnet(U7, "6", "GND")
setnet(U7, "7", "GND");    setnet(U7, "8", "GND"); setnet(U7, "9", "MUX_C")
setnet(U7, "10", "MUX_B"); setnet(U7, "11", "MUX_A"); setnet(U7, "12", "SENSE4")
setnet(U7, "13", "SENSE1"); setnet(U7, "14", "SENSE2"); setnet(U7, "15", "SENSE3")
setnet(U7, "16", "3V3")

parts["U8"] = fp("Package_SO", "SOIC-16W_7.5x10.3mm_P1.27mm", "U8", "PCF8574T",
                 mid_cx, y2 + 9.0, 0, refpos=(mid_cx, y2 + 2.0), refsize=0.75,
                 libpath=os.path.join(FPLIB, "Package_SO.pretty"))
U8 = parts["U8"]
setnet(U8, "1", "GND"); setnet(U8, "2", "GND"); setnet(U8, "3", "GND")
setnet(U8, "4", "CE1"); setnet(U8, "5", "CE2"); setnet(U8, "6", "CE3"); setnet(U8, "7", "CE4")
setnet(U8, "8", "GND")
setnet(U8, "9", "CE5"); setnet(U8, "10", "CE6"); setnet(U8, "11", "SW1"); setnet(U8, "12", "SW2")
setnet(U8, "14", "SCL"); setnet(U8, "15", "SDA"); setnet(U8, "16", "3V3")

# ----- I2C pull-ups & 100nF decoupling (strip at y=71.0, between OLED and ESP32) -----
def r0805_abs(ref, val, xy, net1, net2):
    f = fp("Resistor_SMD", "R_0805_2012Metric", ref, val, xy[0], xy[1], 0,
           refpos=(xy[0], xy[1] - 1.3), refsize=0.55,
           libpath=os.path.join(FPLIB, "Resistor_SMD.pretty"))
    setnet(f, "1", net1)
    setnet(f, "2", net2)
    parts[ref] = f
    return f


def c0805_abs(ref, val, xy, net1, net2):
    f = fp("Capacitor_SMD", "C_0805_2012Metric", ref, val, xy[0], xy[1], 0,
           refpos=(xy[0], xy[1] - 1.3), refsize=0.55,
           libpath=os.path.join(FPLIB, "Capacitor_SMD.pretty"))
    setnet(f, "1", net1)
    setnet(f, "2", net2)
    parts[ref] = f
    return f


r0805_abs("RPU1", "4.7k",  (33.3, 72.5), "3V3", "SDA")
r0805_abs("RPU2", "4.7k",  (37.8, 72.5), "3V3", "SCL")
c0805_abs("C3",   "100nF", (42.3, 72.5), "3V3", "GND")
c0805_abs("C4",   "100nF", (46.8, 72.5), "3V3", "GND")
c0805_abs("C5",   "100nF", (51.3, 72.5), "COM", "GND")

# ----- Bottom Row: OLED (bottom-left), Buttons (bottom-mid), ESP32 (bottom-right) -----
# OLED box: 27x27 mm at x=2.2..29.2, y=69.4..96.4; header at TOP edge of module (y=70.65)
parts["J_OLED"] = fp("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
                     "J_OLED", "OLED_1x4", 11.89, 71.65, 90,
                     refpos=(24.0, 71.65), refsize=0.8,
                     libpath=os.path.join(FPLIB, "Connector_PinHeader_2.54mm.pretty"))
setnet(parts["J_OLED"], "1", "GND")
setnet(parts["J_OLED"], "2", "3V3")
setnet(parts["J_OLED"], "3", "SCL")
setnet(parts["J_OLED"], "4", "SDA")
_oy = 70.4
for a, b in (((2.2, _oy), (9.6, _oy)), ((22.0, _oy), (29.2, _oy)), ((29.2, _oy), (29.2, _oy + 27.0)),
             ((29.2, _oy + 27.0), (2.2, _oy + 27.0)), ((2.2, _oy + 27.0), (2.2, _oy))):
    _s = pcbnew.PCB_SHAPE(board)
    _s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    _s.SetStart(P(*a)); _s.SetEnd(P(*b))
    _s.SetLayer(pcbnew.F_SilkS); _s.SetWidth(MM(0.12))
    board.Add(_s)
text("GND", 11.89, 73.75, size=0.8, thick=0.15)
text("VDD", 14.43, 73.75, size=0.8, thick=0.15)
text("SCK", 16.97, 73.75, size=0.8, thick=0.15)
text("SDA", 19.51, 73.75, size=0.8, thick=0.15)
text("OLED 0.96\"", 15.7, 95.8, size=1.0, thick=0.15)

# Buttons: body centers at (35.0, 82.5) and (45.5, 82.5)
parts["SW1"] = fp("Button_Switch_THT", "SW_PUSH_6mm", "SW1", "SELECT",
                  34.25, 80.25, 0, refpos=(37.5, 88.8), refsize=0.8,
                  libpath=os.path.join(FPLIB, "Button_Switch_THT.pretty"))
setnet(parts["SW1"], "1", "SW1")
setnet(parts["SW1"], "2", "GND")
text("SELECT", 37.5, 77.6, size=0.85)

parts["SW2"] = fp("Button_Switch_THT", "SW_PUSH_6mm", "SW2", "SET",
                  44.75, 80.25, 0, refpos=(48.0, 88.8), refsize=0.8,
                  libpath=os.path.join(FPLIB, "Button_Switch_THT.pretty"))
setnet(parts["SW2"], "1", "SW2")
setnet(parts["SW2"], "2", "GND")
text("SET", 48.0, 77.6, size=0.85)

# ESP32-C3 Super Mini: USB pointing DOWN at bottom edge (y=98)
parts["U9"] = fp("Charger", "ESP32-C3-SuperMini", "U9", "ESP32-C3 Super Mini",
                 63.0, 87.55, 0, refpos=(63.0, 74.5), refsize=0.8)
setnet(parts["U9"], "5V", "5V")
setnet(parts["U9"], "GND", "GND")
setnet(parts["U9"], "3V3", "3V3")
setnet(parts["U9"], "0", "COM")
setnet(parts["U9"], "1", "MUX_A")
setnet(parts["U9"], "3", "MUX_B")
setnet(parts["U9"], "4", "MUX_C")
setnet(parts["U9"], "8", "SDA")
setnet(parts["U9"], "9", "SCL")

print("placed", len(parts), "footprints")


# ---------------- GND zones (F.Cu and B.Cu) ----------------
def zone(name, layer, clearance=0.25):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net(name))
    ol = z.Outline()
    ol.NewOutline()
    inset = 0.5
    for x, y in ((inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset)):
        ol.Append(MM(X0 + x), MM(Y0 + y))
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.2))
    z.SetThermalReliefSpokeWidth(MM(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


zone("GND", pcbnew.F_Cu)
zone("GND", pcbnew.B_Cu)

# Set aux/grid origin at bottom-left of board (X0, Y0 + H) or top-left?
# JLC CPL uses board bottom-left origin or top-left? We'll compute exact board-relative coords cleanly in CPL script.
board.GetDesignSettings().SetAuxOrigin(P(0, H))
board.GetDesignSettings().SetGridOrigin(P(0, 0))

board.SetFileName(PCB)
pcbnew.SaveBoard(PCB, board)
pcbnew.SaveBoard(UNROUTED_PCB, board)
pcbnew.ExportSpecctraDSN(board, UNROUTED_DSN)

# Update .kicad_pro with Power and Power3V3 netclasses + assignments
if os.path.exists(PRO):
    with open(PRO) as f:
        pro = json.load(f)
    pro["net_settings"]["classes"] = [
        {
            "bus_width": 12,
            "clearance": 0.2,
            "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.2,
            "line_style": 0,
            "microvia_diameter": 0.3,
            "microvia_drill": 0.1,
            "name": "Default",
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 2147483647,
            "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 0.3,
            "via_diameter": 0.7,
            "via_drill": 0.35,
            "wire_width": 6,
        },
        {
            "bus_width": 12,
            "clearance": 0.22,
            "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.2,
            "line_style": 0,
            "microvia_diameter": 0.3,
            "microvia_drill": 0.1,
            "name": "Power",
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 1,
            "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 1.0,
            "via_diameter": 0.8,
            "via_drill": 0.4,
            "wire_width": 6,
        },
        {
            "bus_width": 12,
            "clearance": 0.2,
            "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.2,
            "line_style": 0,
            "microvia_diameter": 0.3,
            "microvia_drill": 0.1,
            "name": "Power3V3",
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 2,
            "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 0.5,
            "via_diameter": 0.7,
            "via_drill": 0.35,
            "wire_width": 6,
        },
    ]
    pro["net_settings"]["netclass_patterns"] = [
        {"netclass": "Power", "pattern": pn} for pn in POWER_NETS
    ] + [{"netclass": "Power3V3", "pattern": "3V3"}]
    with open(PRO, "w") as f:
        json.dump(pro, f, indent=2)
    with open(os.path.join(AUTO, "unrouted.kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)

print("saved", PCB, "and exported", UNROUTED_DSN)

#!/usr/bin/env python3
"""Fix DRC errors, widen power traces >=1.0mm, and stitch F.Cu GND islands."""
import math
import json
import subprocess
import pcbnew
from pcbnew import FromMM as MM, ToMM as TM, VECTOR2I, F_Cu, B_Cu, PCB_TRACK, PCB_VIA, ZONE_FILLER

PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
PWR_NETS = set(["VIN", "5V"] + [f"BAT{i}" for i in range(1, 7)] + [f"CELL{i}" for i in range(1, 7)])


def add_track(board, x1, y1, x2, y2, netname, layer, width_mm):
    t = PCB_TRACK(board)
    t.SetStart(VECTOR2I(MM(x1), MM(y1)))
    t.SetEnd(VECTOR2I(MM(x2), MM(y2)))
    t.SetWidth(MM(width_mm))
    t.SetLayer(layer)
    t.SetNet(board.FindNet(netname))
    board.Add(t)
    return t


def add_via(board, x, y, netname, d=0.70, drill=0.35):
    v = PCB_VIA(board)
    v.SetPosition(VECTOR2I(MM(x), MM(y)))
    v.SetFrontWidth(MM(d))
    try:
        v.SetWidth(B_Cu, MM(d))
    except Exception:
        pass
    v.SetDrill(MM(drill))
    v.SetNet(board.FindNet(netname))
    board.Add(v)
    return v


def pt_seg(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    l2 = vx * vx + vy * vy
    if l2 < 1e-18:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / l2))
    return math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))


def pt_rect(px, py, cx, cy, sx, sy, deg):
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = px - cx, py - cy
    lx = dx * c + dy * s
    ly = -dx * s + dy * c
    ax = max(abs(lx) - sx / 2, 0.0)
    ay = max(abs(ly) - sy / 2, 0.0)
    return math.hypot(ax, ay)


class CopperChecker:
    def __init__(self, board):
        self.segs = []
        self.vias = []
        self.pads = []
        for t in board.GetTracks():
            nn = t.GetNetname()
            if t.Type() == pcbnew.PCB_VIA_T:
                c = t.GetPosition()
                self.vias.append((nn, TM(c.x), TM(c.y), 0.70))
            else:
                a, e = t.GetStart(), t.GetEnd()
                self.segs.append((nn, t.GetLayer(), TM(a.x), TM(a.y), TM(e.x), TM(e.y), TM(t.GetWidth())))
        for fp in board.GetFootprints():
            for p in fp.Pads():
                nn = p.GetNetname() or ""
                c = p.GetPosition()
                sz = p.GetSize()
                deg = p.GetOrientationDegrees()
                layers = []
                if p.IsOnLayer(F_Cu): layers.append(F_Cu)
                if p.IsOnLayer(B_Cu): layers.append(B_Cu)
                if not layers:
                    layers = [F_Cu, B_Cu] if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else [F_Cu]
                self.pads.append((nn, tuple(layers), TM(c.x), TM(c.y), TM(sz.x), TM(sz.y), deg))

    def via_ok(self, x, y, netname, d=0.70, clr=0.25):
        if not (101.0 <= x <= 173.0 and 101.0 <= y <= 197.0):
            return False
        r = d / 2.0
        for nn, vx, vy, vd in self.vias:
            req = r + vd / 2.0 + (0.15 if nn == netname else clr)
            if math.hypot(x - vx, y - vy) < req:
                return False
        for nn, layer, x1, y1, x2, y2, w in self.segs:
            if nn == netname:
                continue
            if pt_seg(x, y, x1, y1, x2, y2) < r + w / 2.0 + clr:
                return False
        for nn, layers, cx, cy, sx, sy, deg in self.pads:
            req = r + (0.15 if nn == netname else clr)
            if pt_rect(x, y, cx, cy, sx, sy, deg) < req:
                return False
        return True

    def seg_ok(self, x1, y1, x2, y2, layer, width, netname, clr=0.22):
        # sample along segment
        L = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(math.ceil(L / 0.25)) + 1)
        r = width / 2.0
        for k in range(steps):
            t = k / (steps - 1)
            px = x1 + t * (x2 - x1)
            py = y1 + t * (y2 - y1)
            for nn, vx, vy, vd in self.vias:
                if nn == netname:
                    continue
                if math.hypot(px - vx, py - vy) < r + vd / 2.0 + clr:
                    return False
            for nn, lyr, ax, ay, bx, by, w in self.segs:
                if nn == netname or lyr != layer:
                    continue
                if pt_seg(px, py, ax, ay, bx, by) < r + w / 2.0 + clr:
                    return False
            for nn, layers, cx, cy, sx, sy, deg in self.pads:
                if nn == netname or layer not in layers:
                    continue
                if pt_rect(px, py, cx, cy, sx, sy, deg) < r + clr:
                    return False
        return True


def point_in_poly(x, y, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def main():
    b = pcbnew.LoadBoard(PCB)

    # 1. Fix track_width < 0.20mm -> 0.25mm
    fixed_thin = 0
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T:
            w = TM(t.GetWidth())
            if w < 0.20:
                t.SetWidth(MM(0.25))
                fixed_thin += 1
    print("Fixed <0.20mm tracks:", fixed_thin)

    # 2. Try widening all <1.0mm power tracks to 1.0mm where clearance-safe
    cc = CopperChecker(b)
    widened = 0
    kept_narrow = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() in PWR_NETS:
            w = TM(t.GetWidth())
            if w < 0.99:
                a, e = t.GetStart(), t.GetEnd()
                x1, y1, x2, y2 = TM(a.x), TM(a.y), TM(e.x), TM(e.y)
                if cc.seg_ok(x1, y1, x2, y2, t.GetLayer(), 1.0, t.GetNetname(), clr=0.20):
                    t.SetWidth(MM(1.0))
                    widened += 1
                else:
                    kept_narrow.append((t.GetNetname(), round(w, 3), round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2), t.GetLayerName()))
    print("Widened power tracks to 1.0mm:", widened)
    print("Could not auto-widen (clearance):", len(kept_narrow))
    for item in kept_narrow:
        print(" ", item)

    # 3. Connect U1..U6 GND pins (1 and 3) to EP (9) if safe, and add GND via near RL5.1
    cc = CopperChecker(b)
    for n in range(1, 7):
        fp = b.FindFootprintByReference(f"U{n}")
        pads = {p.GetNumber(): p for p in fp.Pads()}
        p9 = pads["9"].GetPosition()
        x9, y9 = TM(p9.x), TM(p9.y)
        for pn in ("1", "3"):
            p = pads[pn].GetPosition()
            px, py = TM(p.x), TM(p.y)
            # elbow toward pin 9 avoiding pin 2
            mx = (px + x9) / 2.0
            if cc.seg_ok(px, py, mx, py, F_Cu, 0.30, "GND", clr=0.20) and cc.seg_ok(mx, py, x9, y9, F_Cu, 0.30, "GND", clr=0.20):
                add_track(b, px, py, mx, py, "GND", F_Cu, 0.30)
                add_track(b, mx, py, x9, y9, "GND", F_Cu, 0.30)
                print(f"Connected U{n}.{pn} -> U{n}.9")

    # RL5.1 starved thermal: find a safe GND via near RL5.1 (155.588, 147.0)
    rl5 = b.FindFootprintByReference("RL5")
    for p in rl5.Pads():
        if p.GetNetname() == "GND":
            pos = p.GetPosition()
            rx, ry = TM(pos.x), TM(pos.y)
            placed = False
            for dx, dy in [(0, -1.5), (0, 1.5), (-1.5, 0), (-1.8, -1.0), (-1.8, 1.0), (0, -2.0), (0, 2.0)]:
                vx, vy = rx + dx, ry + dy
                if cc.via_ok(vx, vy, "GND") and cc.seg_ok(rx, ry, vx, vy, F_Cu, 0.30, "GND", clr=0.20):
                    add_via(b, vx, vy, "GND")
                    add_track(b, rx, ry, vx, vy, "GND", F_Cu, 0.30)
                    print(f"Added RL5 GND via at ({vx:.2f},{vy:.2f})")
                    placed = True
                    break

    # Refill zones once
    b.BuildConnectivity()
    ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)

    # 4. Stitch every disconnected F.Cu GND island by checking polygons
    b = pcbnew.LoadBoard(PCB)
    cc = CopperChecker(b)
    conn = b.GetConnectivity()
    # Collect all GND vias and pads to see which islands lack a via
    gnd_vias = [(TM(t.GetPosition().x), TM(t.GetPosition().y)) for t in b.GetTracks()
                if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    gnd_th_pads = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                c = p.GetPosition()
                gnd_th_pads.append((TM(c.x), TM(c.y)))
    bcu_anchors = gnd_vias + gnd_th_pads

    added_vias = 0
    for z in b.Zones():
        if z.GetNetname() == "GND" and z.GetLayer() == F_Cu:
            pset = z.GetFilledPolysList(F_Cu)
            for idx in range(pset.OutlineCount()):
                ol = pset.Outline(idx)
                pts = [(TM(ol.CPoint(i).x), TM(ol.CPoint(i).y)) for i in range(ol.PointCount())]
                if len(pts) < 3:
                    continue
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                # Skip the giant main board pour
                if max(xs) - min(xs) > 60 and max(ys) - min(ys) > 80:
                    continue
                # Does this island already contain a GND via or TH pad?
                has_anchor = any(point_in_poly(ax, ay, pts) for ax, ay in bcu_anchors)
                if has_anchor:
                    continue
                # Find a safe point inside this polygon for a GND via
                best = None
                x0, x1 = min(xs), max(xs)
                y0, y1 = min(ys), max(ys)
                step = 0.35
                y = y0 + 0.35
                while y <= y1 - 0.35 and not best:
                    x = x0 + 0.35
                    while x <= x1 - 0.35:
                        if point_in_poly(x, y, pts) and cc.via_ok(x, y, "GND", d=0.70, clr=0.22):
                            best = (x, y)
                            break
                        x += step
                    y += step
                if best:
                    add_via(b, best[0], best[1], "GND", d=0.70, drill=0.35)
                    bcu_anchors.append(best)
                    cc = CopperChecker(b)
                    added_vias += 1
                    print(f"Stitched F.Cu GND island {idx} at ({best[0]:.2f}, {best[1]:.2f})")
                else:
                    print(f"Could not place via inside F.Cu GND island {idx} x=[{x0:.2f},{x1:.2f}] y=[{y0:.2f},{y1:.2f}]")

    print("Added F.Cu GND island vias:", added_vias)
    b.BuildConnectivity()
    ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)
    print("Saved", PCB)


if __name__ == "__main__":
    main()

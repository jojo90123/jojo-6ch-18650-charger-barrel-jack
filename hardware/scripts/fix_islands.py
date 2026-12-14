#!/usr/bin/env python3
"""Connect GND pads stuck in isolated F.Cu pour islands: BFS a 0.25 mm F.Cu track to a spot where a
0.6/0.3 via lands inside the B.Cu GND pour."""
import math, sys, collections
import pcbnew
from pcbnew import FromMM as MM, ToMM as TM, F_Cu, B_Cu, ZONE_FILLER, VECTOR2I
sys.path.insert(0, "/workspace/charger6/pcb")
from finish_board import CopperChecker, add_via, add_track, point_in_poly, pt_seg, pt_rect

PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
W, CLR, STEP = 0.25, 0.21, 0.1


def free_f(cc, x, y):
    r = W / 2
    for nn, vx, vy, vd in cc.vias:
        if nn != "GND" and math.hypot(x - vx, y - vy) < r + vd / 2 + CLR:
            return False
    for nn, lyr, ax, ay, bx, by, w in cc.segs:
        if nn != "GND" and lyr == F_Cu and pt_seg(x, y, ax, ay, bx, by) < r + w / 2 + CLR:
            return False
    for nn, layers, cx, cy, sx, sy, deg in cc.pads:
        if nn != "GND" and F_Cu in layers and pt_rect(x, y, cx, cy, sx, sy, deg) < r + CLR:
            return False
    return 101 < x < 173 and 101 < y < 197


def main():
    b = pcbnew.LoadBoard(PCB)
    b.BuildConnectivity(); ZONE_FILLER(b).Fill(b.Zones())
    bpoly = [z for z in b.Zones() if z.GetNetname() == "GND" and z.GetLayer() == B_Cu][0].GetFilledPolysList(B_Cu)
    fz = [z for z in b.Zones() if z.GetNetname() == "GND" and z.GetLayer() == F_Cu][0]
    fpoly = fz.GetFilledPolysList(F_Cu)
    anchors = [(TM(t.GetPosition().x), TM(t.GetPosition().y)) for t in b.GetTracks()
               if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    gpads = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == "GND":
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    anchors.append((TM(p.GetPosition().x), TM(p.GetPosition().y)))
                else:
                    gpads.append((fp.GetReference(), p.GetNumber(), TM(p.GetPosition().x), TM(p.GetPosition().y)))
    stuck = []
    for idx in range(fpoly.OutlineCount()):
        ol = fpoly.Outline(idx)
        pts = [(TM(ol.CPoint(i).x), TM(ol.CPoint(i).y)) for i in range(ol.PointCount())]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) - min(xs) > 60 and max(ys) - min(ys) > 80:
            continue
        if any(point_in_poly(ax, ay, pts) for ax, ay in anchors):
            continue
        for g in gpads:
            if point_in_poly(g[2], g[3], pts):
                stuck.append(g)
    print("stuck pads:", stuck)
    import heapq
    mainF = None
    for idx in range(fpoly.OutlineCount()):
        ol = fpoly.Outline(idx)
        xs = [TM(ol.CPoint(i).x) for i in range(ol.PointCount())]
        ys = [TM(ol.CPoint(i).y) for i in range(ol.PointCount())]
        if max(xs) - min(xs) > 60 and max(ys) - min(ys) > 80:
            mainF = idx
    def in_main(layer, x, y, m=0.35):
        for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)):
            v = VECTOR2I(MM(x + dx), MM(y + dy))
            if layer == F_Cu:
                if not fpoly.Contains(v) or not fpoly.Outline(mainF).PointInside(v):
                    return False
            else:
                if not bpoly.Contains(v):
                    return False
        return True
    for ref, num, px, py in stuck:
        cc = CopperChecker(b)
        def free(layer, x, y):
            r = W / 2
            if not (101 < x < 173 and 101 < y < 197):
                return False
            for nn, vx, vy, vd in cc.vias:
                if nn != "GND" and math.hypot(x - vx, y - vy) < r + vd / 2 + CLR:
                    return False
            for nn, lyr, ax, ay, bx, by, w in cc.segs:
                if nn != "GND" and lyr == layer and pt_seg(x, y, ax, ay, bx, by) < r + w / 2 + CLR:
                    return False
            for nn, layers, cx, cy, sx, sy, deg in cc.pads:
                if nn != "GND" and layer in layers and pt_rect(x, y, cx, cy, sx, sy, deg) < r + CLR:
                    return False
            return True
        start = (0, 0, 0)
        dist = {start: 0}; prev = {start: None}
        pq = [(0, start)]
        goal = None
        while pq:
            d, c = heapq.heappop(pq)
            if d != dist[c]:
                continue
            L = F_Cu if c[0] == 0 else B_Cu
            x, y = px + c[1] * STEP, py + c[2] * STEP
            if math.hypot(x - px, y - py) > 0.5 and in_main(L, x, y):
                goal = c; break
            if abs(c[1]) > 70 or abs(c[2]) > 70:
                continue
            nbrs = []
            for dd in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                nbrs.append(((c[0], c[1] + dd[0], c[2] + dd[1]), math.hypot(*dd)))
            nbrs.append(((1 - c[0], c[1], c[2]), 12.0))
            for n, cost in nbrs:
                nd = d + cost
                if nd >= dist.get(n, 1e18):
                    continue
                nx, ny = px + n[1] * STEP, py + n[2] * STEP
                if n[0] != c[0]:
                    if not cc.via_ok(nx, ny, "GND", d=0.6, clr=0.21):
                        continue
                elif not free(F_Cu if n[0] == 0 else B_Cu, nx, ny):
                    continue
                dist[n] = nd; prev[n] = c
                heapq.heappush(pq, (nd, n))
        if not goal:
            print("  no route for", ref, num, "explored", len(dist), "F-free", free(F_Cu, px, py), "B-free", free(B_Cu, px, py))
            continue
        path = []
        c = goal
        while c is not None:
            path.append(c); c = prev[c]
        path.reverse()
        # split into runs per layer, simplify, emit
        def emit(run, layer):
            if len(run) < 2:
                return
            pts = [run[0]]
            for i in range(1, len(run) - 1):
                d1 = (run[i][1] - pts[-1][1], run[i][2] - pts[-1][2])
                d2 = (run[i + 1][1] - run[i][1], run[i + 1][2] - run[i][2])
                if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                    pts.append(run[i])
            pts.append(run[-1])
            for a, e in zip(pts, pts[1:]):
                add_track(b, px + a[1] * STEP, py + a[2] * STEP, px + e[1] * STEP, py + e[2] * STEP, "GND", layer, W)
        run = [path[0]]
        for c in path[1:]:
            if c[0] != run[-1][0]:
                emit(run, F_Cu if run[-1][0] == 0 else B_Cu)
                add_via(b, px + c[1] * STEP, py + c[2] * STEP, "GND", d=0.6, drill=0.3)
                cc.vias.append(("GND", px + c[1] * STEP, py + c[2] * STEP, 0.6))
                run = [c]
            else:
                run.append(c)
        emit(run, F_Cu if run[-1][0] == 0 else B_Cu)
        print(f"  {ref}.{num}: path {len(path)} cells, end layer {goal[0]} at ({px+goal[1]*STEP:.2f},{py+goal[2]*STEP:.2f}), cost {dist[goal]:.1f}")
    b.BuildConnectivity(); ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)


if __name__ == "__main__":
    main()

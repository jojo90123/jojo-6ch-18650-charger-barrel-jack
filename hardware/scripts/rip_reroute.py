#!/usr/bin/env python3
"""Local rip-up and reroute to free space for GND vias on pads stranded in pour islands."""
import math, sys, heapq
import pcbnew
from pcbnew import FromMM as MM, ToMM as TM, F_Cu, B_Cu, ZONE_FILLER, VECTOR2I
sys.path.insert(0, "/workspace/charger6/pcb")
from finish_board import CopperChecker, add_via, add_track, pt_seg, pt_rect

PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
STEP, CLR = 0.1, 0.21
PWR = set(["VIN", "5V"] + [f"BAT{i}" for i in range(1, 7)] + [f"CELL{i}" for i in range(1, 7)])


def ck(nn):
    return 0.27 if nn in PWR else CLR


def items_of_net(b, net):
    return [t for t in b.GetTracks() if t.GetNetname() == net]


def rip_near(b, net, px, py, R):
    n = 0
    for t in items_of_net(b, net):
        if t.Type() == pcbnew.PCB_VIA_T:
            c = t.GetPosition()
            d = math.hypot(TM(c.x) - px, TM(c.y) - py)
        else:
            a, e = t.GetStart(), t.GetEnd()
            d = pt_seg(px, py, TM(a.x), TM(a.y), TM(e.x), TM(e.y))
        if d < R:
            b.Delete(t); n += 1
    return n


def copper_points(b, net):
    """list of (layer_idx or None(both), geometry) for net copper."""
    prims = []
    for t in items_of_net(b, net):
        if t.Type() == pcbnew.PCB_VIA_T:
            c = t.GetPosition()
            prims.append(("via", None, (TM(c.x), TM(c.y), 0.3)))
        else:
            a, e = t.GetStart(), t.GetEnd()
            prims.append(("seg", 0 if t.GetLayer() == F_Cu else 1, (TM(a.x), TM(a.y), TM(e.x), TM(e.y), TM(t.GetWidth()) / 2)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net:
                c = p.GetPosition(); s = p.GetSize()
                both = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                prims.append(("pad", None if both else 0, (TM(c.x), TM(c.y), TM(s.x), TM(s.y), p.GetOrientationDegrees(), fp.GetReference() + "." + p.GetNumber())))
    return prims


def touches(prim, li, x, y):
    kind, lay, g = prim
    if lay is not None and lay != li:
        return False
    if kind == "via":
        return math.hypot(x - g[0], y - g[1]) <= 0.3
    if kind == "seg":
        return min(math.hypot(x - g[0], y - g[1]), math.hypot(x - g[2], y - g[3])) <= max(g[4] - 0.05, 0.05)
    return pt_rect(x, y, g[0], g[1], g[2] - 0.2, g[3] - 0.2, g[4]) <= 0.0


def components(prims):
    n = len(prims)
    par = list(range(n))
    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    def pts(p):
        kind, lay, g = p
        if kind == "seg":
            return [(lay, g[0], g[1]), (lay, g[2], g[3])]
        if kind == "via":
            return [(0, g[0], g[1]), (1, g[0], g[1])]
        return [(lay if lay is not None else 0, g[0], g[1])] + ([(1, g[0], g[1])] if lay is None else [])
    for i in range(n):
        for j in range(i + 1, n):
            if any(touches(prims[j], l, x, y) for l, x, y in pts(prims[i])) or \
               any(touches(prims[i], l, x, y) for l, x, y in pts(prims[j])):
                par[f(i)] = f(j)
    groups = {}
    for i in range(n):
        groups.setdefault(f(i), []).append(prims[i])
    return list(groups.values())


def route_between(b, net, width, src, dst_prims, window):
    cc = CopperChecker(b)
    r = width / 2
    x0, y0, x1, y1 = window
    def free(li, x, y):
        if not (x0 <= x <= x1 and y0 <= y <= y1 and 101 < x < 173 and 101 < y < 197):
            return False
        layer = F_Cu if li == 0 else B_Cu
        for nn, vx, vy, vd in cc.vias:
            if nn != net and math.hypot(x - vx, y - vy) < r + vd / 2 + ck(nn):
                return False
        for nn, lyr, ax, ay, bx, by, w in cc.segs:
            if nn != net and lyr == layer and pt_seg(x, y, ax, ay, bx, by) < r + w / 2 + ck(nn):
                return False
        for nn, layers, cx, cy, sx, sy, deg in cc.pads:
            if nn != net and layer in layers and pt_rect(x, y, cx, cy, sx, sy, deg) < r + ck(nn):
                return False
        return True
    sx, sy, sl = src
    start = (sl, 0, 0)
    dist = {start: 0.0}; prev = {start: None}
    pq = [(0.0, start)]
    goal = None
    while pq:
        d, c = heapq.heappop(pq)
        if d != dist[c]:
            continue
        x, y = sx + c[1] * STEP, sy + c[2] * STEP
        if d > 0 and any(touches(p, c[0], x, y) for p in dst_prims):
            goal = c; break
        for dd in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (c[0], c[1] + dd[0], c[2] + dd[1])
            nd = d + math.hypot(*dd)
            if nd < dist.get(n, 1e18) and free(n[0], sx + n[1] * STEP, sy + n[2] * STEP):
                dist[n] = nd; prev[n] = c; heapq.heappush(pq, (nd, n))
        n = (1 - c[0], c[1], c[2])
        nd = d + 15
        if nd < dist.get(n, 1e18) and cc.via_ok(x, y, net, d=0.6, clr=0.27):
            dist[n] = nd; prev[n] = c; heapq.heappush(pq, (nd, n))
    if goal is None:
        return False
    path = []
    c = goal
    while c is not None:
        path.append(c); c = prev[c]
    path.reverse()
    def emit(run):
        if len(run) < 2:
            return
        pts = [run[0]]
        for i in range(1, len(run) - 1):
            d1 = (run[i][1] - pts[-1][1], run[i][2] - pts[-1][2])
            d2 = (run[i + 1][1] - run[i][1], run[i + 1][2] - run[i][2])
            if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                pts.append(run[i])
        pts.append(run[-1])
        L = F_Cu if run[0][0] == 0 else B_Cu
        for a, e in zip(pts, pts[1:]):
            add_track(b, sx + a[1] * STEP, sy + a[2] * STEP, sx + e[1] * STEP, sy + e[2] * STEP, net, L, width)
    run = [path[0]]
    for c in path[1:]:
        if c[0] != run[-1][0]:
            emit(run)
            add_via(b, sx + c[1] * STEP, sy + c[2] * STEP, net, d=0.6, drill=0.3)
            run = [c]
        else:
            run.append(c)
    emit(run)
    return True


def reconnect(b, net, width, margin=4.0):
    for it in range(10):
        comps = components(copper_points(b, net))
        if len(comps) <= 1:
            return True
        comps.sort(key=len)
        small = comps[0]
        others = [p for cmp in comps[1:] for p in cmp]
        # source: a pad (or seg end) of the small component
        src = None
        for kind, lay, g in small:
            if kind == "pad":
                src = (g[0], g[1], 0 if lay is None else lay); break
        if src is None:
            kind, lay, g = small[0]
            src = (g[0], g[1], lay if lay is not None else 0) if kind != "seg" else (g[0], g[1], lay)
        # nearest other prim for window
        def ppos(p):
            return (p[2][0], p[2][1])
        tx, ty = min((ppos(p) for p in others), key=lambda q: math.hypot(q[0] - src[0], q[1] - src[1]))
        win = (min(src[0], tx) - margin, min(src[1], ty) - margin, max(src[0], tx) + margin, max(src[1], ty) + margin)
        ok = route_between(b, net, width, src, others, win)
        print(f"   reconnect {net}: comps={len(comps)} src={src} -> {'ok' if ok else 'FAIL'}")
        if not ok:
            return False
    return False


def gnd_stub(b, px, py, prefer=None):
    cc = CopperChecker(b)
    cands = []
    if prefer:
        cands.append(prefer)
    for rr in (0.9, 1.1, 1.3, 1.6, 2.0, 2.4):
        for k in range(24):
            a = 2 * math.pi * k / 24
            cands.append((px + rr * math.cos(a), py + rr * math.sin(a)))
    for vx, vy in cands:
        if cc.via_ok(vx, vy, "GND", d=0.6, clr=0.22) and cc.seg_ok(px, py, vx, vy, F_Cu, 0.3, "GND", clr=0.21):
            add_via(b, vx, vy, "GND", d=0.6, drill=0.3)
            add_track(b, px, py, vx, vy, "GND", F_Cu, 0.3)
            return (round(vx, 2), round(vy, 2))
    return None


CASES = [
    # (pad xy, nets to rip, rip radius, preferred via xy)
    ((118.4125, 131.1), [("GATE1", 0.3)], 2.0, None),
    ((122.6625, 124.85), [("BASE1", 0.3)], 2.0, None),
    ((133.5375, 124.365), [("COM", 0.3)], 2.0, None),
]


def main():
    b = pcbnew.LoadBoard(PCB)
    for (px, py), nets, R, pref in CASES:
        print("case", px, py)
        for net, w in nets:
            print("  ripped", net, rip_near(b, net, px, py, R))
        v = gnd_stub(b, px, py, pref)
        print("  GND via", v)
        for net, w in nets:
            ok = reconnect(b, net, w)
            print("  reconnected", net, ok)
    b.BuildConnectivity(); ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PCB, b)
    trim_dangling({n for _, nets, _, _ in CASES for n, _ in nets})


def trim_dangling(nets):
    import json, subprocess
    for it in range(8):
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "-o", "/tmp/fixwork/rr.json", PCB], capture_output=True)
        d = json.load(open("/tmp/fixwork/rr.json"))
        dang = []
        for v in d["violations"]:
            if v["type"] == "track_dangling":
                for i in v["items"]:
                    dang.append(i["uuid"])
        if not dang:
            print("no dangling; unconnected", len(d["unconnected_items"]))
            return
        b = pcbnew.LoadBoard(PCB)
        n = 0
        for t in list(b.GetTracks()):
            if t.m_Uuid.AsString() in dang and t.GetNetname() in nets:
                b.Delete(t); n += 1
        print("trimmed dangling", n)
        if n == 0:
            return
        b.BuildConnectivity(); ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(PCB, b)


if __name__ == "__main__":
    main()

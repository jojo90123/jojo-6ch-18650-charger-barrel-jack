#!/usr/bin/env python3
"""Review-fix post-processing: 5V trunk widening, GND stitching vias, OLED 3D model, refill.
Run after finish_board.py."""
import math
import sys
import pcbnew
from pcbnew import FromMM as MM, ToMM as TM, VECTOR2I, F_Cu, B_Cu, ZONE_FILLER

sys.path.insert(0, "/workspace/charger6/pcb")
from finish_board import CopperChecker, add_via, add_track  # noqa: E402

PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
PWR = set(["VIN", "5V"] + [f"BAT{i}" for i in range(1, 7)] + [f"CELL{i}" for i in range(1, 7)])


def refill(b):
    b.BuildConnectivity()
    ZONE_FILLER(b).Fill(b.Zones())


def widen_5v(b):
    cc = CopperChecker(b)
    n2 = n15 = 0
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetname() not in ("5V", "VIN"):
            continue
        a, e = t.GetStart(), t.GetEnd()
        x1, y1, x2, y2 = TM(a.x), TM(a.y), TM(e.x), TM(e.y)
        if math.hypot(x2 - x1, y2 - y1) < 0.05:
            continue
        for w in (2.0, 1.5):
            if TM(t.GetWidth()) >= w - 0.01:
                break
            if cc.seg_ok(x1, y1, x2, y2, t.GetLayer(), w, t.GetNetname(), clr=0.25):
                t.SetWidth(MM(w))
                if w == 2.0:
                    n2 += 1
                else:
                    n15 += 1
                cc = CopperChecker(b)
                break
    print(f"5V/VIN segments widened: {n2} to 2.0mm, {n15} to 1.5mm")


def narrow_power(b):
    out = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() in PWR and TM(t.GetWidth()) < 0.99:
            a, e = t.GetStart(), t.GetEnd()
            out.append((t.GetNetname(), round(TM(t.GetWidth()), 2), round(TM(a.x), 2), round(TM(a.y), 2),
                        round(TM(e.x), 2), round(TM(e.y), 2), t.GetLayerName(),
                        round(math.hypot(TM(e.x - a.x), TM(e.y - a.y)), 2)))
    return out


def gnd_polys(b):
    polys = {}
    for z in b.Zones():
        if z.GetNetname() == "GND":
            polys[z.GetLayer()] = z.GetFilledPolysList(z.GetLayer())
    return polys


def well_inside(polys, x, y, r=0.55):
    for layer in (F_Cu, B_Cu):
        ps = polys.get(layer)
        if ps is None:
            return False
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * .7, r * .7), (-r * .7, r * .7), (r * .7, -r * .7), (-r * .7, -r * .7)):
            if not ps.Contains(VECTOR2I(MM(x + dx), MM(y + dy))):
                return False
    return True


def stitch(b):
    polys = gnd_polys(b)
    cc = CopperChecker(b)
    existing = [(TM(t.GetPosition().x), TM(t.GetPosition().y)) for t in b.GetTracks()
                if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    added = []

    def try_add(x, y, spacing):
        if any(math.hypot(x - ex, y - ey) < spacing for ex, ey in existing + added):
            return False
        if not well_inside(polys, x, y):
            return False
        if not cc.via_ok(x, y, "GND", d=0.6, clr=0.30):
            return False
        # keep off mounting-hole pads and away from board edge
        if not (101.5 <= x <= 172.5 and 101.5 <= y <= 196.5):
            return False
        add_via(b, x, y, "GND", d=0.6, drill=0.3)
        cc.vias.append(("GND", x, y, 0.6))
        added.append((x, y))
        return True

    # 1) dense ring around each J_CH and U1..U6
    targets = []
    for n in range(1, 7):
        for ref in (f"J_CH{n}", f"U{n}"):
            fp = b.FindFootprintByReference(ref)
            bb = fp.GetBoundingBox(False)
            targets.append((ref, TM(bb.GetLeft()) - 2.0, TM(bb.GetTop()) - 2.0,
                            TM(bb.GetRight()) + 2.0, TM(bb.GetBottom()) + 2.0))
    per = {}
    for ref, x0, y0, x1, y1 in targets:
        cnt = 0
        y = y0
        while y <= y1:
            x = x0
            while x <= x1:
                if try_add(round(x, 2), round(y, 2), 2.4):
                    cnt += 1
                x += 0.5
            y += 0.5
        per[ref] = cnt
    # 2) board-wide grid (covers B.Cu signal bundles and pour bridges)
    grid = 0
    y = 102.0
    while y <= 196.0:
        x = 102.0
        while x <= 172.0:
            if try_add(round(x, 2), round(y, 2), 5.0):
                grid += 1
            x += 0.5
        y += 0.5
    print("Stitching vias per target:", per)
    print("Board-wide stitching vias:", grid, "total added:", len(added))
    return added


def oled_model(b):
    fp = b.FindFootprintByReference("J_OLED")
    names = [m.m_Filename for m in fp.Models()]
    if not any("OLED_096" in n for n in names):
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = "${KIPRJMOD}/3dmodels/OLED_096.wrl"
        fp.Models().push_back(m)
        print("Added OLED 3D model to J_OLED")


def main():
    b = pcbnew.LoadBoard(PCB)
    widen_5v(b)
    oled_model(b)
    refill(b)
    pcbnew.SaveBoard(PCB, b)
    b = pcbnew.LoadBoard(PCB)
    stitch(b)
    refill(b)
    pcbnew.SaveBoard(PCB, b)
    nar = narrow_power(b)
    print("Power segments still < 1.0 mm:", len(nar))
    for r in nar:
        print("  ", r)


if __name__ == "__main__":
    main()

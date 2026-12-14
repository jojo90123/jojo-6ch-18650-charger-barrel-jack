#!/usr/bin/env python3
"""Fix DRC GND leftovers: starved thermals / isolated GND pads get a stub + via; isolated pour islands get vias."""
import json, math, sys, subprocess
import pcbnew
from pcbnew import FromMM as MM, ToMM as TM, F_Cu, B_Cu, ZONE_FILLER, VECTOR2I
sys.path.insert(0, "/workspace/charger6/pcb")
from finish_board import CopperChecker, add_via, add_track, point_in_poly

PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
REP = "/tmp/fixwork/drc_fix.json"


def drc():
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", REP, PCB],
                   capture_output=True)
    return json.load(open(REP))


def pads_to_fix(d):
    out = set()
    for v in d["violations"]:
        if v["severity"] == "error" and v["type"] == "starved_thermal":
            for i in v["items"]:
                if i["description"].startswith("Pad"):
                    out.add((round(i["pos"]["x"], 3), round(i["pos"]["y"], 3)))
    for u in d["unconnected_items"]:
        for i in u["items"]:
            if i["description"].startswith("Pad") and "[GND]" in i["description"]:
                out.add((round(i["pos"]["x"], 3), round(i["pos"]["y"], 3)))
    return out


def stub_via(b, px, py, solid_fallback=True):
    cc = CopperChecker(b)
    for r in (1.0, 1.3, 1.6, 2.0, 2.4, 2.8, 3.2):
        for k in range(24):
            a = 2 * math.pi * k / 24
            vx, vy = px + r * math.cos(a), py + r * math.sin(a)
            if cc.via_ok(vx, vy, "GND", d=0.6, clr=0.22) and cc.seg_ok(px, py, vx, vy, F_Cu, 0.3, "GND", clr=0.21):
                add_via(b, vx, vy, "GND", d=0.6, drill=0.3)
                add_track(b, px, py, vx, vy, "GND", F_Cu, 0.3)
                return (round(vx, 2), round(vy, 2))
    return None


def main():
    for it in range(4):
        d = drc()
        errs = [v for v in d["violations"] if v["severity"] == "error"]
        print(f"iter {it}: errors={len(errs)} unconnected={len(d['unconnected_items'])}")
        pads = pads_to_fix(d)
        b = pcbnew.LoadBoard(PCB)
        changed = False
        for (px, py) in sorted(pads):
            res = stub_via(b, px, py)
            print("  pad", px, py, "->", res)
            if res:
                changed = True
            else:
                # fall back: solid zone connection on this pad
                for fp in b.GetFootprints():
                    for p in fp.Pads():
                        c = p.GetPosition()
                        if abs(TM(c.x) - px) < 0.01 and abs(TM(c.y) - py) < 0.01:
                            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
                            print("   solid zone connection on", fp.GetReference(), p.GetNumber())
                            changed = True
        # isolated islands: zone-zone unconnected -> try vias inside every small island of each layer
        cc = CopperChecker(b)
        anchors = [(TM(t.GetPosition().x), TM(t.GetPosition().y)) for t in b.GetTracks()
                   if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    anchors.append((TM(p.GetPosition().x), TM(p.GetPosition().y)))
        for z in b.Zones():
            if z.GetNetname() != "GND":
                continue
            ps = z.GetFilledPolysList(z.GetLayer())
            for idx in range(ps.OutlineCount()):
                ol = ps.Outline(idx)
                pts = [(TM(ol.CPoint(i).x), TM(ol.CPoint(i).y)) for i in range(ol.PointCount())]
                xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
                if max(xs) - min(xs) > 60 and max(ys) - min(ys) > 80:
                    continue
                if any(point_in_poly(ax, ay, pts) for ax, ay in anchors):
                    continue
                best = None
                y = min(ys) + 0.3
                while y <= max(ys) - 0.3 and not best:
                    x = min(xs) + 0.3
                    while x <= max(xs) - 0.3:
                        if point_in_poly(x, y, pts) and cc.via_ok(x, y, "GND", d=0.6, clr=0.21):
                            best = (x, y); break
                        x += 0.1
                    y += 0.1
                lname = b.GetLayerName(z.GetLayer())
                if best:
                    add_via(b, best[0], best[1], "GND", d=0.6, drill=0.3)
                    cc.vias.append(("GND", best[0], best[1], 0.6))
                    anchors.append(best)
                    changed = True
                    print(f"  island via {lname} at ({best[0]:.2f},{best[1]:.2f})")
                else:
                    print(f"  island {lname} x=[{min(xs):.2f},{max(xs):.2f}] y=[{min(ys):.2f},{max(ys):.2f}] no via spot")
        b.BuildConnectivity()
        ZONE_FILLER(b).Fill(b.Zones())
        pcbnew.SaveBoard(PCB, b)
        if not changed:
            break
    d = drc()
    print("final errors", sum(1 for v in d["violations"] if v["severity"] == "error"), "unconnected", len(d["unconnected_items"]))


if __name__ == "__main__":
    main()

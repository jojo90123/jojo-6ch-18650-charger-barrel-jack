#!/usr/bin/env python3
"""Regenerate JLC BOM/CPL, Gerber zip (+drill) from the finished board."""
import csv, os, subprocess, zipfile, glob, collections
import pcbnew

PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
OUT = "/workspace/charger6/jlcpcb"
GER = os.path.join(OUT, "gerbers")
NAME = "ESP32_6ch_charger"

# (value, footprint-name) -> LCSC ; rotation correction per LCSC (EasyEDA package orientation)
LCSC = {
    ("100nF", "C_0805_2012Metric"): "C49678",
    ("10uF", "C_0805_2012Metric"): "C15850",
    ("SMBJ5.0A", "D_SMB"): "C83333",
    ("AO3401A", "SOT-23"): "C15127",
    ("MMBT3904", "SOT-23"): "C20526",      # CJ MMBT3904, JLC basic (C108429 was out of stock)
    ("BAT54S", "SOT-23"): "C47546",
    ("100k", "R_0805_2012Metric"): "C149504",
    ("10k", "R_0805_2012Metric"): "C17414",
    ("3.9k", "R_0805_2012Metric"): "C17614",
    ("4.7k", "R_0805_2012Metric"): "C17673",
    ("TP4056", "TP4056_ESOP8_EP_ThermalVias"): "C16581",
    ("TC74HC4051AF", "SO-16_5.3x10.2mm_P1.27mm"): "C4153823",  # CD4051 pinout, SOP-16 5.3mm (C87646 out of stock)
    ("1nF", "C_0805_2012Metric"): "C1791",   # Samsung CL21C102JBCNNNC C0G 50V (no basic C0G 1nF exists)
    ("B5819W", "D_SOD-123"): "C8598",       # OR-ing Schottky D2, JLC basic
    ("PCF8574T", "SOIC-16W_7.5x10.3mm_P1.27mm"): "C7605",
}
ROT_CORR = {"C16581": 270, "C4153823": 270, "C7605": 270,   # EasyEDA SOIC/ESOP: pin 1 bottom-left = KiCad +270
            "C15127": 180, "C20526": 180, "C47546": 180, "C8598": 0}


def natkey(r):
    import re
    m = re.match(r"([A-Z_]+)(\d+)", r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)


def main():
    b = pcbnew.LoadBoard(PCB)
    ox, oy = [pcbnew.ToMM(v) for v in (b.GetDesignSettings().GetAuxOrigin().x, b.GetDesignSettings().GetAuxOrigin().y)]
    rows, groups, skipped = [], collections.OrderedDict(), []
    for f in sorted(b.GetFootprints(), key=lambda f: natkey(f.GetReference())):
        ref, val = f.GetReference(), f.GetValue()
        fpn = str(f.GetFPID().GetLibItemName())
        key = (val, fpn)
        if key not in LCSC:
            skipped.append(ref)
            continue
        lc = LCSC[key]
        assert all(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD or p.GetNumber() == "9" for p in f.Pads()), ref
        groups.setdefault((val, fpn, lc), []).append(ref)
        p = f.GetPosition()
        x, y = pcbnew.ToMM(p.x) - ox, oy - pcbnew.ToMM(p.y)
        rot = int(round(f.GetOrientationDegrees() + ROT_CORR.get(lc, 0))) % 360
        rows.append((ref, f"{x:.4f}mm", f"{y:.4f}mm", "Top" if f.GetLayer() == pcbnew.F_Cu else "Bottom", rot))
    order = sorted(groups.items(), key=lambda kv: natkey(kv[1][0]))
    with open(os.path.join(OUT, f"{NAME}_JLC_BOM.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fpn, lc), refs in order:
            w.writerow([val, ",".join(refs), fpn, lc])
    with open(os.path.join(OUT, f"{NAME}_JLC_CPL.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in sorted(rows, key=lambda r: natkey(r[0])):
            w.writerow(r)
    print("SMD placements:", len(rows), "BOM lines:", len(groups))
    print("Not JLC-assembled:", skipped)

    # Gerbers + drill
    for fn in glob.glob(os.path.join(GER, "*")):
        os.remove(fn)
    os.makedirs(GER, exist_ok=True)
    layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "-o", GER + "/", "-l", layers,
                    "--use-drill-file-origin", PCB], check=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "-o", GER + "/", "--format", "excellon",
                    "--drill-origin", "plot", "--excellon-units", "mm", "--excellon-oval-format", "alternate",
                    PCB], check=True)
    z = os.path.join(OUT, f"{NAME}_gerbers.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(glob.glob(os.path.join(GER, "*"))):
            if fn.endswith((".gbrjob", ".pdf")):
                continue
            zf.write(fn, os.path.basename(fn))
    print("Wrote", z, sorted(os.path.basename(n) for n in zipfile.ZipFile(z).namelist()))


if __name__ == "__main__":
    main()

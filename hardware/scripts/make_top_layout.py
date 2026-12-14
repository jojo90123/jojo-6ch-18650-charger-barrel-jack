#!/usr/bin/env python3
"""pcb_top_layout.png from the real board: composite of B.Cu, F.Cu, F.Mask openings, drills, F.Silkscreen, outline."""
import subprocess, glob, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PCB = "/workspace/charger6/pcb/ESP32_6ch_charger/ESP32_6ch_charger.kicad_pcb"
OUT = "/workspace/charger6/pcb_top_layout.png"
TMP = "/tmp/fixwork/lay"
DPI = 600
X0, Y0, X1, Y1 = 99.0, 99.0, 175.0, 199.0   # board 100..174 x 100..198 plus margin
layers = {"F.Cu": "fcu", "B.Cu": "bcu", "F.Silkscreen": "silk", "F.Mask": "mask", "Edge.Cuts": "edge"}
masks = {}
for lname, key in layers.items():
    pdf = f"{TMP}/{key}.pdf"
    subprocess.run(["kicad-cli", "pcb", "export", "pdf", "-l", lname, "--mode-single", "--black-and-white",
                    "--drill-shape-opt", "2" if key in ("fcu", "bcu") else "0", "-o", pdf, PCB], check=True, capture_output=True)
    subprocess.run(["pdftoppm", "-gray", "-r", str(DPI), "-singlefile", pdf, f"{TMP}/{key}"], check=True)
    im = Image.open(f"{TMP}/{key}.pgm")
    k = DPI / 25.4
    im = im.crop((int(X0 * k), int(Y0 * k), int(X1 * k), int(Y1 * k)))
    masks[key] = np.array(im) < 128
h, w = masks["fcu"].shape
# drill holes: white inside copper rings appear as non-dark holes enclosed; approximate using F.Cu with drills vs without
pdf = f"{TMP}/fcu_nodrill.pdf"
subprocess.run(["kicad-cli", "pcb", "export", "pdf", "-l", "F.Cu", "--mode-single", "--black-and-white",
                "--drill-shape-opt", "0", "-o", pdf, PCB], check=True, capture_output=True)
subprocess.run(["pdftoppm", "-gray", "-r", str(DPI), "-singlefile", pdf, f"{TMP}/fcu_nd"], check=True)
k = DPI / 25.4
nd = np.array(Image.open(f"{TMP}/fcu_nd.pgm").crop((int(X0 * k), int(Y0 * k), int(X1 * k), int(Y1 * k)))) < 128
drill = nd & ~masks["fcu"]
img = np.zeros((h, w, 3), dtype=np.float32)
img[:] = (250, 250, 250)
board = np.zeros((h, w), bool)
# fill board interior from edge mask (flood fill outside)
em = Image.fromarray(np.where(masks["edge"], 0, 255).astype(np.uint8))
ImageDraw.floodfill(em, (2, 2), 128)
board = np.array(em) != 128
img[board] = (18, 64, 38)                                   # solder-mask green substrate
def blend(m, col, a):
    img[m] = img[m] * (1 - a) + np.array(col, np.float32) * a
blend(masks["bcu"] & board, (40, 90, 170), 0.55)           # bottom copper (blue)
blend(masks["fcu"] & board, (200, 60, 50), 0.85)           # top copper (red)
blend(masks["mask"] & masks["fcu"], (220, 175, 80), 0.9)   # exposed pads (gold)
blend(drill, (30, 30, 30), 1.0)
blend(masks["silk"], (245, 245, 245), 1.0)
blend(masks["edge"], (230, 230, 120), 1.0)
out = Image.fromarray(img.clip(0, 255).astype(np.uint8))
out = out.resize((1792, int(1792 * h / w)), Image.LANCZOS)
# legend strip
W2, H2 = out.size
canvas = Image.new("RGB", (W2, H2 + 90), (250, 250, 250))
canvas.paste(out, (0, 0))
d = ImageDraw.Draw(canvas)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
except Exception:
    f = ImageFont.load_default()
x = 30
for col, lab in (((200, 60, 50), "F.Cu (top)"), ((40, 90, 170), "B.Cu (bottom)"), ((220, 175, 80), "exposed pads"),
                 ((245, 245, 245), "silkscreen"), ((18, 64, 38), "board")):
    d.rectangle((x, H2 + 30, x + 30, H2 + 60), fill=col, outline=(0, 0, 0))
    d.text((x + 40, H2 + 30), lab, fill=(0, 0, 0), font=f)
    x += 340
d.text((30, H2 - 0), "", fill=(0, 0, 0))
canvas.save(OUT)
print("wrote", OUT, canvas.size)

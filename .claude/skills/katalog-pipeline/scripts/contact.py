#!/usr/bin/env python3
"""Kontaktbogen aller exportierten Katalogbilder mit Foliennummer.

Aufruf: contact.py OUTDIR [--slides 1-32] [--tile 260] [--cols 8] [--out bogen.jpg]
"""
import argparse, json, os
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("outdir"); ap.add_argument("--slides", default="1-64")
ap.add_argument("--tile", type=int, default=260); ap.add_argument("--cols", type=int, default=8)
ap.add_argument("--out", default=None)
a = ap.parse_args()
lo, hi = map(int, a.slides.split("-"))
slides = json.load(open(os.path.join(a.outdir, "slides.json")))
items = [(s["slide"], p) for s in slides if lo <= s["slide"] <= hi for p in s["pictures"]]
T = a.tile; rows = (len(items) + a.cols - 1) // a.cols
sheet = Image.new("RGB", (a.cols * T, rows * (T + 18)), (128, 128, 128))
d = ImageDraw.Draw(sheet)
for i, (n, p) in enumerate(items):
    im = Image.open(os.path.join(a.outdir, "img", p["file"])).convert("RGBA")
    bg = Image.new("RGBA", im.size, (200, 200, 200, 255)); bg.alpha_composite(im)
    bg.thumbnail((T - 4, T - 4))
    x, y = (i % a.cols) * T, (i // a.cols) * (T + 18)
    sheet.paste(bg.convert("RGB"), (x + 2, y + 18))
    d.text((x + 3, y + 3), f"F{n} {p['file'].split('_')[1].split('.')[0]} {p['w']}x{p['h']}", fill=(0, 0, 0))
out = a.out or os.path.join(a.outdir, f"bogen_{lo}-{hi}.jpg")
sheet.save(out, quality=85); print(out, sheet.size, len(items), "Bilder")

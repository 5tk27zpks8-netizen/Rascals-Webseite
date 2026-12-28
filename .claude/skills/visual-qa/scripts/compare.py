"""Vergleichsbild für ein Modul: obere Reihe Referenzframes, untere Reihe eigene Aufnahmen (gleiche Zeitpunkte).
Aufruf: python3 compare.py OUT.png "Titel" --ref a.jpg b.jpg ... --ist x.png y.png ..."""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("title")
ap.add_argument("--ref", nargs="+", required=True)
ap.add_argument("--ist", nargs="+", required=True)
ap.add_argument("--hoehe", type=int, default=360)
a = ap.parse_args()
H = a.hoehe
font_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "teamshop-3d", "assets-src", "fonts", "Manrope[wght].ttf")
try:
    font = ImageFont.truetype(font_path, 22)
except OSError:
    font = ImageFont.load_default()


def row(paths):
    ims = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        ims.append(im.resize((int(im.width * H / im.height), H)))
    return ims


r1, r2 = row(a.ref), row(a.ist)
W = max(sum(i.width for i in r1), sum(i.width for i in r2)) + 140
out = Image.new("RGB", (W, H * 2 + 80), "#f4f4f6")
d = ImageDraw.Draw(out)
d.text((14, 12), a.title, fill="#21254b", font=font)
for y, ims, label in ((50, r1, "Referenz"), (60 + H, r2, "Umsetzung")):
    d.text((14, y + H // 2), label, fill="#333", font=font)
    x = 130
    for im in ims:
        out.paste(im, (x, y))
        x += im.width + 4
out.save(a.out, optimize=True)
print(a.out, out.size)

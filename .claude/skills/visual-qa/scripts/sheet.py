"""Bogen je Produkt: Katalogbild links, 8 Winkel (2 x 4) rechts, beschriftet.
Aufruf: python3 sheet.py FRAMEDIR KATALOGBILD OUT.png "Titel" """
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

frames, catalog, out, title = sys.argv[1:5]
H = 420
font_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "teamshop-3d", "assets-src", "fonts", "Manrope[wght].ttf")
try:
    font = ImageFont.truetype(font_path, 22)
    small = ImageFont.truetype(font_path, 16)
except OSError:
    font = small = ImageFont.load_default()
raw = [(a, Image.open(os.path.join(frames, f"w{a:03d}.png")).convert("RGB")) for a in range(0, 360, 45)]
# Gemeinsamen Bildausschnitt aller Winkel bestimmen (Hintergrund = Farbe oben links), damit kleine
# Teile wie Caps nicht winzig erscheinen; Seitenverhältnis 7:9 bleibt erhalten.
box = None
for _, im in raw:
    bg = Image.new("RGB", im.size, im.getpixel((2, 2)))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 34 else 0)  # Schatten (ca. 26) zählt nicht
    bb = diff.getbbox()
    if bb:
        box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
W0, H0 = raw[0][1].size
if box:
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    ch = max((box[3] - box[1]) * 1.1, (box[2] - box[0]) * 1.04 * H0 / W0, H0 * 0.35)
    ch = min(ch, H0)
    cw = ch * W0 / H0
    x0 = min(max(cx - cw / 2, 0), W0 - cw)
    y0 = min(max(cy - ch / 2, 0), H0 - ch)
    crop = (int(x0), int(y0), int(x0 + cw), int(y0 + ch))
else:
    crop = (0, 0, W0, H0)
tiles = []
for a, im in raw:
    im = im.crop(crop)
    im = im.resize((int(im.width * H / im.height), H), Image.LANCZOS)
    tiles.append((a, im))
tw = tiles[0][1].width
# Untersicht (nur Kopfbedeckungen): eigene fünfte Spalte, eigener Ausschnitt
under = None
up = os.path.join(frames, "u000.png")
if os.path.exists(up):
    im = Image.open(up).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((2, 2)))
    bb = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 34 else 0).getbbox()
    if bb:
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        ch = min(max((bb[3] - bb[1]) * 1.1, (bb[2] - bb[0]) * 1.04 * H0 / W0), H0)
        cw = ch * W0 / H0
        x0 = min(max(cx - cw / 2, 0), W0 - cw)
        y0 = min(max(cy - ch / 2, 0), H0 - ch)
        im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
    under = im.resize((int(im.width * H / im.height), H), Image.LANCZOS)
cat = Image.open(catalog).convert("RGB")
# Katalogbild auf die Spaltengröße bringen (kleine Folienbilder werden zum Vergleichen vergrößert)
sc = min(H * 2 * 0.9 / cat.width, H * 2 / cat.height, 4.0)
cat = cat.resize((max(1, int(cat.width * sc)), max(1, int(cat.height * sc))), Image.LANCZOS)
W = cat.width + 30 + tw * (5 if under else 4) + 30
sheet = Image.new("RGB", (W, H * 2 + 70), "#f4f4f6")
d = ImageDraw.Draw(sheet)
d.text((16, 14), title, fill="#21254b", font=font)
sheet.paste(cat, (10, 60 + (H * 2 - cat.height) // 2))
d.text((14, 60 + H * 2 - 22), "Katalog", fill="#555", font=small)
for i, (a, im) in enumerate(tiles):
    x = cat.width + 30 + (i % 4) * tw
    y = 60 + (i // 4) * H
    sheet.paste(im, (x, y))
    d.text((x + 8, y + 6), f"{a}°", fill="#333", font=small)
if under:
    x = cat.width + 30 + 4 * tw
    sheet.paste(under, (x, 60))
    d.text((x + 8, 66), "Untersicht", fill="#333", font=small)
sheet.save(out, optimize=True)
print(out, sheet.size)

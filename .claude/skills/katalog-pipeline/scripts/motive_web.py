"""Motive für das Web: PNG (Druckvorlage) -> WebP mit Alpha, längste Kante <= MAX.
Aufruf: python3 motive_web.py SRC_DIR DST_DIR [MAX=1024] [META_JSON]
META_JSON (z. B. teamshop-3d/src/data/motive.json) bekommt zusätzlich die Bildmaße für die App."""
import json
import os
import sys

from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
mx = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
os.makedirs(dst, exist_ok=True)
meta = {}
total = 0
for f in sorted(os.listdir(src)):
    if not f.endswith(".png"):
        continue
    im = Image.open(os.path.join(src, f)).convert("RGBA")
    im.thumbnail((mx, mx), Image.LANCZOS)
    out = os.path.join(dst, f[:-4] + ".webp")
    im.save(out, quality=90, method=6)
    total += os.path.getsize(out)
    meta[f[:-4]] = {"w": im.width, "h": im.height}
for path in [os.path.join(dst, "motive.json")] + sys.argv[4:5]:
    with open(path, "w") as fh:
        json.dump(meta, fh, indent=1)
print(f"{len(meta)} Motive -> {dst}, zusammen {total / 1024:.0f} KB")

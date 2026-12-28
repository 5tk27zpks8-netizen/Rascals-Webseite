#!/usr/bin/env python3
"""PPTX auslesen: Texte und Originalbilder je Folie (ungeschnitten), in Präsentationsreihenfolge.

Aufruf: extract.py KATALOG.pptx OUTDIR
Schreibt OUTDIR/slides.json und OUTDIR/img/sNN_K.<ext> (Originaldatei aus der PPTX, nicht die Folie).
"""
import hashlib, json, os, sys
from pptx import Presentation
from pptx.util import Emu
from PIL import Image
import io

src, out = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(out, "img"), exist_ok=True)
prs = Presentation(src)
slides = []

def walk(shapes):
    for sh in shapes:
        if sh.shape_type == 6:  # Gruppe
            yield from walk(sh.shapes)
        else:
            yield sh

for n, slide in enumerate(prs.slides, start=1):
    texts, pics = [], []
    for sh in walk(slide.shapes):
        if sh.has_text_frame:
            t = " ".join(p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip())
            if t: texts.append(t)
        if sh.shape_type == 13 or hasattr(sh, "image"):
            try: img = sh.image
            except Exception: continue
            blob = img.blob
            h = hashlib.sha1(blob).hexdigest()[:10]
            im = Image.open(io.BytesIO(blob))
            name = f"s{n:02d}_{len(pics)}.{img.ext}"
            with open(os.path.join(out, "img", name), "wb") as fh: fh.write(blob)
            crop = {k: round(getattr(sh, f"crop_{k}"), 4) for k in ("left", "right", "top", "bottom")}
            pics.append({"file": name, "sha": h, "w": im.width, "h": im.height, "mode": im.mode,
                         "alpha": im.mode in ("RGBA", "LA", "P") and "A" in im.getbands() or im.mode == "RGBA",
                         "crop": crop, "box": [round(Emu(v).cm, 2) for v in (sh.left, sh.top, sh.width, sh.height)]})
    slides.append({"slide": n, "texts": texts, "pictures": pics})
with open(os.path.join(out, "slides.json"), "w") as fh: json.dump(slides, fh, ensure_ascii=False, indent=1)
print(f"{len(slides)} Folien, {sum(len(s['pictures']) for s in slides)} Bilder -> {out}")

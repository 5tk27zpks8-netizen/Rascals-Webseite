#!/usr/bin/env python3
"""Druckmotive erzeugen: Originalbilder zuschneiden, freistellen (rembg oder Schwarz-Schlüssel), umfärben, Schriftzüge setzen.

Aufruf: motive.py MOTIVE.json KATDIR(Ausgabe von extract.py) FONTDIR OUTDIR [--rembg PYTHON]
Schreibt OUTDIR/<id>.png (RGBA, auf Inhalt zugeschnitten, längste Seite max. 2048 px) und OUTDIR/motive.json.
"""
import argparse, json, math, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("spec"); ap.add_argument("katdir"); ap.add_argument("fontdir"); ap.add_argument("outdir")
ap.add_argument("--rembg", default="/opt/tools/rembgenv/bin/python")
a = ap.parse_args()
os.makedirs(a.outdir, exist_ok=True)
spec = json.load(open(a.spec))["motive"]

def hexrgba(h):
    h = h.lstrip("#"); v = [int(h[i:i + 2], 16) for i in range(0, len(h), 2)]
    return tuple(v + [255] * (4 - len(v)))

def trim(im, pad=6):
    bb = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    im = im.crop(bb) if bb else im
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad)); out.paste(im, (pad, pad)); return out

def limit(im, side=2048):
    s = side / max(im.size)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) if s < 1 else im

def freistellen(path):
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "o.png")
        code = ("import sys;from rembg import remove,new_session;from PIL import Image;"
                "s=new_session('isnet-general-use');im=Image.open(sys.argv[1]).convert('RGB');"
                "remove(im,session=s,post_process_mask=True).save(sys.argv[2])")
        subprocess.run([a.rembg, "-c", code, path, out], check=True)
        return Image.open(out).convert("RGBA")

def text_motif(s):
    lines = s["text"].split("|")
    fname = "Manrope[wght].ttf" if s.get("font") == "manrope" else "Graduate-Regular.ttf"
    size = 220; font = ImageFont.truetype(os.path.join(a.fontdir, fname), size)
    if s.get("font") == "manrope":
        try: font.set_variation_by_axes([800])
        except Exception: pass
    sw0 = s.get("strokeWidth", 0); fett = s.get("fett", 0)
    fill = hexrgba(s["fill"]); stroke = hexrgba(s.get("stroke", "#00000000"))
    sw = sw0 + fett  # Gesamtrand für die Maße

    def glyph(draw, xy, txt):
        # "fett": Strichstärke der Schrift wird mit einem Rand in Füllfarbe verdickt,
        # der farbige Außenrand (strokeWidth) liegt darunter.
        if fett:
            if sw0:
                draw.text(xy, txt, font=font, fill=stroke, stroke_width=sw, stroke_fill=stroke)
            draw.text(xy, txt, font=font, fill=fill, stroke_width=fett, stroke_fill=fill)
        else:
            draw.text(xy, txt, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke)
    rendered = []
    for ln in lines:
        if s.get("bogen"):
            # Buchstaben einzeln auf einem Kreisbogen (College-Bogen), Krümmung = bogen
            widths = [font.getbbox(c, stroke_width=sw)[2] for c in ln]
            total = sum(widths) + 8 * len(ln)
            R = total / (2 * math.sin(s["bogen"] * math.pi)) if s["bogen"] else 1e9
            H = size + 2 * sw + int(R * (1 - math.cos(s["bogen"] * math.pi))) + 40
            canvas = Image.new("RGBA", (int(total + 2 * sw + 80), H + 40), (0, 0, 0, 0))
            x = -total / 2
            for c, w in zip(ln, widths):
                ang = (x + w / 2) / R
                g = Image.new("RGBA", (int(w + 2 * sw + 20), size + 2 * sw + 40), (0, 0, 0, 0))
                glyph(ImageDraw.Draw(g), (10 + sw, 10 + sw), c)
                g = g.rotate(-math.degrees(ang), resample=Image.BICUBIC, expand=True)
                cx = canvas.width / 2 + R * math.sin(ang); cy = 20 + g.height / 2 + R * (1 - math.cos(ang))
                canvas.alpha_composite(g, (int(cx - g.width / 2), int(cy - g.height / 2)))
                x += w + 8
            rendered.append(trim(canvas, 0))
        else:
            bb = font.getbbox(ln, stroke_width=sw)
            im = Image.new("RGBA", (bb[2] + 2 * sw + 20, bb[3] + 2 * sw + 20), (0, 0, 0, 0))
            glyph(ImageDraw.Draw(im), (10 + sw, 10 + sw), ln)
            rendered.append(trim(im, 0))
    W = max(r.width for r in rendered); H = sum(r.height for r in rendered) + 30 * (len(rendered) - 1)
    out = Image.new("RGBA", (W, H)); y = 0
    for r in rendered:
        out.alpha_composite(r, ((W - r.width) // 2, y)); y += r.height + 30
    return out

index = {}
for mid, s in spec.items():
    if "text" in s:
        im = text_motif(s); quelle = "schrift"
    else:
        path = os.path.join(a.katdir, "img", s["bild"])
        if s.get("freistellen") == "schwarz":
            # Motiv auf Schwarz (Druckvorlage für dunkle Stoffe): Helligkeit wird zur Deckung,
            # reines Schwarz wird durchsichtig, dunkle Töne bleiben halb deckend.
            rgb = Image.open(path).convert("RGB")
            mx = ImageChops.lighter(ImageChops.lighter(rgb.getchannel(0), rgb.getchannel(1)), rgb.getchannel(2))
            alpha = mx.point(lambda v: max(0, min(255, (v - 16) * 255 // 44)))
            im = rgb.convert("RGBA"); im.putalpha(alpha)
        elif s.get("freistellen"):
            im = freistellen(path)
        else:
            im = Image.open(path).convert("RGBA")
        quelle = f"folie {s['folie']}"
        if s.get("farbe"):
            r, g, b, _ = hexrgba(s["farbe"])
            # Helligkeit als Deckung: dunkle Linien bleiben dunkel, helle Flächen nehmen die Zielfarbe an
            lum = im.convert("L"); alpha = im.getchannel("A")
            col = Image.new("RGBA", im.size, (r, g, b, 255))
            shade = ImageChops.multiply(col, Image.merge("RGBA", [lum.point(lambda v: 90 + v * 165 // 255)] * 3 + [alpha]))
            shade.putalpha(alpha); im = shade
    im = limit(trim(im))
    im.save(os.path.join(a.outdir, f"{mid}.png"), optimize=True)
    index[mid] = {"w": im.width, "h": im.height, "aspect": round(im.width / im.height, 4), "quelle": quelle}
    print(f"{mid:30s} {im.width}x{im.height}  {quelle}")
json.dump(index, open(os.path.join(a.outdir, "motive.json"), "w"), indent=1, ensure_ascii=False)

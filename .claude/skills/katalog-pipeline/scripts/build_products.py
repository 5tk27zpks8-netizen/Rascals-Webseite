#!/usr/bin/env python3
"""products.json aus PPTX-Auszug (slides.json) und kuratierten Angaben bauen; Stofffarbe aus dem Katalogbild messen.

Aufruf: build_products.py KATDIR KURATIERT.json OUT_products.json CSV_VORLAGE [--bogen farbproben.jpg]
- Name/Artikelnummer aus den Folientexten (Schreibfehler korrigiert), Overrides aus kuratiert.json.
- colorHex: Median der Stoffpixel im Bild (Hintergrund per Randfüllung entfernt, helle Druckflächen ignoriert)
  oder in der kuratierten 'probe' (relative Box x0,y0,x1,y1).
- Preise/Größen bleiben null; die CSV-Vorlage wird (nur falls nicht vorhanden) mit allen Produkten angelegt.
"""
import argparse, csv, json, os, re
import numpy as np
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("katdir"); ap.add_argument("kuratiert"); ap.add_argument("out"); ap.add_argument("csv")
ap.add_argument("--bogen", default=None)
a = ap.parse_args()
slides = {s["slide"]: s for s in json.load(open(os.path.join(a.katdir, "slides.json")))}
kur = json.load(open(a.kuratiert))["produkte"]
FIX = {"Zip-Pulover": "Zip-Pullover", "Oversice": "Oversize", "T-SHIRT": "T-Shirt", "Men´s": "Men's"}
GROUP_HEADS = {"KOPFBEDECKUNG", "HOODIES & SWEATER", "SHIRTS & POLOS", "TRAINING", "JACKEN & HOSEN", "ACCESSOIRES"}

def fix(t):
    for k, v in FIX.items(): t = t.replace(k, v)
    return re.sub(r"\s+", " ", t).strip()

def name_and_article(s):
    texts = [t for t in s["texts"] if t.strip() and t.strip() not in GROUP_HEADS and t.strip() != "HELLENSTEIN RASCALS" and not re.fullmatch(r"\d+", t.strip())]
    art = None
    for t in s["texts"]:
        m = re.search(r"Art\.-Nr\.\s*(.+)", t)
        if m: art = re.sub(r"\s+", " ", m.group(1)).strip()
    if art is None:
        for i, t in enumerate(s["texts"]):
            if t.strip().startswith("Art.-Nr.") and i + 1 < len(s["texts"]): art = s["texts"][i + 1].strip()
    names = [t for t in texts if not t.startswith("Art.-Nr") and "Fotoübersicht" not in t]
    return fix(names[0]) if names else None, (fix(art) if art else None)

def measure(path, probe=None):
    im = Image.open(path).convert("RGB"); arr = np.asarray(im).astype(np.int16); H, W, _ = arr.shape
    if probe:
        x0, y0, x1, y1 = probe
        reg = arr[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)].reshape(-1, 3)
        return np.median(reg, axis=0)
    border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
    bg = np.median(border, axis=0)
    diff = np.abs(arr - bg).sum(axis=2)
    mask = diff > 60
    lum = arr.mean(axis=2)
    px = arr[mask]
    if len(px) < 50: return bg
    # Druckflächen (deutlich heller/bunter als der Stoff) ausblenden: dunkelste 70 % bei dunklen Stoffen,
    # sonst die häufigste Helligkeitsklasse
    l = px.mean(axis=1)
    hist, edges = np.histogram(l, bins=16, range=(0, 256))
    k = hist.argmax(); sel = (l >= edges[k] - 8) & (l <= edges[k + 1] + 8)
    return np.median(px[sel], axis=0)

products, swatches = [], []
for k in kur:
    s = slides[k["slide"]]
    name, art = name_and_article(s)
    name = k.get("name", name)
    pic = s["pictures"][k.get("bild", 0)]
    rgb = measure(os.path.join(a.katdir, "img", pic["file"]), k.get("probe"))
    hexc = "#%02x%02x%02x" % tuple(int(round(v)) for v in rgb)
    views = k["views"]
    p = {"id": k["id"], "slide": k["slide"], "name": name, "articleNo": art, "group": k["group"],
         "description": k["description"], "price": None, "sizes": None, "base": k["base"], "fabric": k["fabric"],
         "colorHex": k.get("colorHex", hexc), "prints": k["prints"],
         "viewsFromCatalog": views, "reconstructed": [v for v in ("front", "back", "side") if v not in views],
         "variantGroup": k["variantGroup"]}
    if k.get("trims"): p["trims"] = k["trims"]
    products.append(p); swatches.append((pic["file"], p["colorHex"], k["slide"], name))
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(products, open(a.out, "w"), ensure_ascii=False, indent=1)
print(f"{len(products)} Produkte -> {a.out}")
if not os.path.exists(a.csv):
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["id", "folie", "name", "artikelnummer", "preis_eur", "groessen"])
        for p in products: w.writerow([p["id"], p["slide"], p["name"], p["articleNo"] or "", "", ""])
    print("CSV-Vorlage angelegt:", a.csv)
if a.bogen:
    T = 150; cols = 11; rows = (len(swatches) + cols - 1) // cols
    sh = Image.new("RGB", (cols * T, rows * (T + 40)), (235, 235, 235)); d = ImageDraw.Draw(sh)
    for i, (f, hx, sl, nm) in enumerate(swatches):
        im = Image.open(os.path.join(a.katdir, "img", f)).convert("RGB"); im.thumbnail((T - 6, T - 40))
        x, y = (i % cols) * T, (i // cols) * (T + 40)
        sh.paste(im, (x + 3, y + 3)); d.rectangle([x + 3, y + T - 32, x + T - 3, y + T + 4], fill=hx)
        d.text((x + 4, y + T + 6), f"F{sl} {hx}", fill=(0, 0, 0)); d.text((x + 4, y + T + 20), (nm or "")[:22], fill=(0, 0, 0))
    sh.save(a.bogen, quality=85); print("Farbbogen:", a.bogen)

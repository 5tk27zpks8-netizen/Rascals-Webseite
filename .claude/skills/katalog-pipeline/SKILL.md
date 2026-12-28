---
name: katalog-pipeline
description: PowerPoint-Katalog der Rascals auswerten - Originalbilder exportieren, Motive freistellen, products.json und preise-und-groessen.csv erzeugen und per Zod prüfen. Verwenden bei neuen oder geänderten Katalogfolien im Projekt teamshop-3d.
---

# Katalog-Pipeline

Python 3 mit `python-pptx`, Pillow, numpy. Optional rembg (`/opt/tools/rembgenv/bin/python`). Die PPTX nie verändern.

1. `python3 scripts/extract.py katalog/Rascals-Teamwear.pptx OUT` – exportiert die **Originalbilder** (nicht die Folien) als `OUT/img/sNN_K.ext` und schreibt `OUT/slides.json` (Texte, Bildgröße, Alpha, Zuschnitt, Lage).
2. `python3 scripts/contact.py OUT --slides 1-24 --tile 300 --cols 6` – Kontaktbogen zum Ansehen.
3. `python3 scripts/motive.py teamshop-3d/scripts/katalog/motive.json OUT teamshop-3d/assets-src/fonts teamshop-3d/public/motive` – Motive als PNG: Originalbild, `freistellen: "schwarz"` (Luminanz), `freistellen: true` (rembg), `farbe` (Einfärben), `text` (Graduate/Manrope, optional Bogen).
4. `python3 scripts/build_products.py OUT teamshop-3d/scripts/katalog/kuratiert.json teamshop-3d/src/data/products.json teamshop-3d/katalog/preise-und-groessen.csv` – Name/Art.-Nr. aus Folientext (mit Tippfehler-Korrekturen), Stofffarbe aus dem Bild (`probe`/`colorHex` in kuratiert.json überschreibt), `reconstructed` aus den Ansichten. Die CSV wird nur angelegt, wenn sie fehlt.
5. `cd teamshop-3d && npx tsx scripts/validate-products.ts` – Zod-Prüfung (55 Produkte, eindeutige IDs/Folien).

Regeln: Bild vor Text. Keine Preise, Größen, Materialien oder Motive erfinden. Lücken in `docs/KATALOG-LUECKEN.md`.

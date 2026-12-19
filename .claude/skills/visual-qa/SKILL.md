---
name: visual-qa
description: Visuelle Abnahme für teamshop-3d - Playwright-Aufnahmen, 8-Winkel-Bögen je Produkt neben dem Katalogbild, Modulvergleich mit Referenzframes, fps- und Konsolenmessung. Verwenden vor jeder Bewertung durch qa-kritiker.
---

# Visual-QA

Voraussetzung: Dev-Server (`cd teamshop-3d && npx vite --port 5173`) oder Vorschau (`npm run preview`). Playwright wird aus dem Projekt geladen.

- **8 Winkel:** `node scripts/capture_turntable.mjs URL OUTDIR id ...` öffnet `qa.html?id=…`, wartet auf `window.__qaReady`, dreht per `window.__qaAngle(deg)` in 45°-Schritten und speichert `w000.png … w315.png` sowie `konsole.json`.
- **Bogen:** `python3 scripts/sheet.py FRAMEDIR KATALOGBILD OUT.png "Titel"`; alles in einem Schritt: `bash scripts/model_sheets.sh URL KATALOGEXPORT id ...` → `docs/modelle/<id>.png`.
- **Modulvergleich:** `python3 scripts/compare.py docs/vergleich/<modul>.png "Titel" --ref <Referenzframes> --ist <eigene Frames>` (Aufnahme 1440×900 und 390×844).
- **fps/Konsole:** `node scripts/fps.mjs URL [sek] [breite] [höhe] [--gpu]` gibt fps, 95-%-Bildzeit und Konsolenfehler als JSON aus. Ohne `--gpu` misst es im Software-Renderer (Untergrenze).

Bewertung danach durch den Agenten **qa-kritiker** (1–10; Module: Ablauf, Timing, Bildaufbau, Echtheit der Kleidung, Flüssigkeit).

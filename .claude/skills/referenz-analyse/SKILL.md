---
name: referenz-analyse
description: Referenzvideos (Bildschirmaufnahmen/Reels) vermessen. Verwenden, wenn Frames aus einem Video gezogen, Kontaktbögen gebaut oder Übergänge (Start, Ende, Dauer) gemessen werden sollen, z. B. für docs/MOTION-SPEC.md im Projekt teamshop-3d.
---

# Referenz-Analyse

Werkzeuge: `ffmpeg`, `ffprobe`, Python 3 mit Pillow. Originalvideos nie verändern, Ausgaben nur in einen eigenen Ordner.

## Schritte
1. **Kennwerte:** `scripts/probe.sh VIDEO` gibt Größe, fps, Bildzahl und Dauer aus.
2. **Übersicht:** `scripts/overview.sh VIDEO OUTDIR [fps=2]` zieht den Laptop-Bildschirm (Standard: y 700–1780 bei 1180×2556, wird bei anderer Auflösung mitskaliert) und legt Kontaktbögen `overview_XX.jpg` mit Zeitstempel je Kachel an.
3. **Bewegung messen:** `python3 scripts/motion.py VIDEO OUT.csv [--fps 60]` berechnet je Bild die mittlere Pixeländerung im Bildschirmbereich und gibt erkannte Bewegungsabschnitte (Start, Ende, Dauer, Spitzenwert) aus. Ruhige Abschnitte trennen die Übergänge.
4. **Übergang im Detail:** `scripts/sheet.sh VIDEO START DAUER OUT.jpg [fps=50] [spalten=5]` baut einen Kontaktbogen eines Übergangs mit 50–60 fps.
5. **Bilder wirklich ansehen** (Read-Tool) und Auslöser, Start, Ende, Reihenfolge, Dauer und Easing notieren. Easing aus dem Verlauf der Bewegungsenergie schätzen: früher Spitzenwert = `out`, symmetrisch = `inOut`.

## Hinweise
- Reels sind oft beschleunigt: Reihenfolge und Überlappung aus dem Video, absolute Dauer aus dem Motion-System.
- Schräge Linien, Farbstich und Moiré kommen vom Abfilmen und werden nicht nachgebaut.

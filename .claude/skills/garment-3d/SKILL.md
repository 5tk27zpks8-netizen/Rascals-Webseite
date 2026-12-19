---
name: garment-3d
description: 3D-Kleidung für den Rascals-Teamshop headless mit Blender (bpy) bauen - Schnittform, Stoff-Fall am Bügel (Cloth-Sim), Stoffdicke, Bündchen/Nähte, Material, Druckzonen, GLB-Export mit meshopt. Verwenden für neue oder verbesserte Grundmodelle und Stoffkarten in teamshop-3d.
---

# Garment-3D

Werkzeuge: `/opt/tools/bpyenv/bin/python` (bpy 5, numpy, scikit-image, scipy), `npx gltf-transform` im Projekt.

## Ablauf je Grundschnitt (`scripts/build_base.py BASE OUTDIR [--lod both] [--preview PNG --color #hex]`)
1. **Schnittform** aus `scripts/bases.py`: SDF-Teile (Rumpf mit Stadion-Querschnitt, Ärmel als geplättete Schläuche, Kapuze, Tasche, Kragenwulst; Caps als Superellipsoid-Krone).
2. **Marching Cubes** (scikit-image) → Netz; Flächen auf Öffnungen (Saum, Ärmel, Hals, Capboden, Verschluss) werden entfernt → offene Hülle.
3. Glätten, auf Budget dezimieren (Detail ≤ 60k, Stange ≤ 12k Dreiecke inkl. Details).
4. **Stoff-Fall:** Blender-Cloth mit am Bügel fixierter Schulterpartie, Schwerkraft und leichter Schrumpfung → Zugfalten; Spitzen werden über das Nachbarmittel geglättet.
5. **Vertexfarbe:** R = Umgebungsverdeckung (aus dem SDF), G = Bündchen/Rippe, B = Naht (Rille im Shader).
6. **UV** als Box-Projektion (1 Einheit = 10 cm) für kachelnde Stoffkarten.
7. **Stoffdicke** (Solidify): Innenseite eigenes Material `innen` (dunkel), Kante außen.
8. **Details:** Kordeln mit Metallspitzen und Ösen, Schirm (parametrisch, Unterseite `unterschirm`), Schweißband, Holzbügel passend zur Schulterlinie, Haken als **eigenes Objekt** (dreht nicht mit).
9. **Zonen** per Raycast → `<base>.json` (Position/Normale in glTF-Koordinaten) für die Motive.

## Alles bauen
`cd teamshop-3d && bash ../.claude/skills/garment-3d/scripts/build_all.sh [base ...]` → `public/modelle/*.glb` (meshopt), `src/data/bases.json`, Budgetprüfung (`collect_bases.py`, Abbruch bei Überschreitung).

## Stoffkarten
`python3 scripts/fabrics.py teamshop-3d/public/stoffe teamshop-3d/src/data/stoffe.json` → je Stoff Normal- und ORM-Karte (R AO, G Rauheit, B Farbschwankung) mit echter Kachelgröße, plus `rippe-n.webp`.

## Laufzeit
Produkt = Grundmodell + Stoff + Farbe + Motive (`src/three/Garment.tsx`, `garmentMaterial.ts`, `motifs.ts`). Druck/Stick/Patch unterscheiden sich in Höhe, Glanz und Rand.

## Abnahme
`bash ../.claude/skills/visual-qa/scripts/model_sheets.sh URL KATALOGEXPORT id ...` → `docs/modelle/<id>.png`, dann qa-kritiker (≥ 8/10).

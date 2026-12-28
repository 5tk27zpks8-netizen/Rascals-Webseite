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

## Unsichtbarer Körper und Stoffsimulation (Oberteile)
- `scripts/koerper.py`: gut gebauter Männertorso (90 kg, 1,90 m) mit Armen bis zum Handgelenk, nur als Kollisionsform.
- `bases.auf_koerper()`: Ärmel entlang der Armachse (höchstens 8° abgespreizt, sonst tieferes Armloch), Rumpf etwas
  größer als der Körper.
- `build_base.drape_koerper()`: Teil aus dem Körper schieben, auf die Schultern absenken, Stoffsimulation (Masse 250 g
  gesamt, `weite` 0,05 als Zugabe für Falten), Kragen/Kapuze fest. Danach wird der Körper gelöscht.
- Detail-LOD schreibt Umrissmasken (`<base>-maske-vorne/hinten.png`) und `projektion` ins Basis-JSON.

## Motive 1:1 aus dem Katalog (`scripts/katalog_textur.py`)
Aufruf aus `teamshop-3d/` mit System-Python (numpy, scipy, Pillow, opencv-python-headless):
`python3 ../.claude/skills/garment-3d/scripts/katalog_textur.py KAT_IMG_DIR [ID ...]`
(KAT_IMG_DIR = Ausgabe von `katalog-pipeline/scripts/extract.py`).
- Freistellen per GrabCut, Vorder- und Rückansicht getrennt, Lücke Arm/Rumpf bleibt Hintergrund.
- Foto auf den Modellumriss dehnen (Ärmelende als Höhenanker), Studiolicht herausrechnen.
- Nur die Motive bleiben (Alpha); Kordeln, Nähte und Etiketten fallen heraus.
- Ausgabe: `public/texturen/<id>-vorne|hinten.webp`, `src/data/texturen.json` (Grundfarbe, Rahmen).
- Laufzeit: `garmentMaterial.ts` färbt den Stoff in der Grundfarbe und legt die Motive vorn/hinten auf; an den
  Flanken blenden sie aus. Produkte mit Katalogtextur bekommen keine zusätzlichen Decals.

## Oberteile 1:1 aus Schnittteilen (bevorzugt)
Siehe `scripts/schnitt/README.md`: gemessene Schnittkanten aus dem Katalogfoto statt TRELLIS, danach Browserprüfung.

## Alles bauen
`cd teamshop-3d && bash ../.claude/skills/garment-3d/scripts/build_all.sh [base ...]` → `public/modelle/*.glb` (meshopt), `src/data/bases.json`, Budgetprüfung (`collect_bases.py`, Abbruch bei Überschreitung).

## Stoffkarten
`python3 scripts/fabrics.py teamshop-3d/public/stoffe teamshop-3d/src/data/stoffe.json` → je Stoff Normal- und ORM-Karte (R AO, G Rauheit, B Farbschwankung) mit echter Kachelgröße, plus `rippe-n.webp`.

## Laufzeit
Produkt = Grundmodell + Stoff + Farbe + Motive (`src/three/Garment.tsx`, `garmentMaterial.ts`, `motifs.ts`). Druck/Stick/Patch unterscheiden sich in Höhe, Glanz und Rand.

## Abnahme
`bash ../.claude/skills/visual-qa/scripts/model_sheets.sh URL KATALOGEXPORT id ...` → `docs/modelle/<id>.png`, dann qa-kritiker (≥ 8/10).

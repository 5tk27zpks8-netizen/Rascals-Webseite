# Teamshop 3D – Hellenstein Rascals

3D-Teamshop für die Teamkleidung der Hellenstein Rascals: Kleiderstange mit drehbaren 3D-Teilen, Detailansicht,
dunkle Bühne mit Scroll-Story (`/story`) und Bestellliste (CSV und Druck). Stand und offene Punkte: [`docs/ABSCHLUSSBERICHT.md`](docs/ABSCHLUSSBERICHT.md).

## Starten

```bash
cd teamshop-3d
npm install
npm run dev          # Entwicklung auf http://localhost:5173
npm run build        # Datenprüfung (Zod) + Typprüfung + Produktionsbuild nach dist/
npm run preview      # Produktionsbuild auf http://localhost:4173
```

## Prüfen

| Befehl | Inhalt |
|---|---|
| `npm run lint` | ESLint ohne Warnungen |
| `npm run typecheck` | TypeScript |
| `npm test` | Unit-Tests (Vitest) |
| `npm run e2e` | Playwright, Desktop 1440×900 und Mobil 390×844 |
| `npm run validate:data` | `src/data/products.json` gegen das Zod-Schema |

## Aufbau

- `src/data/products.json`: alle 55 Katalogprodukte (Schema in `src/data/schema.ts`). Preise und Größen kommen nur
  aus `katalog/preise-und-groessen.csv`. Sind sie dort leer, zeigt der Shop sie nicht an.
- `src/modules/stange`: Module A und B (Kleiderstange, Detail mit Drehen und Farbwechsel).
- `src/modules/buehne`: Modul E (dunkle Bühne: Reihe mit Licht auf dem mittleren Teil, Wechsel per Pfeil,
  Scroll-Story mit Kapiteln aus den Katalogdaten und Schriftzug hinter dem Teil).
- `src/modules/bestellliste`: Bestellliste mit CSV-Export und Druckansicht.
- `src/three`: Stoffmaterial (Shader), Motive als Decals, hängendes Teil mit Schwingen, Studio-Licht.
- `src/motion/tokens.ts`: Zeiten und Kurven aus `docs/MOTION-SPEC.md`.
- `public/modelle`: Grundmodelle als GLB (Detail und Stange). Sie werden mit Blender (bpy, headless) über
  `npm run modelle -- <grundmodell>` gebaut; die Skripte liegen in `../.claude/skills/garment-3d/scripts`.

## Dokumente

- `docs/MOTION-SPEC.md`: Vermessung der 5 Referenzvideos.
- `docs/KATALOG-LUECKEN.md`: fehlende Angaben und Korrekturen im Katalog.
- `docs/modelle/`: Modellbögen (8 Winkel) und `PILOT-ABNAHME.md` mit allen Prüfrunden.
- `docs/ENTSCHEIDUNGEN.md`, `docs/LIZENZEN.md`.

Originaldateien in `katalog/` und `referenz/` werden nie verändert.

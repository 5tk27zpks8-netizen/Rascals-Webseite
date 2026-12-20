# Abschlussbericht (Zwischenstand, 20.12.2026)

**Status: angehalten an der Abbruchbedingung des Auftrags.** Die drei Pilotmodelle erreichen nach den fünf erlaubten
Runden nicht 8 von 10. Bis der Auftraggeber über den weiteren Modellbau entscheidet, werden die übrigen Modelle und
die Module C bis G nicht gebaut. Die Module A und B haben ihre fünf Prüfrunden durchlaufen (Ergebnis unter „Module“).

## Was läuft

- Kleiderstange (Modul A) und Detailansicht (Modul B): Kategorien wechseln, Teil öffnen, rundum drehen, blättern,
  schließen; Rückweg bleibt im Shop, auch nach einem Direktlink.
  Haken sitzen auf der Stange, Hover dreht zur Front, die Reihe wird erst im Flug unscharf, Farbwechsel steigt vom
  Saum auf, Rückflug landet im Profil in einer freigehaltenen Lücke, Teile schwingen nach.
- Bestellliste mit Zähler, Entfernen, CSV-Export und Druckansicht. Größenwahl erscheint, sobald die CSV Größen enthält.
- 21 Grundmodelle als GLB mit getrenntem Bügel und Haken. Für 18 Produkte fehlt noch ein Grundmodell (Hosen, Röhren,
  Kopfbedeckungen, Kleinteile).

Startbefehl: `cd teamshop-3d && npm install && npm run dev` (siehe README).

## Bewertung

### Pilotmodelle (qa-kritiker, Grenze 8)

| Runde | Hoodie (Folie 7) | Oversize-Tee (Folie 16) | Cap gebogen (Folie 39) |
|---|---|---|---|
| K3 | 6,0 | 6,0 | 7,6 |
| K4 | 6,3 | 5,2 | 7,4 |
| K5 (letzte reguläre Runde) | 6,5 | 5,2 | 7,5 |
| K6 (Zusatz) | 6,4 | 6,2 | 7,6 |
| K7 (Zusatz, nur Tee) | – | 6,5 | – |

Ursachen je Runde: `docs/modelle/PILOT-ABNAHME.md`. Gemeinsame Ursache: Schnitt aus Parametern plus Stoffsimulation
auf einem Ersatzkörper mit Bügel. Bügelpunkte heben Kapuze und Schultern an, große Hängefalten entstehen kaum.

### Module

| Modul | Stand | Vergleichsbild |
|---|---|---|
| A Kleiderstange | gebaut, E2E-getestet, 5 Prüfrunden | `docs/vergleich/A.png` |
| B Detail | gebaut, E2E-getestet, 5 Prüfrunden | `docs/vergleich/B.png` |
| C Komplettlooks | nicht gebaut | – |
| D Accessoire-Rad | nicht gebaut | – |
| E Dunkle Bühne | nicht gebaut | – |
| F Begehbarer Store | nicht gebaut | – |
| G Kabine | nicht gebaut | – |

Noten von qa-kritiker je Runde (Ablauf / Timing / Bildaufbau / Echtheit / Flüssigkeit, Grenze 8):

| Runde | A Kleiderstange | B Detail |
|---|---|---|
| 1 | 7 / 7 / 6 / 5 / 6 | 6 / 7 / 6 / 5 / 6 |
| 2 | 7 / 7 / 6 / 6 / 6 | 6 / 7 / 7 / 6 / 6 |
| 3 | 8 / 7 / 7 / 6 / 7 | 6 / 6 / 7 / 5 / 6 |
| 4 | 8 / 8 / 8 / 6 / 7 | 7 / 6 / 7 / 5 / 6 |
| 5 | **8 / 7 / 7 / 6 / 7** | **8 / 8 / 7 / 6 / 7** |

Was nach Runde 5 unter 8 bleibt, mit Ursache und Stand:

| Wert | Note | Ursache | Stand |
|---|---|---|---|
| A Timing | 7 | Lücke beim Rückflug schloss sich erst nach der Landung (Start bei 70 % des Flugs) | nach Runde 5 auf 42 % vorgezogen, nicht neu bewertet |
| A Bildaufbau | 7 | kleine weiße Schilder an den Haken fehlen; Fortschrittslinie fehlt am Desktop, weil alle 9 Teile ins Bild passen | Schilder offen (Inhalt nur Kurzname/Art.-Nr., keine Preise) |
| A Echtheit | 6 | Modellgeometrie: Rumpf zu tief, Ärmel mit dem Rumpf verschmolzen, Saumspitzen im Profil | gehört zur Modellabnahme (Pilotmängel, Punkt 2 unten) |
| A Flüssigkeit | 7 | Bildrate unter Software-Rendering nicht messbar; späte Lücke (s. Timing) | Lücke behoben, fps auf GPU offen |
| B Bildaufbau | 7 | Teil überlappte das Laufband; Handy-Karte ließ das Band durchscheinen | nach Runde 5 behoben (Band rückt im Detail unter das Teil, Karte deckend), nicht neu bewertet |
| B Echtheit | 6 | Modellgeometrie und Material: aufgeblähte Ärmel, Melange zu fleckig | gehört zur Modellabnahme |
| B Flüssigkeit | 7 | Bildrate nicht messbar (SwiftShader) | fps auf GPU offen |

Nach Runde 5 zusätzlich behoben: Haken der übrigen Teile blieben in der Detailansicht scharf, weil sie nach dem
Ebenenwechsel nachgeladen wurden (Ebene wird jetzt beim Laden des Hakens neu gesetzt).

## Prüfergebnisse (20.12.2026, zuletzt nach Modulrunde 5)

| Prüfung | Ergebnis |
|---|---|
| Lint (`eslint --max-warnings 0`) | Exit 0 |
| Typecheck (`tsc --noEmit`) | Exit 0 |
| Unit-Tests (Vitest) | 21 bestanden, Exit 0 |
| E2E (Playwright, Desktop und Mobil) | 8 bestanden, Exit 0 |
| Build (`vite build`) | Exit 0 |
| Datenprüfung (Zod) | 55 Produkte, Exit 0 |
| Browserkonsole (Produktionsbuild, Stange und Detail, Desktop und Mobil) | 0 Fehler |
| Suche in `src/` nach TODO, FIXME, Platzhaltern, Beispielprodukten | keine Treffer |

Gemessene Bildrate (Produktionsbuild, 5 s, `visual-qa/scripts/fps.mjs`):

| Seite | 1440×900 | 390×844 |
|---|---|---|
| Kleiderstange `/` | 1,6 fps | 6,2 fps |
| Detail `/produkt/hoodie-navy-college` | 0,7 fps | 2,1 fps |

Diese Werte stammen aus Software-Rendering (SwiftShader) im Container ohne Grafikkarte. Sie sagen nichts über echte
Geräte aus; das Ziel von 60 fps ist damit **nicht belegt** und muss auf einem Gerät mit GPU gemessen werden.

## Lücken im Katalog

Ausführlich in `docs/KATALOG-LUECKEN.md`. Kurz: Für alle 55 Produkte fehlen Preise und Größen
(`katalog/preise-und-groessen.csv` ist leer), viele Artikelnummern fehlen, Folie 23/24 haben dieselbe Nummer,
die Drucktechnik ist nur aus dem Bild abgelesen.

## Rekonstruierte Ansichten

54 von 55 Produkten haben mindestens eine Seite, die der Katalog nicht zeigt (Feld `reconstructed` in
`src/data/products.json`). Diese Seiten bleiben schlicht in Stofffarbe; die Seitenansicht folgt aus dem 3D-Modell.

## Offene Punkte nach Priorität

1. **Entscheidung Modellbau.** Ein Lupa-Testmodell des Hoodies ist erzeugt (100 Credits), der Download braucht
   einen bezahlten Lupa-Tarif. Alternative: eigener Weg mit neuem Schnitt ohne Bügeldruck auf Kapuze und Schultern.
2. Pilotmängel: Hoodie-Kapuze zu hoch, Bündchen stehen ab, Profil zu tief; Tee-Schulter zu flach mit Höckern,
   Armloch 5 cm zu hoch, Waschkanten zu weich, keine Doppelsteppung; Cap mit Stufen hinten und ohne Riemenende.
3. Grundmodelle für 18 Produkte, danach Bögen und Abnahme aller 55 Produkte.
4. Module C bis G samt `docs/vergleich/<modul>.png`; F zuletzt.
5. Bildrate auf einem Gerät mit GPU messen, Ladegröße unter 4 MB und LCP unter 2,5 s belegen.
6. Preise und Größen in die CSV eintragen (nur durch den Verein).
7. Blender-Animation (Schwingen, Hängen, Drehen als Morph-Animation im GLB) ist freigegeben, aber noch nicht
   begonnen.

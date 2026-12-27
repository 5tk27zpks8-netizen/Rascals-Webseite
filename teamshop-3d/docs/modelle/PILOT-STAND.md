# Pilotmodelle: Stand nach den Prüfrunden

Die Noten stammen vom Prüfer qa-kritiker. Er bewertet jedes Modell gegen das Katalogfoto auf einer Skala von 1 bis 10. Ziel ist mindestens 8. Die Vorgabe waren höchstens 5 Runden je Pilot; der Auftraggeber hat danach entschieden, nur 8 oder besser anzunehmen, ein Produkt nach dem anderen.

| Pilot | Folie | Runden | Gesamt | Form | Stoff | Druck/Logo | Rückseite | Details | Echt |
|---|---|---|---|---|---|---|---|---|---|
| Hoodie Navy (Rascals-Schriftzug) | 7 | 18 | **8** | 8 | 7 | 8 | 8 | 7 | 8 |
| Oversize washed | 16 | 17 | **8,3** | 8,4 | 8,3 | 9 | 8,8 | 7,6 | 8 |
| Cap gebogen mit Helmlogo, Metallschnalle | 39 | 8 | **8** | 8 | 8 | 8 | 8 | 8 | 8 |
| Cap gebogen mit Helmlogo, ohne Verschluss | 39 | 8 | **8** | 8 | 8 | 8 | 8 | 8 | 8 |

Bögen: `trellis/*-vergleich.jpg` (Katalogfoto neben dem Modell) und `trellis/*-8-winkel.jpg`.

Modelle: `assets-src/trellis/` (volle Qualität, `*.trellis.glb` = Ausgangsnetz, `*.web.glb` = verkleinert für den Shop).

## Hoodie: 8/10 erreicht (Runde 18)

Kapuze, Bund, Bündchen, Tasche und Rumpf-Vorderseite sind saubere, am Katalogfoto gemessene Flächen. Licht und Farbton kommen aus dem Foto.

Offen für eine höhere Note:
- Ärmel in den Schrägansichten (45° und 315°) noch leicht wolkig.
- Schulternaht seitlich kurz unterbrochen, Armlochnaht unten etwas schwach.
- Umgeschlagene Kapuzenkante vorn dunkler als im Foto.

Der Markenaufnäher in der Kapuze fehlt absichtlich.

## Oversize washed: 8,3/10 erreicht (Runde 17)

Neu aufgebaut ohne TRELLIS: Vorderteil, Rückenteil und Ärmel sind Schnittteile, deren Kanten im Katalogfoto gemessen wurden. Jeder Punkt des Netzes kennt seine Stelle im Foto, dadurch sitzen Waschung und Nähte genau. Skripte: `.claude/skills/garment-3d/scripts/schnitt/`.

Verlauf: Runde 14 = 7, Runde 15 = 7,5, Runde 16 = 8,2, Runde 17 = 8,3.

Offen für eine höhere Note:
- Dunkle Striche an der inneren Ärmelecke, beim Heranzoomen in den Schrägansichten sichtbar.
- Ärmelnaht oben auf der Schulter rund 40 Pixel unterbrochen (Seitenansichten).
- Rumpf in der reinen Seitenansicht etwas flach.
- Ärmelaußenkante mit leichten Knicken.

Der Markenaufnäher im Kragen fehlt absichtlich.

## Prüfung im Browser

Alle drei Modelle liefen in einer drehbaren WebGL-Ansicht (three.js, Chromium, Software-Rendering). Dabei fielen an der Cap zwei Exportfehler auf, die im Blender-Bild nicht zu sehen waren: grauer Schimmer und verschmierter Logorand. Beide sind mit `schnitt/glb_browserfest.py` behoben. Eine Bildrate auf echter Grafikhardware ist noch nicht gemessen.

## Stand nach Runde 5 (Verlauf)

Beide Netze kommen aus TRELLIS (Bild zu 3D). Textur, Licht und Material ließen sich bis auf Katalogniveau bringen:

| Messung (Grau-Mittelwert / Streuung) | Modell | Katalog |
|---|---|---|
| Oversize, Bauch | 26,8 / 6,8 | 27,1 / 6,4 |
| Oversize, Rücken | 24,9 / 6,1 | 26,0 / 7,0 |

Was unter 8 bleibt, steckt in der erzeugten Geometrie.

**Oversize washed**
- Die Ärmel stehen fast waagerecht ab und enden in einem gerollten Wulst statt eines flachen Saums.
- Der Rückensaum biegt an den Ecken hoch.
- Der Rundhals steht als senkrechter Ring.

**Hoodie**
- Die Kapuzenunterkante läuft als V statt als flaches U.
- Die Taschennaht ist zu schwach.

Ein glatterer Netzbau aus Schnittteilen oder eine neue TRELLIS-Erzeugung ist nötig. Die freie Rechenzeit für TRELLIS war bis etwa 2026-12-27 13:00 UTC aufgebraucht.

## Cap

Die Cap ist parametrisch gebaut, weil das Katalogfoto für TRELLIS zu klein ist:
- 6-Panel-Krone
- gebogener Schirm
- gestickter Aufnäher aus dem Vereinsmotiv
- Ösen und Schweißband

Zwei Varianten nach Auskunft des Auftraggebers: mit Metallschnalle und hinten geschlossen.

Reine Browser-Ansicht in Runde 8: Schnalle 8 (knapp), ohne Verschluss 8.

Nach Runde 8 noch behoben und mit Kantenglättung nachgesehen, nicht neu benotet:
- helle Punkte an der Riemenschlaufe (der verdeckte Metallsteg blitzte durch)
- graues Schweißband

Offen für eine höhere Note: kleine Kerbe im weißen Logorand unten, sehr glatte Krone, Logo im Katalogwinkel etwas zu weit links.

Annahmen: Silberfarbe, Riemen und Form der Schnalle. Im Katalog ist die Rückseite nicht zu sehen.

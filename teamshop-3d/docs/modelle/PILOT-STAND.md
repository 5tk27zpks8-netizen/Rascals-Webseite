# Pilotmodelle: Stand nach den Prüfrunden

Die Noten stammen vom Prüfer qa-kritiker. Er bewertet jedes Modell gegen das Katalogfoto auf einer Skala von 1 bis 10. Vorgabe: höchstens 5 Runden je Pilot, Ziel ist mindestens 8.

| Pilot | Folie | Runden | Gesamt | Form | Stoff | Druck/Logo | Rückseite | Details | Echt |
|---|---|---|---|---|---|---|---|---|---|
| Hoodie Navy (Rascals-Schriftzug) | 7 | 5 | **7** | 7 | 8 | 9 | 7 | 7 | 7 |
| Oversize washed | 16 | 5 | **7** | 7 | 8 | 8 | 8 | 7 | 7 |
| Cap gebogen mit Helmlogo | 39 | 3 | **8** | 7 | 8 | 8 | 8 | 8 | 7 |

Bögen: `trellis/*-vergleich.jpg` (Katalogfoto neben dem Modell) und `trellis/*-8-winkel.jpg`.

## Warum Hoodie und Oversize-Shirt bei 7 bleiben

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

Offen für eine 10:
- Das Rot hat noch leicht zu viel Blau.
- Die Hinterkante unten ist zu steil.
- Die Panelwölbung ist kaum zu sehen.
- Der Verschluss ist eine Katalogslücke.

# Lücken und Korrekturen im Katalog

Quelle: `katalog/Rascals-Teamwear.pptx` (64 Folien: 55 Produkte, 9 Motivfolien). Grundsatz: **Das Bild hat Vorrang vor dem Text.** Nichts wurde erfunden; Unklares steht hier.

## Fehlende Angaben (alle 55 Produkte)
- **Preise:** keine. Ausfüllen in `katalog/preise-und-groessen.csv` (Spalte `preis_eur`, z. B. `49,90`). Ohne Preis zeigt der Shop keinen Preis und keine Summe.
- **Größen:** keine. Spalte `groessen`, durch `|` getrennt (z. B. `S|M|L|XL`). Ohne Größen entfällt die Größenwahl.
- **Artikelnummern fehlen** auf den Folien 6, 8, 9, 14, 21, 22, 25, 26, 29, 32, 34–45, 52–63.

## Text korrigiert (Bild ≠ Untertitel)
| Folie | Untertitel im Katalog | Tatsächlich im Bild | Verwendet |
|---|---|---|---|
| 7 | „Navy mit vertikalem Rückenprint“ | großer rot-weißer RASCALS-Schriftzug vorn, Helmlogo hinten oben | Bild |
| 9 | „Navy mit vertikalem Rückenprint“ | grauer Sweater, Hellenstein-Rascals + Helmlogo vorn, Rücken leer | Bild |
| 10 | „Navy mit vertikalem Rückenprint“, „Zip-Pulover“ | Helmlogo links, kleiner Schriftzug im Nacken; Schreibweise „Zip-Pullover“ | Bild, Name korrigiert |
| 16 | „Schwarz mit Ton-in-Ton-Schriftzug“ | weißer Schriftzug vorn, RASCALS + farbiges Helmlogo hinten | Bild |
| 27 | „Schwarz mit blauem Schriftzug“ | Schriftzug ist weiß; kleines Bild oben rechts zeigt Rücken mit RASCALS und Helmlogo | Bild |
| 46 | „Sweater Oversice“ | Schreibweise „Oversize“; Wunsch „sandfarbene Schrift“ umgesetzt mit Motiv Folie 47 | korrigiert |
| 53 | „T-SHIRT“ | — | „T-Shirt“ |

## Unklarheiten, bitte prüfen
- **Folie 23 und 24** haben dieselbe Artikelnummer `20.P032` (Ballertubes und Arm Sleeve). Eine davon ist vermutlich falsch.
- **Folie 4 und 5** zeigen denselben Bildbogen. Der große schwarze Fischerhut oben auf dem Bogen ist **kein** Katalogprodukt und wird nicht angeboten.
- **Folie 45** „B&C Langarmshirt“: Der Bildkopf des Lieferantenfotos lautet „KING Crew Neck Sweat“ – möglicherweise ein Sweatshirt statt Langarmshirt. Gebaut als Langarm (Briefing 5.2).
- **Folie 43/44** Bildköpfe „Fluffy Zip Hoody“/„Fluffy Hoody“: Innenseite vermutlich angeraut; als Sweat gebaut.
- **Folie 24** Arm Sleeve: Foto stark abgeschattet (gemessen #c0bfba); laut Text weiß, verwendet `#e9e9eb` wie Folie 26.
- **Folie 31** Bomberjacke: kleine Zusatzzeile unter dem Rückenmotiv nicht lesbar – weggelassen.
- **Folie 57** „Mesh Shorts“ laut Bildkopf: als Jersey-Shorts mit Mesh-Struktur gebaut.
- **Folie 60** Badeschlappen: Material nicht angegeben, als Gummi/EVA gebaut.
- **Folie 39** Cap gebogen: Das Katalogfoto ist nur 161 px groß und zeigt die Rückseite nicht. Gebaut sind zwei Modelle: hinten geschlossen (`cap-gebogen-helm`) und mit Metallschnalle (`cap-gebogen-helm-schnalle`). Die Lüftungsösen sind nicht zu erkennen und wurden als übliche Bauweise ergänzt. **Auskunft (26.12.2026): Es gibt jede Cap in zwei Varianten, mit und ohne Verschluss hinten.** **Verschlussart (27.12.2026): Metallschnalle.** Silberfarbenes Metall, Stoffriemen und Form der Schnalle sind Annahmen nach üblicher Bauweise.
- **Folie 16** Oversize washed: Der Untertitel sagt „Ton-in-Ton“, die Fotos zeigen Weiß mit farbigem Helmlogo. Gebaut ist nach den Fotos. **Bestätigt (26.12.2026): nach den Fotos.**
- **Drucktechnik** (Druck/Stick/Patch) steht nirgends im Katalog. Sie wurde aus dem Bild abgelesen (erhaben = Stick, Aufnäher = Patch, sonst Druck). Bitte bestätigen.
- **Motivbreiten** (`widthCm`) sind aus dem Bild abgeschätzt (Bezug: Brustbreite ≈ 55 cm bzw. Capfront ≈ 13 cm).

## Schriftzüge ohne eigene Druckvorlage
Einfache Schriftzüge (RASCALS, HELLENSTEIN, coach, 87) haben im Katalog keine eigene PNG-Vorlage. Sie wurden mit der freien College-Schrift **Graduate** (SIL OFL) gesetzt, in der Farbe aus dem Katalogbild. Es wurden **keine Bildmotive** nachgezeichnet; alle Logos/Illustrationen stammen aus den Motivfolien 11, 13, 33, 41, 42, 47–51 und 64.

## Rekonstruierte Ansichten
Zeigt der Katalog eine Seite nicht, bleibt sie schlicht in Stofffarbe (Feld `reconstructed` in `src/data/products.json`). Die Seitenansicht folgt immer aus dem 3D-Modell. Folie 63 zeigt nur den Rücken: Front schlicht.

## Personen
Folien 20, 27, 57 und 62 zeigen Menschen. Nur die Kleidung dient als Vorlage, es werden keine Personen gezeigt oder erzeugt.

## Caps mit flachem Schirm (Folien 37 und 38)

- Das Katalogfoto zeigt das Flexfit-Zeichen, die Rückseite fehlt. Gebaut wird ohne Verschluss. Ob es auch eine Fassung mit Metallschnalle geben soll, ist offen.
- Im Foto sitzt das Logo leicht seitlich, im Modell mittig wie bei den anderen Caps.

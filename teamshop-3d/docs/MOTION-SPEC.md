# Motion-Spezifikation

Quelle: die 5 Bildschirmaufnahmen in `referenz/` (Instagram-Reels, abgefilmter Laptop, 1180×2556 bzw. 592×1280, 59,94 fps).
Messung mit dem Skill `referenz-analyse`: Übersicht mit 2 fps (`overview.sh`), Bewegungsenergie je Bild (`motion.py`, 30 fps, Schwelle 3), jeder Übergang als Kontaktbogen mit 30 fps (`sheet.sh`). Alle Bögen wurden angesehen.

**Lesart der Zeiten:** „Video“ ist die gemessene Zeit im Reel. Die Reels sind deutlich beschleunigt (Drehungen um 90° dauern dort 2–3 Bilder). Übernommen werden **Reihenfolge, Überlappung und Verlaufsform**; die **Zieldauer** kommt aus dem Motion-System (Briefing Abschnitt 6) und steht in `src/motion/tokens.ts`.
**Nicht übernommen:** Logos, Markennamen, Texte, Aufdrucke und Produktbilder aus den Videos; schräge Linien, Farbstich und Moiré vom Abfilmen.

Easing-Schätzung aus dem Energieverlauf: Spitze früh (rel. < 0,3) → `out`, mittig (0,4–0,6) → `inOut`, spät → `in`.

---

## Video 00-13-50 → Modul A + B (Kleiderstange, Detail mit Drehen)

**Bildaufbau:** Heller, fast weißer Raum mit leichtem Verlauf. Dünne Stange über die volle Breite, knapp unter dem oberen Drittel. 10–11 Teile dicht nebeneinander, **alle im Profil** (schmale Silhouette, Ärmel hängen nach vorn). Am Haken je ein kleines weißes Schild. Kleine Navigation oben mittig, darunter eine Zeile Kategorie-Umschalter. Unten mittig eine dünne Fortschrittslinie. Sehr viel Weißraum unter der Stange.

| # | Auslöser | Video Start–Ende | Ablauf | Verlauf | Ziel (Token) |
|---|---|---|---|---|---|
| 1 | Maus über Teil | 1,40–1,90 (Bogen `hover`) | Teil dreht um die senkrechte Achse vom Profil zur Front, während der Drehung kurz breit/unscharf; die direkten Nachbarn rücken je etwa eine halbe Teilbreite zur Seite. | Spitze bei 0,67 → schnelles Ende, weich auslaufend | `hoverTurn` 0,45 s `power3.out`, `neighbourShift` 0,5 s `power3.out` |
| 2 | Maus wandert weiter | 2,17–4,27 | Welle: das verlassene Teil dreht zurück ins Profil, gleichzeitig dreht das nächste zur Front. Überlappung etwa die halbe Drehdauer. | je Drehung wie #1 | wie #1, Rückdrehung gleich lang |
| 3 | Klick | 4,00–4,80 (`flug`) | Klick bei ≈ 4,53. **Dasselbe** Teil hebt ab und fliegt nach vorne-links, wächst auf ≈ 70 % der Höhe (0,56–0,70). Gleichzeitig werden die übrigen Teile blass und unscharf und verschwinden fast (0,60–0,67). Ab ≈ 0,66 (≈ 65 % des Flugs) blenden rechts Name, Preis, Front/Back-Umschalter, Größen und Button gestaffelt ein. | Flug symmetrisch (Spitze 0,59) | `flight` 0,75 s `expo.inOut`; `dimOthers` 0,4 s `power2.out`; `infoIn` 0,35 s ab 65 %, Versatz 0,05 s |
| 4 | Klick „Back“ / Ziehen | 5,30–5,50 (`drehen`) | Drehung Front → Rücken um 180°, über die Kante (bei 90° nur ein Streifen sichtbar). **Haken bleibt stehen**, nur der Körper dreht. Rücken ohne Motiv. | symmetrisch | Ziehen direkt, Loslassen mit Trägheit und Einrasten auf 0°/180° |
| 5 | Klick „Front“ | 5,87–6,10 | Rücken → Front, wie #4. | symmetrisch | wie #4 |
| 6 | Schließen | 6,55–7,23 (`zurueck`) | Flug rückwärts: Teil schrumpft und gleitet zur alten Position, die Stange blendet scharf wieder ein, Info blendet aus. Ende im Profil. | Spitze früh | `flight` rückwärts |
| 7 | Ziehen/Scroll | 7,97–9,40 | Die Stange verschiebt sich seitlich mit Trägheit; Teile schwingen leicht nach. | Spitze 0,1 → `out` | Trägheit, max. 4° Pendel |

## Video 00-08-47 → Modul A + B (Stange an der Wand, Farbwechsel über Etiketten)

**Bildaufbau:** Hellblaue Wand mit weichem Verlauf, Metallstange mit Endkappen, 9 Teile **schräg/im Profil** an Bügeln, darunter ein grünes Laufband über die volle Breite (bei uns: Rascals-Rot). Klein der Produktname unter der Stange und ein kleiner Button.

| # | Auslöser | Video | Ablauf | Verlauf | Ziel |
|---|---|---|---|---|---|
| 1 | Hover | 0,03–0,70 | Teil dreht zur Front, Name erscheint unter der Stange. | Spitze 0,14–0,88 | `hoverTurn` |
| 2 | Klick | 1,40–2,10 (`flug`) | Teil fliegt in die Mitte und wird groß. Die übrigen Teile bleiben als **unscharfe, blasse Schatten** (≈ 20 % Deckkraft) an ihrer Stelle hinten. Rechts neben dem Teil hängen die **Farbvarianten als Stoffetiketten an Fäden in versetzter Höhe**. Darunter Name, Umschalter Front/Back, Link. | symmetrisch | `flight`, `dimOthers` (Ziel 0,2 Deckkraft + Unschärfe) |
| 3 | Klick auf Etikett | 2,40–3,60 (`farbe`) | Klick bei ≈ 2,85. Die neue Farbe **steigt von unten nach oben durch den Stoff** (0,50–0,70 im Bogen): wellige Kante, einzelne vorauslaufende Farbfinger, schmaler heller Saum an der Kante. Das Motiv wechselt erst, wenn die Kante es erreicht. Etiketten pendeln leicht nach. | gleichmäßig, Anfang/Ende weich | `variant` 0,8 s `power2.inOut` |
| 4 | Pfeil/Scroll | 4,30–4,90 (`weiter`) | Das alte Teil dreht zur Kante (0,10–0,17), gleitet/blendet nach links aus, die unscharfe Stange zieht vorbei, das neue Teil kommt von rechts (0,27–0,40) und dreht zur Front. Etiketten wechseln mit. | `inOut` | `detailSwap`: Drehung 0,45 s + Gleiten 0,7 s `power3.inOut` |
| 5 | Schließen | 5,80–6,90 (`zurueck`) | Teil schrumpft zurück an die Stange, die Stange wird wieder scharf, Laufband bleibt. | Spitze früh | `flight` rückwärts |
| 6 | Hover-Welle | 6,97–10,67 | Weitere Teile drehen nacheinander zur Front und zurück. | wie #1 | `hoverTurn` |

## Video 00-15-27 → Modul C + D (Komplettlooks, diagonales Produktrad)

**Bildaufbau C:** Weißes Studio, 4–5 Looks auf einem flachen Bogen; der mittlere ist groß und scharf, nach außen kleiner, unschärfer, blasser; weiche Bodenschatten. Links oben große Überschrift, rechts eine Spalte „In diesem Look“ mit 3 Teilen, darunter Button. Unten eine segmentierte Zeitleiste, das aktive Segment ist lang und trägt den Namen. Runder Cursor „Ansehen“ folgt dem Zeiger verzögert.

| # | Auslöser | Video | Ablauf | Verlauf | Ziel |
|---|---|---|---|---|---|
| 1 | Ziehen/Pfeil/Autoplay | 0,87–1,47 (`rad`) | Der Bogen dreht um eine Position: Looks gleiten mit Bewegungsunschärfe seitlich, der neue mittlere wächst und wird scharf. Die Teile rechts wechseln **gestaffelt** (oben zuerst). Das aktive Zeitleisten-Segment wandert und wird lang. | Spitze 0,14–0,43 → `inOut` mit schnellem Start | `carousel` 0,7 s `power3.inOut`, Staffel 0,05 s |
| 2 | Klick auf Look | 1,60–2,20 (`fokus`) | Nachbarn verblassen und verschwinden (0,13–0,17), der Look wächst in die Mitte. Danach erscheinen nummerierte Punkte auf den Teilen nacheinander. | `out` | `focusLook` 0,6 s `power3.out`, Punkte Versatz 0,12 s |
| 3 | Schließen | 2,47–2,80 | Rückweg, Nachbarn blenden wieder ein. | | wie #2 rückwärts |

**Bildaufbau D:** Weiße Fläche, Produkte auf einer **diagonalen Kreisbahn** von unten links nach oben rechts, das aktive groß, die anderen kleiner und gekippt, alle schweben mit Schatten. Links ein sehr großer Produktname. Unten ein geriffeltes Rädchen. Detailzustand: ein Produkt groß links, rechts Name, Größenraster, grauer Button bis eine Größe gewählt ist, unten Miniaturleiste.

| # | Auslöser | Video | Ablauf | Verlauf | Ziel |
|---|---|---|---|---|---|
| 4 | Scroll | 5,60–6,90 (`accessoire`) | Seite scrollt von C nach D; die Produkte treten aus der Bahn ins Bild. | | Lenis-Scroll |
| 5 | Rädchen/Weiter | 7,27–8,37 und 13,47–14,10 (`radwechsel`) | Alle Teile wandern eine Position entlang der Diagonale, das alte aktive wird kleiner und kippt weg, das neue wächst. Der große Titel wechselt per Überblendung. Das Rädchen dreht sichtbar mit. | `inOut` | `carousel` 0,7 s `power3.inOut` |
| 6 | Klick | 8,77–9,00 | Detail: Teil wandert nach links und wird ruhig, Info rechts. | | `flight` |
| 7 | Weiter im Detail | 10,07–12,13 | Das alte Bild wird stark unscharf, das neue kommt aus der Unschärfe, der Titel wird wortweise scharf. | | `blurSwap` 0,4 s `power2.out` |

## Video 00-14-18 → Modul E (dunkle Bühne mit Scroll-Story)

**Bildaufbau:** Fast schwarzer Raum, Licht von hinten, oben ein leuchtender Ring, unten ein runder Sockel. Fünf Objekte hängen in einer leicht gebogenen Reihe, **nur das mittlere ist beleuchtet**, die äußeren sind dunkle Silhouetten mit schmalem Kantenlicht. Unter dem mittleren der Name in zwei Zeilen, darunter eine Verlaufslinie mit Punkt.

| # | Auslöser | Video | Ablauf | Verlauf | Ziel |
|---|---|---|---|---|---|
| 1 | Laden/Scroll | 0,40–1,00 (`buehne`) | Harter Schnitt aus dem Vorabschnitt, dann Reihe in Ruhe; Licht wandert auf das mittlere Objekt. | Spitze bei 0 | `stageIn` 0,6 s `power2.out` |
| 2 | Pfeil/Klick | 1,17–2,70 (4 Wechsel, je ≈ 0,3 s) | Reihe rückt eine Position, das Licht wandert mit, die Raumfarbe blendet zur Farbe des neuen Objekts, der Name schiebt sich zeilenweise aus einer Maske, der Punkt auf der Linie wandert. | `out` (Spitze 0,2–0,3) | `stageSwap` 0,7 s `power3.inOut`, Name je Zeile 0,35 s Versatz 0,06 s |
| 3 | Scroll (gepinnt) | 3,20–4,90 (`scroll`) | Nachbarn gehen nach außen ab, das Objekt kommt näher und kippt, der Raum flutet in der Akzentfarbe. Oben läuft eine Fortschrittslinie. Links erscheint ein Textblock. Alles an die Scrollposition gekoppelt (scrub). | linear an Scroll | ScrollTrigger `scrub: 1` |
| 4 | Scroll weiter | 5,00–7,40 | Kapitel: Objekt dreht weiter, ein Lichtkegel zeigt auf eine Stelle, der Text links wechselt in Streifen (Zeilen schieben sich aus Masken). | scrub | Kapitelgrenzen aus den Videoanteilen: Anflug bis 15 %, Kapitel 15/30/45 %, Schriftzug ab 58 %, Rückweg ab 74 % |
| 5 | Scroll weiter | 7,50–8,70 (`schrift`) | Höhepunkt: riesiger Schriftzug **hinter** dem Objekt, das ihn beim Drehen teilweise verdeckt. | scrub | Text liegt in der 3D-Szene hinter dem Teil |
| 6 | Scroll weiter | 8,60–10,63 | Raum wird wieder dunkel, Objekt dreht zurück, Übergang in den nächsten Abschnitt. | | scrub |

## Video 00-14-58 → Modul F (begehbarer Store, Regalwand, frei drehbare Objekte)

**Befund:** Das Video beginnt **bereits im Laden**. Nacht, Regen, nasser Asphalt und Rolltor sind nicht zu sehen (die ersten 0,5 s zeigen nur eine kurze Kamerabewegung im Innenraum). Außenszene und Rolltor folgen daher allein dem Briefing (Abschnitt 7 F), Dauer aus Abschnitt 6 (`gate` 1,2 s `power2.inOut`, `enterStore` 1,6 s `expo.inOut`).

**Bildaufbau innen:** Warmes Licht, Betonwand mit Spots, mittig ein langer Kleiderständer mit ≈ 10 Teilen, links eine beleuchtete Regalwand, Boden hell, leichte Tiefenunschärfe.

| # | Auslöser | Video | Ablauf | Verlauf | Ziel |
|---|---|---|---|---|---|
| 1 | Start | 0,00–0,50 (`start`) | Kamera schwebt leicht nach vorn, Bild beruhigt sich. | Spitze bei 0 | `enterStore` Endphase |
| 2 | Klick auf Teil | 0,87–1,63 (`greifen`) | Teil löst sich vom Ständer (0,10), **überschlägt sich einmal** in der Luft (0,17–0,27) und hängt groß vor der Kamera. Der Laden wird unscharf. Links und rechts hängen die Varianten daneben, unten laufen Farbpunkte synchron. | Spitze 0,22 → `out` | `pick` 0,9 s `power3.out` |
| 3 | Klick auf Farbpunkt | 1,80–3,17 (5 Wechsel) | Die Reihe der Varianten gleitet eine Position, das neue Teil wird zentral, Farbpunkte synchron. | `out` | `carousel` 0,7 s |
| 4 | Zurückhängen | 3,50–3,80 | Teil fliegt zurück an den Ständer, Laden wird scharf. | | `pick` rückwärts |
| 5 | Ziehen | 6,20–7,70 (`regal`) | Schneller Schwenk nach links mit starker Bewegungsunschärfe zur Regalwand; danach fahren die Böden in zwei Spalten **senkrecht endlos** (Paternoster). | Spitze 0,2 | `panToWall` 1,0 s `power3.inOut`, Paternoster konstant |
| 6 | Klick auf Objekt im Regal | 7,70–9,00 (`schuh`) | Objekt kommt groß nach vorn und **dreht frei in alle Richtungen**, auch mit der Unterseite nach oben; Farbpunkte darunter. | Ziehen direkt, Auslauf | Ziehen mit Trägheit, freie Rotation (Trackball) |
| 7 | Schließen/Zurück | 10,00–14,00 | Objekt zurück ins Regal, Kamera schwenkt zurück zum Ständer. | | `panToWall` rückwärts |

---

## Gemeinsame Regeln (aus allen Videos)
- Übergänge überlappen: Hintergrund dimmt **gleichzeitig** mit dem Flug, Text kommt **nach** ≈ 65 % des Flugs.
- Das gewählte Objekt bleibt dasselbe Objekt (kein Schnitt, kein Neuladen).
- Kleidung hängt nie starr: leichte Nachschwinger nach jeder Bewegung.
- Haken und Bügel drehen in der Detailansicht nicht mit.

# Pilot-Abnahme (Briefing §5, §9 Phase 3)

Prüfer: qa-kritiker, Grundlage: Bögen mit 8 Winkeln neben dem Katalogbild (`docs/modelle/<id>.png`). Bestanden ab 8/10, höchstens 5 Runden.

| Runde | Hoodie (Folie 7) | Oversize-Tee (Folie 16) | Cap gebogen (Folie 39) |
|---|---|---|---|
| 1 | 6 | 5 | 5 |
| 2 | 7 | 6 | 7 |
| 3 | 7 | 7 | 7 |
| 4 | 7,5 | 6 | 7 |
| 5 | 7 | 6,5 | 7,5 |

Ergebnis nach Runde 5: **kein Pilot bestanden.** Nach Briefing §11 wurde angehalten; der Nutzer hat entschieden: anderer Modellbau-Ansatz (Grundschnitte klassisch als Quad-Netz statt SDF/Marching Cubes, siehe ENTSCHEIDUNGEN.md).

## Neuer Ansatz (Quad-Netze)

| Runde | Hoodie (Folie 7) | Oversize-Tee (Folie 16) | Cap gebogen (Folie 39) |
|---|---|---|---|
| Q1 | 6,5 | 7 | 7,5 |
| Q2 | 7 | 7 | 7,5 |
| Q3 | 7,4 | 7,5 | 7,8 |
| Q4 | 7,0 | 6,5 | 7,8 |

Q1: Alte Mängel fast vollständig behoben (Farbe Hoodie, Kapuzenöffnung, Ärmeldeckel, Kragen, Saum, Satin, Schirmwulst, Schirmspitzen, Untersicht). Neu bemängelt: Hoodie-Silhouette (waagerechte, dicke Ärmel, Kapuzenflügel), Tee ohne überschnittene Schulter und pixelige Waschung, Cap zu hell, Schirmstiche zu lang, Schweißband ohne Struktur.

Q2: Behoben sind die Hoodie-Ärmel, die Waschung des Tees, die Cap-Farbe, die Schirmreihen und der Verschlussbogen. Neu bemängelt:
- Hoodie: gezackte Kapuzenecken und Kapuze wie ein Lampenschirm bei 135°, Rumpf zu flach (Tiefe/Breite 0,16), Sweat-Struktur nicht sichtbar, Tasche flach.
- Tee: Puffärmel, Moiré bei 45°, Rückendruck zu stark verwittert, Kragen zu schmal.
- Cap: Stufe an der Kronenunterkante, Stick wirkt wie ein Aufkleber, Treppen in den Schirmnähten, Untersicht ohne Nahtbänder.

Korrekturen vor Q3:
- Hoodie: Kapuze als Schale um einen gedachten Kopf, Rumpf tiefer, Hängefalten als einzelne Grate, abstehende Taschenkante, Baumwollkorn.
- Tee: schräg abfallende, schmalere Ärmel; Jersey-Feinstruktur blendet aus, sobald sie nicht mehr aufgelöst wird.
- Cap: stetige Unterkante (Ursache war ein Klemmfehler auf z ≥ 0 in der hinteren Hälfte), Satinstich quer zur Kontur, vorgefilterte Stiche, Nahtbänder innen.
- Alle: Zonen-Normalen werden aus einer Ebene durch Nachbartreffer bestimmt; vorher waren sie bis 18° schief und schnitten Schriftzüge ab.

Q3: Behoben sind die gezackten Kapuzenecken, die Lampenschirm-Kapuze, der flache Rumpf, die Puffärmel, das Moiré, der zu stark verwitterte Rückendruck, die Stufe an der Cap-Unterkante, die Schirmtreppen und die fehlenden Nahtbänder. Neu bemängelt:
- Hoodie: Kapuze wirkt wie ein Helm (Öffnung nur ein Schlitz, rund 20 % zu schmal, Pilzprofil bei 90°), Sweat-Korn nicht sichtbar, Falten wie Nadelstreifen, Taschenspalt nur eine Haarlinie, Ärmel zu kurz, Saum wellig, Kordeln zu dünn.
- Tee: Rumpf ohne Falten (Helligkeitsstreuung 3,8 statt 8,1), Achsel zu hoch, Waschung ohne Bezug zu Nähten und Kanten, Giebelschulter und kantige Ärmelöffnung bei 90°, Kragen halb so breit wie im Katalog.
- Cap: Logo zu groß (57 % der Kronenbreite), alle Stickflächen mit gleicher Stichrichtung, Schattenstreifen neben dem Nahtband in der Untersicht, Schweißband wie ein Gitter, Schirm zu flach gebogen.

Q4: Neue Vorgabe des Auftraggebers: Oberteile gefüllt wie im Katalogbild des Oversize-Tees (Ghost-Mannequin, Volumen eines Mannes mit 1,90 m und 90 kg, ohne sichtbaren Körper). Umgesetzt sind der runde, tiefe Rumpf, runde Ärmel, die breite Kapuzenöffnung, die Ärmellänge des Hoodies und die Cap-Logogröße. Neu bemängelt:
- Hoodie: Löcher unter den Achseln (Ärmel berührt den Rumpf weiter unten wieder), kaum Falten, Ringfalten am Ärmel, Kapuze hinten zu niedrig mit Lippe, Bügeldraht durch die Kapuze, Sweat-Korn, Rippen-Moiré.
- Tee: keine Hängefalten, Profil wie eine Patrone (Seitenradius zu groß), Kragen zu hell und zu schmal, rund 13 % zu kurz, Nähte wie Paspeln, Waschung zu schwach, Rückendruck zu klein, Brustdruck zu hoch.
- Cap: Schweißband vorne in der Untersicht nicht sichtbar, gleiche Stichrichtung in allen Flächen, Riemenenden scheinen durch, Krone ohne Stoffstruktur, Schattenfleck neben der Kappe.

## Offene Mängel nach Runde 5

Pixelangaben beziehen sich auf die Einzelbilder (700×900) in `.qa-frames/<id>/wXXX.png`.

### Hoodie (7/10)
1. Das Navy ist rund 30 % zu dunkel und wirkt schwarz. Stoffmitte RGB 14–18/18–23/31–39, Katalog 20–26/25–31/44–51.
2. Die Kapuzenöffnung wirkt von vorn wie ein Halsloch. Es fehlen die Kapuzenränder, und die Innenseite ist fast schwarz.
3. Der Rand am Halsloch ist ausgefranst (45° und 90°).
4. Das Rückenlogo ragt im Profil über die Kontur hinaus (90° und 270°).
5. Die Ärmelfalten sind zu regelmäßig, und das Ärmelbündchen ist nicht abgesetzt.

### Oversize-Tee (6,5/10)
1. Die Ärmelöffnung im Profil ist ein geschlossener Deckel mit schwarzem Loch (90° und 270°).
2. An den Ärmelenden sitzen helle Flecken.
3. Unter dem Kragen ist ein heller Zipfel. Die Kragenrippe ist unscharf.
4. Das untere Viertel ist zu hell, mit diagonaler Schraffur. Es fehlen Saumumschlag und Naht.
5. Die Waschstruktur ist zu grob.

### Cap (7,5/10)
1. Die Satinstreifen des Sticks sind zu grob, sie wirken wie ein Barcode oder Wellpappe.
2. Die Schirmreihen sind zu wulstig und wirken wie eine Muschel.
3. Bei 180° ragen die Schirmspitzen noch seitlich heraus.
4. Schweißband und Schirmunterseite sind in den 8 Winkeln nicht zu sehen. Dafür wird eine Untersicht gebraucht.
5. Die Vordernaht scheint unter dem Stick durch.

Behoben seit Runde 4:
- Tee: Löcher unter den Ärmeln, Silhouette.
- Cap: Moiré am Schirm, Sägezahn am Kronenrand.
- Hoodie: Saumbündchen, Kordeln.

# Cap mit gebogenem Schirm (Katalog Folien 37 bis 40)

Parametrisch gebaut, weil das Katalogfoto nur 161 px groß ist (für TRELLIS zu klein) und eine Cap aus genäht-geometrischen Teilen besteht.

- `cap_geo.py`: Krone aus 6 Panels (Superellipsen-Querschnitt, vorn höher), Schirm mit Biegung, die mit dem Abstand zur Krone zunimmt (an den Enden bleibt er angesetzt). Schreibt `cap_geo.npz`.
- `cap_tex.py <motiv.png>`: Twill-Albedo und Normalkarten für Krone (0,15 mm/px, Panelnähte mit Doppelsteppung, Schweißband-Steppung), Schirm (6 Steppreihen) und den gestickten Aufnäher (k-means-Farben, Satinstich-Richtung je Farbfläche).
- `cap_build.py`: Blender-Netze, Solidify, Knopf, Aufnäher als eigenes leicht erhabenes Netz, GLB-Export, 8 Winkel und die Katalogansicht (`CAP_KAT_AZ`), Licht dreht mit der Kamera, weißer Hintergrund bei negativer Belichtung.
- `cap_sheet.py`: Vergleichsbogen und 8-Winkel-Bogen.
- `run_cap.sh`: ganze Kette.

- `cap_schnalle.py`, `cap_schnalle_tex.py`: Variante mit Metallschnalle (Ausschnitt hinten, Einfassung, Stoffriemen als Schlaufe um den Steg, gebürstetes Metall).

Zwei Varianten, gleiche Grundform. Skripte dafür in ein Arbeitsverzeichnis kopieren, je Variante eines:

    CAP_NAME=cap-gebogen-helm bash run_cap.sh
    CAP_VERSCHLUSS=schnalle CAP_NAME=cap-gebogen-helm-schnalle CAP_NAH=1 bash run_cap.sh

Folie 40 (Schriftzug): vorher `. ./folie40.env.sh` laden, sonst gleiche Aufrufe mit `CAP_NAME=cap-gebogen-schriftzug...`.

Danach für das Web:

    python3 ../schnitt/glb_browserfest.py X.glb f.glb
    gltf-transform webp f.glb X.glb --quality 92
    gltf-transform optimize X.glb X.web.glb --compress meshopt --texture-compress webp --texture-size 2560 --simplify false

Folien 37 und 38 (flacher Schirm): `. ./folie37.env.sh` mit `CAP_NAME=cap-flach-helm` oder `. ./folie38.env.sh` mit `CAP_NAME=cap-flach-schriftzug`. Die Maße stammen aus `fit.py`.

Gelernt:
- Neue Kappenform nicht schätzen: `fit.py` passt Form und Kamera an den Umriss im Foto an. Ein einzelnes Foto trennt Breite und Tiefe nicht, deshalb das Kopfoval (Tiefe etwa 1,12 x Breite) vorgeben.
- Schirmkante als eigenes halbrundes Profil bauen. Solidify plus Bevel rundet nicht, weil winzige Flächen an den Schirmenden die Rundung begrenzen.
- Motive sind randgenau beschnitten: vor der Abstandsberechnung für den Stickrand auffüllen, sonst entstehen Kerben.
- Nahtzug (`CAP_NATUR`) nur fein dosieren, große Wellen verbeulen den Umriss. Unruhe lieber über Helligkeit (`CAP_WOLKEN`).
- Stoff und Steppnähte auf ein flach abgewickeltes Schnittteil legen (`flach` in `cap_geo.npz`), nicht auf das Netzraster. Sonst verzerren sich Köper und Stiche.
- Bei fein gerissenen Motiven `CAP_GLATT` setzen: Risse nur als Garnfarbe, nicht als Relief.
- Sehr dunkle Stofffarben bekommen durch WebP sichtbare Blöcke. `glb_browserfest.py` speichert die Textur hell und dunkelt über `baseColorFactor` ab.
- Browserbilder immer mit eingeschalteter Kantenglättung aufnehmen, so wie Kunden sie sehen. Ohne sie bleiben durchblitzende Kanten verborgen.
- Farbton im Browser gegen das Katalogfoto messen, nicht nur im Blender-Bild.

Annahmen: Der Kunde hat die Metallschnalle bestätigt. Silberfarbe, Riemen und Schnallenform sind nicht belegt.

# Cap mit gebogenem Schirm (Katalog Folie 39)

Parametrisch gebaut, weil das Katalogfoto nur 161 px groß ist (für TRELLIS zu klein) und eine Cap aus genäht-geometrischen Teilen besteht.

- `cap_geo.py`: Krone aus 6 Panels (Superellipsen-Querschnitt, vorn höher), Schirm mit Biegung, die mit dem Abstand zur Krone zunimmt (an den Enden bleibt er angesetzt). Schreibt `cap_geo.npz`.
- `cap_tex.py <motiv.png>`: Twill-Albedo und Normalkarten für Krone (0,15 mm/px, Panelnähte mit Doppelsteppung, Schweißband-Steppung), Schirm (6 Steppreihen) und den gestickten Aufnäher (k-means-Farben, Satinstich-Richtung je Farbfläche).
- `cap_build.py`: Blender-Netze, Solidify, Knopf, Aufnäher als eigenes leicht erhabenes Netz, GLB-Export, 8 Winkel und die Katalogansicht (`CAP_KAT_AZ`), Licht dreht mit der Kamera, weißer Hintergrund bei negativer Belichtung.
- `cap_sheet.py`: Vergleichsbogen und 8-Winkel-Bogen.
- `run_cap.sh`: ganze Kette.

Offen (Katalogslücke): Verschluss hinten ist auf dem Foto nicht zu sehen; die Krone ist hinten geschlossen modelliert.

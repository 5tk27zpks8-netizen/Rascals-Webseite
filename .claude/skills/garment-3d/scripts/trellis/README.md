# TRELLIS-Pipeline (grauer Sweater, Katalogfolie 9)

Diese Pipeline hat den Sweater bis v29 gebracht (qa-kritiker: v28 = 8/10).
Die Schritte laufen in einem Arbeitsordner, den `GARMENT_WORK` angibt (Standard `./work`).

Eingaben im Arbeitsordner:
- `pre.png`: freigestelltes Katalogbild für TRELLIS
- `katalog/front.png` und `katalog/back.png`: Katalogfotos, 1024²
- `prw.npy`: Gewichte der Druckzone

Reihenfolge:
1. `python3 generate.py`
   - Ruft TRELLIS (Hugging Face Space trellis-community/TRELLIS) auf und erzeugt `sweater_orig.glb`.
   - Der Token wird vom Proxy eingesetzt, im Skript steht nur der Platzhalter.
2. `blender-python proj_orig.py`, dann `blender-python smooth.py`
   - Geometrie: Taubin-Glättung, Ärmel verjüngen, Halsöffnung als Oval mit Innenwand.
3. `blender-python proj.py`, dann `python3 geo.py`, dann `blender-python bake_ao.py`
4. `python3 proj3.py front 1.0`
   - Projiziert den Druck aus dem Katalogfoto, mit Bogenlängen-Abwicklung.
5. `python3 comp3.py`
   - Stoff, Rippen, Nähte (Kragen, Saum, Bündchen, Schulter, Seite), Druck mit Tiefentest.
   - Füllt die Ränder der UV-Inseln auf.
6. `blender-python build.py`
   - Material: Metallic 0, Bump.
   - Export als `sweater_v2.glb` und 8 Kontrollwinkel.

Prüfwerkzeuge:
- `ray.py`: Bildpixel → Punkt und UV auf dem Modell
- `isect.py`: Selbstüberschneidungen
- `colr.py`: Kragen-Nahaufnahmen

Hinweis: Koordinaten wie Kerbe, Rückenstufe und Nahtverlauf sind auf dieses Modell eingemessen. Für ein neues Teil müssen sie neu bestimmt werden, mit `ray.py` und `isect.py`.

## Erweiterungen (Sweater navy)

- `h2n.py <workdir>` – wandelt `height.png` in eine Tangentenraum-Normalenkarte `normal.jpg` (glTF/OpenGL-Konvention).
  `build.py` nutzt jetzt einen Normal-Map-Knoten statt Bump; der glTF-Export schreibt so eine echte `normalTexture`
  (vorher landete die 16-Bit-Höhenkarte fälschlich als Normalenkarte im GLB, 7,5 MB).
- `decal_prep.py` – Drucke als eigene, 0,8 mm aufliegende Decal-Meshes mit hochaufgelöster RGBA-Textur
  (Konturen aus der Katalog-Druckmaske geglättet, kleine Zeilen neu gesetzt, Linien gezeichnet). Nötig, weil die
  TRELLIS-UVs auf der Brust nur ~1 Texel/mm haben; kleine Schriften würden sonst matschig.
  Liest `fit_front.json`/`fit_back.json`, die `proj3.py` beim Silhouetten-Fit schreibt.
- `comp_navy.py` – Komposit für den Navy-Sweater (Farbziel aus Katalogmedian + gemessene Korrektur, Drucke als Decals).
- `sheet.py <workdir> <name> [ausgabeordner] [katalogordner]` – Vergleichsbild und 8-Winkel-Bogen.
- Render: 128 Samples. Mit 24 Samples erzeugte der Denoiser ein „Knitterpapier“-Muster auf weißen Drucken.
- Schnitt: Der Navy-Sweater ist laut Katalog kastiger (Breite/Höhe 1,32× des TRELLIS-Rumpfs) – in `smooth.py`
  wird er mit x 1,25 / z 0,95 skaliert, damit Drucke unverzerrt (isotrop, ~1010 px/m) sitzen.

## Erweiterungen (Hoodie navy college, Folie 7)
- `print_front.py`: Schriftzug vorn aus dem Katalogfoto rekonstruiert (weiße Füllung, gleichmäßige rote Kontur, Kordel-Verdeckung geschlossen), 8-fach als RGBA-Decal.
- `print_back.py <motiv.png>`: freigestelltes Katalogmotiv (`teamshop-3d/assets-src/motive/`) in die gemessene Druckbox einpassen.
- `decal_json.py <workdir>`: Abbildung Welt → Katalogpixel aus dem Silhouetten-Fit (`fit_<seite>.json`) für die Decals.
- `comp_hoodie.py`: Navy-Fleece, Melange, Rippen an Saum/Bündchen (Torso und Ärmel über |x| getrennt), Ansatznähte, Taschenstruktur per Hochpass aus dem Katalogfoto.
- `build.py`: Decal-Flächen, die vor dem Körper liegen, werden per Strahltest entfernt; `cords.glb` wird mit eingebaut, falls vorhanden.
- `smooth_hoodie.py`: TRELLIS-Kordeln (zu dünn) per Strahltest entfernen, Ärmel glätten (Taubin), Kapuze hinten breiter und unten rund (U statt V), Normalen über verschweißte Positionen neu, neue Kordeln als Röhren mit Metall-Endstücken und Ösen (Höhen aus dem Katalog) als `cords.glb`.
- `print_front.py`: Blockschrift per Douglas-Peucker auf gerade Kanten gezogen; Kontur im Vereinsrot der vollflächigen Helmfarbe desselben Fotos (dünne Linien verlieren im JPEG Sättigung).

## Erweiterungen (Oversize washed, Folie 16)
- `generate.py`: `TRELLIS_SEED` und `TRELLIS_MULTI=pre_back.png` (Mehrbild-Rekonstruktion aus Vorder- und Rückansicht; ergibt einen echten Rücken statt eines geratenen).
- `holescore.sh`: zählt dunkle Pixel (Löcher, Höhlen) in grauen Vorder- und Rückansichten, um unter mehreren Seeds das saubere Netz zu wählen.
- `smooth_oversize.py`: Seitenverhältnis auf den Katalog (`OV_SX`, `OV_SZ`), Normalen über verschweißte Positionen.
- `flat_washed.py`: Studiolicht aus dem Katalogfoto herausrechnen, Drucke durch echte Washed-Struktur aus einer sauberen Zone ersetzen -> `<seite>_flat.png` für `proj3.py` (`PROJ_SUFFIX=_flat`).
- `comp_washed.py`: Washed-Stoff 1:1 projiziert, Helligkeit über `OV_K` kalibriert (Render gegen Katalog).
- `print_washed.py <motiv.png>`: Rückendruck aus dem Foto (Konturen begradigt, Körnung aus dem Foto), Helmlogo aus dem Katalogmotiv; der kleine Brustschriftzug wird aus den Buchstabenformen des Rückendrucks in die gemessenen Buchstabenboxen gesetzt.
- `build.py`: `GARMENT_DECAL_NY` (Mindestneigung der Decal-Flächen), `GARMENT_ANGS` (nur bestimmte Winkel rendern); der Vorlage-Test entfernt nur Decal-Flächen, hinter denen eine gleichgerichtete Außenfläche liegt.
- Runde 2 (Oversize): `patch_holes.py` überdeckt Löcher im TRELLIS-Netz (Ärmelansatz) mit Flicken, deren Höhe per Dünnplatten-Spline aus der Außenfläche kommt; jeder Flicken bekommt ein eigenes freies Feld im UV-Atlas (geteilte UVs hatten fremde Texel überschrieben). `pick.py` (Pixel -> 3D-Punkt) und `greyang.py` (graue Prüfansichten) helfen beim Finden.
- `proj3.py`: `PROJ_NOPRINTFIX=1` (bei druckfreier `_flat`-Vorlage keine Ersatzfarbe für dunkle Pixel; die erzeugte auf schwarzem Stoff flache Flecken), `PROJ_F0` (Mindestneigung).
- `comp_washed.py`: Foto nur auf zur Kamera zeigenden Flächen (weiche Gewichte), Flanken mit triplanarer Washed-Struktur aus dem Rückenfoto; feine Körnung verstärkt (`OV_GAMMA`), grobe Foto-Schattierung gedämpft (`OV_LOWK`); Saumnaht 26 mm über der Kante aus der Geometrie.
- `build.py`: `GARMENT_LIGHT_FOLLOW=1` (Studiolicht dreht mit der Kamera), `GARMENT_EXPOSURE` < 0.15 hält den Hintergrund für Kamerastrahlen weiß, `GARMENT_SPEC` (Stoff-Specular).
- `run_oversize.sh`: komplette Kette für das Oversize-Shirt.

## Hoodie: Kapuze als eigene Fläche

`hoodshell.py` ersetzt das frühere Verformen und Glätten der TRELLIS-Kapuze (`hoodsculpt.py`, `hoodsmooth.py`, entfernt).
Die Kapuze wird aus Profilkurven je Winkel neu aufgebaut, das alte Netz liegt nur noch darunter.
Umriss, U-Unterkante, Randband und Nähte sind am Katalogfoto (Folie 7, Rückansicht) gemessen.
`run_hoodie.sh` kennt `FROM=shell` (ab Kapuze), `FROM=tex` (ab Textur) und `ANGS="0 4"` (nur diese Winkel rendern).
Im Arbeitsordner heißen `*_hoodie.py` ohne Zusatz (`geo.py`, `bake_ao.py`, `proj3.py`, `build.py`, `rend.py` = `render_hoodie.py`).

Weitere Schritte seit Runde 13:

- `bodytrim.py`: ersetzt Rumpf-Vorderseite, Tasche, Bund und Ärmelbündchen durch saubere Flächen. Es füllt Haarlöcher, glättet Ellbogen und Schulter, passt die Schulterlinie an die gemessene Kontur an und verfeinert Ärmel und Schultern einmal mit PN-Dreiecken. Die Ärmelwülste kommen aus der Außenkontur des Katalogfotos (`BT_WULST`). Zwei dunkle Zwickelflächen schließen die Achselhöhle.
- `folds.py`: Ärmelfalten.
- `katshade.py`: überträgt Licht und Schatten des Katalogfotos als Verhältnisbild auf die Textur.
- `comp_hoodie.py`: setzt den Farbton je Helligkeit direkt aus dem Katalogfoto (`HD_HELL`, `HD_K`, `HD_KATLOW`).

Stolperstein bei bmesh: Neue Vertex-Layer und `subdivide_edges` machen gemerkte Punkt-Verweise ungültig. Deshalb Daten über den Index mitführen.

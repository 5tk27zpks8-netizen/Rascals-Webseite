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

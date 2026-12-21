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

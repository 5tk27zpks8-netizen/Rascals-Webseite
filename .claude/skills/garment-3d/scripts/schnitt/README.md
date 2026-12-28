# Oberteile aus Schnittteilen, direkt aus dem Katalogfoto

Bester Weg für Shirts und andere Oberteile (Oversize washed: qa-kritiker 8,3). Braucht kein TRELLIS.

Arbeitsordner mit Kopie dieser Skripte und den Eingaben:
- `front.png`, `back.png`: Katalogfotos 1024², dazu `front_rgba.png`, `back_rgba.png` (freigestellt)
- `printmask_front.npy`, `printmask_back.npy`: Druckmasken
- `decal.json`: Lage der Drucke in Fotopixeln

`SPP=64 bash alles.sh` baut alles, `FROM=tex bash alles.sh` überspringt die Form.

1. `form.py`: gemessene Kanten → Coons-Flächen, Tiefe durch Aufblasen, Falten aus dem Foto, Kragen als Profil entlang der Halskurve
2. `netz.py`: UV-Inseln nach Bogenlänge
3. `textur.py`: Foto → Textur ohne Druck; gestreckte Zonen bekommen synthetischen Stoff, Saum und Nähte laufen um die Seiten
4. `brust.py`, `ruecken.py`: Drucke als eigene scharfe Auflagen
5. `bau.py`: Blender-Szene und `tee.glb`
6. `bogen.py ORDNER`: 8 Winkel und Vergleichsbild für den Prüfer

Die Kantenpunkte in `form.py` und die Kästen in `brust.py`/`ruecken.py` gelten für dieses Shirt und müssen je Produkt neu gemessen werden.

## Vor dem Einbau in den Shop
- `glb_browserfest.py ein.glb aus.glb`: behebt Schimmer (Sheen) und verschmierte Logoränder aus dem Blender-Export. Nur nötig bei Sheen-Material oder Bildmodus CLIP.
- `ansicht/`: drehbare HTML-Ansicht (`bau.py`) und Browsertest (`shot.js`). Immer im Browser gegenprüfen, nicht nur im Blender-Bild.

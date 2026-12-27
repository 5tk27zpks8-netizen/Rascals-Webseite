# Folie 9: Sweater grau (Langarm, Fotos vorn und hinten in einem Bild)

Gleicher Ablauf wie `../folie46/README.md`. Hier steht nur, was anders ist.

- `lage.py`: Das Katalogbild ist nur 767 × 514 Pixel groß und zeigt Vorder- und Rückseite nebeneinander. Beide werden 1,94-fach vergrößert auf eine eigene Leinwand gelegt.
- `masse.py`: alle Kanten von Hand am Raster gemessen, `gitt.py` erzeugt das Raster. `hemP` ist der Saum für die Form. Im Foto wirkt der Saum durch die Kamerahöhe runder, als er ist.
- `frei.py`: Der linke Ärmel der Rückseite ist im Foto verdeckt und wird aus dem gespiegelten rechten Ärmel ergänzt.
- `druck.py`: RASCALS als Vektorkanten aus dem Foto, HELLENSTEIN mit der Schrift Graduate je Buchstabe auf das Foto gelegt, Helm aus dem Vereinslogo in der Lage und den Farben des Fotos. Dauert rund 90 Sekunden, `schnell.sh` rechnet ihn nur mit `DRUCK=1` neu, `bau.sh` gar nicht.
- `textur.py`: Dreieckseinsatz am Hals. Die Falten laufen über die Ärmelaußenseite durch, vorn und hinten werden dafür zeilenweise verbunden. Der Rand der Texturkarte ist mit Stofffarbe gefüllt, sonst mischen kleine Mip-Stufen Dunkles in die Nahtkanten.
- `bau.py`: Das Futter weicht in tiefen Falten zurück, sonst schaut es als schwarzer Punkt durch.
- Prüfbilder: Die Software-Grafik im Container zeigt mit Kantenglättung feine dunkle Striche, die nicht im Netz liegen (`riss.py` prüft das Netz). Deshalb `#noaa-ss` mit vierfacher Auflösung und Verkleinern in `halb.py`.
- Das eingewebte Markenetikett ist absichtlich nicht nachgebaut.
- `form.py`, Kragenansatz: Vier Fallen, die alle wie ein dunkler Spalt unter dem Kragen aussahen. (1) Verschiebungen des Halsrands nach Bogenlänge verteilen, nicht nach Spaltennummer. (2) Den Rand nur um die Schulterpunkte glätten und den Stoffrand auf dieselbe Linie ziehen. (3) Maschen nur entlang der Fläche entspannen. Freies Glätten zieht den Stoff nach innen und der Rand steht als Lippe ab. (4) Das untere Kragenende seitlich tiefer einstecken.
- `strahl.py` zeigt für die Seitenansicht, welches Netzteil und welche Reihe an einer Stelle sichtbar ist. Bei unklaren dunklen Stellen zuerst das benutzen, statt an der Textur zu drehen.
- Zusätzliche Ärmelfalten (`AMPS`) nur auf der äußeren Ärmelhälfte. An der Innennaht müssen Vorder- und Rückseite gleich bleiben, sonst öffnet sich die Naht (`riss.py`: rund 1110 Randkanten sind richtig).

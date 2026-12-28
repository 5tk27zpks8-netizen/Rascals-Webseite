# Folie 63: Hoodie schwarz mit Spieler-Motiv

Gleicher Ablauf wie `../folie6/README.md`. Der Katalog zeigt nur den Rücken, das Bild ist real nur etwa 157 px breit (hochskaliert auf 1179 px).

- `lage.py` rechnet das hochskalierte Bild auf seine echten Bildpunkte zurück und legt es glatt auf die Arbeitsfläche.
- `mess.py` misst den Umriss automatisch im Rückenfoto. Vorn gilt derselbe Umriss gespiegelt. Die Vorderseite entsteht aus Folie 6 (`m6.py` = deren Maße): Bild auf den neuen Umriss gezogen, auf das Schwarz des Fotos umgefärbt, Brustdruck entfernt.
- `druck.py` legt die schärfere Druckvorlage von Folie 61 über Merkpunkte und Bildabgleich auf das Foto von Folie 63 (Deckung 0,91). Farben mit einer einzigen Umrechnung an das Foto angeglichen, Kontur des Schriftzugs abgedunkelt.
- `haube.py`: Kapuze flacher als bei Folie 6, Höhen über die Tabelle in `mess.py` umgerechnet, Oberkante aus dem Rückenfoto.
- `form.py`: Ärmelansatz liegt genau auf dem gemessenen Umriss, sonst entsteht eine Kerbe an der Schulter.
- `vgl.py` beschriftet, was Katalogfoto und was ergänzt ist.
- Dunkle Farben neutral halten: Die Tiefe im Hals war bei Folie 6 bewusst blau (Navy), hier grau.
- Braucht die Druckvorlage aus Folie 61 (`../sh61/decal_back.png`) und die Bilder von Folie 6 (`../sh6`) im Arbeitsordner.
- Kanten aus einem treppigen Foto immer nach Bogenlänge glätten (`bogl` in `mess.py`), sonst entstehen Zacken am Ärmel und ein Ringwulst am Ärmelspalt.
- Der Bildfluss verzerrt kleine Stellen am Motivrand. `druck.py` ersetzt die Abbildung deshalb am Ende durch ein weiches Polynom.
- Die Druckmaske muss den ganzen Druck im Foto abdecken, sonst bleiben blasse Spuren im Stoff.

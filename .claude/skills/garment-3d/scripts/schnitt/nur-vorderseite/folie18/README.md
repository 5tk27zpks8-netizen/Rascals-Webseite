# Folie 18: Polo-Shirt navy (nur Vorderseite)

Erstes Teil mit Umlegekragen und Knopfleiste. `polo.py`, `farbe.py` und `kragen_tex.py` sind für die Polos der Folien 19 und 20 wiederverwendbar.

Ablauf im Arbeitsordner: `vor.py` → `logo.py` → `bash grau.sh` (ganze Form) oder `bash kr.sh` (nur Kragen, etwa 40 s) → `bash schnell.sh p1` (nur Browser) → `python3 -I mm.py p1` (Kragen neben dem Foto) → `bash bau.sh qa1` (alles). Werte stehen in `env.sh`.

- **`polo.py`** läuft nach `form.py`. Das Kragenblatt spannt sich zwischen den im Foto gemessenen Kanten (Umbruch, Vorderkante, Außenkante, Schulterkante), hinten läuft es als Bezierfläche um den Nacken. Dazu Steg, Kantenrundung, erhabene Leiste (1,4 mm) und Knöpfe mit vier Löchern.
- Der Körper steht im Bild 13 Pixel höher als im Foto. Absolute Fotomaße brauchen diesen Versatz (`PO_VER`), sonst sitzt der Kragen zu tief.
- Das Blatt vorn nur in Blickrichtung (y) nach vorn schieben, hinten je Spalte ein Betrag. Verschieben entlang der Normalen erzeugt Dellen und Wellen.
- Damit die Oberkante hinten nicht einsinkt, braucht die Nackenmitte etwas Zugabe: Von vorn und von hinten gesehen drückt die Kamerahöhe die Mitte nach unten.
- Halsausschnitt rechts muss über dem Knopfloch verlaufen, sonst wird das Stegende abgeschnitten.
- Der Schatten unter dem Blatt ist in die Textur gezeichnet (`textur.py`, Block „Polo“). Er macht den Kragen plastisch und darf fast schwarz sein.
- **`farbe.py`**: Farbgang von Helligkeit zu Navy, im Foto gemessen. Alle Teile laufen darüber, dann passt der Farbton rundum.
- **`logo.py`**: Randpixel bekommen die nächste deckende Farbe, sonst werden weiße Linien rosa.
- `ruhe.py` rundet den Saum jetzt auch in der Mitte von Vorder- und Rückseite, damit die Ecken von der Seite nicht schräg abgeschnitten wirken.
- In Skripten nie `| head` hinter `form.py` oder `polo.py`: Das bricht den Schritt ab, bevor er speichert.

# Folie 46: Sweater Oversize (Langarm, Fotos vorn und hinten)

Vorder- und Rückenfoto sind beide echt und werden beide benutzt: Kanten, Falten und Stoff vorn aus dem einen, hinten aus dem anderen. Dieser Weg passt für weitere Sweater und Hoodies mit zwei Fotos.

Ablauf im Arbeitsordner, `env.sh` vorher anpassen:

1. `python3 frei.py`: stellt beide Katalogfotos frei.
2. `python3 naht.py`: verfolgt die welligen Nähte an Bund und Bündchen im Foto.
3. `bash schnell.sh <ordner>`: schnelle Vorschau nur im Browser (rund 4 Minuten). `FROM=tex` überspringt die Form, `W=0,2` begrenzt die Ansichten. Nach Änderungen an Druck oder Foto `FOTO=1` setzen, sonst bleiben sie unsichtbar.
4. `bash bau.sh <ordner>`: voller Bau mit Webversion, 8 Winkeln und Prüfordner (rund 9 Minuten).

Was hier anders ist als bei den Shirts:

- `masse.py`: alle Kanten für vorn und hinten einzeln gemessen.
- `form.py`: Tiefe über E = D² mit offenen Rändern an Saum und Bündchen und fester Ovaltiefe am Hals. Die Zeilen liegen an den Bundnähten dichter, damit die Naht scharf bleibt.
- Der Stoff geht als langer weicher Bogen in den Bund über. Ein kurzer Wulst sieht von der Seite klumpig aus.
- `textur.py`: Vorder- und Rückenton werden an Ärmelaußenseite und Schulter ineinander geblendet, sonst steht dort eine Kante.
- Nähte an Bund und Bündchen haben eine helle ausgewaschene Doppelkante und nur eine flache Rinne. Ein dunkler Spalt wirkt falsch.
- `foto.py`: nimmt Druck und Nähte aus dem Foto und dämpft die rötlichen Schatten der Vorlage.
- `ao.py`: Verschattung aus der Form gebacken, an Nähten und Achsel begrenzt.
- Das eingewebte Markenetikett ist absichtlich nicht nachgebaut.

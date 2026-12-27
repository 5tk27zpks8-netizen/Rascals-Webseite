# Oberteil nur aus der Vorderansicht (Folie 12)

Baut ein rundum drehbares Shirt, wenn der Katalog nur die Vorderseite zeigt.

1. `front.png` und `front_rgba.png` (freigestellt, 1088 x 1024) in einen Arbeitsordner legen, Konturen in `masse.py` messen.
2. `python3 -I form.py`: Schnittteile, Tiefe, Falten aus dem Foto, Kragen. Bei Folie 14 ohne `-I` starten, weil `form.py` dort `blatt_code.py` und `sil.py` lädt (Schulter nach dem berechneten Umriss). `taille.py` misst Knicke im Umriss der Schrägansichten.
3. `python3 druck.py <motiv.png>`: jedes Druckteil einzeln auf das Foto einpassen, `python3 nacken.py`: Nackenband und Nackendruck.
4. `python3 rueckfoto.py`: Druck aus dem Foto nehmen, Rückseite mit eigenen Falten bauen. Braucht das Rückenfoto und `form.npz` von Folie 16 in `../tee/` als Faltenvorlage. Danach `form.py` noch einmal.
5. `TEE_HELL=1.05 S=<arbeitsordner> T=<teamshop-3d> bash fertig.sh qaN`: Textur, Modell, Webversion, Browserbilder, Prüfordner. `bash pruef.sh qaN` zeigt kritische Stellen aufgehellt.

Erfahrungen:
- Abwicklung immer mit `arap()` in `netz.py`. Bogenlängen als UV verzerrten Schulter und Ärmel bis 6-fach und sahen wie Fell aus.
- Stoffbild direkt in der verzerrungsfreien Abwicklung auftragen, nicht aus drei Raumrichtungen mischen.
- Innenlage an der Achselkante weglassen, sonst sticht sie durch den Außenstoff.
- Kragennaht und Schulter gemeinsam glätten, die Schulterecke aber auf der Fotolage halten.
- Rückseite nicht nur spiegeln: Saum- und Ärmelfalten verschieben, sonst fällt die Kopie auf.
- `krag.py` und `krb.sh` zeigen den Kragenansatz ohne Stoff von fünf Seiten.

## Variante Folie 14 (`folie14/`)

Nur die Dateien, die von Folie 12 abweichen; der Rest kommt aus diesem Ordner. Aufruf mit `TEE_FLACH=0.45 NAME=tshirt-schwarz KEY=schwarz`.

- Kragen bündig setzen: die unterste Kragenreihe liegt genau auf dem Halsrand des Körpers. Ein Kragen, der über dem Körper schwebt, zeigt von der Seite immer eine Stufe.
- Halsrand hinten gleichmäßig verteilen, sonst bleibt an der Ecke eine 32 mm lange Masche mit Spalt.
- Körper vorn unter dem Kragen auf die Nahtebene begrenzen, sonst entsteht in der Seitenansicht ein Wulst.
- Ärmel innen als runde Röhre schließen (letzte Spalten auf einer Viertelellipse). Ein flacher Steg zeigt unten Zacken.
- Ärmelfalten aus dem Foto zur Außenseite hin über 60 bis 80 Pixel auslaufen lassen.
- `achsel.sh` zeigt die Ärmelecke, `krb.sh` den Kragen mit eingefärbten Lagen.

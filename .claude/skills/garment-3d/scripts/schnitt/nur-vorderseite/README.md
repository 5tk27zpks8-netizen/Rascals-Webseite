# Oberteil nur aus der Vorderansicht (Folie 12)

Baut ein rundum drehbares Shirt, wenn der Katalog nur die Vorderseite zeigt.

1. `front.png` und `front_rgba.png` (freigestellt, 1088 x 1024) in einen Arbeitsordner legen, Konturen in `masse.py` messen.
2. `python3 -I form.py`: Schnittteile, Tiefe, Falten aus dem Foto, Kragen.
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

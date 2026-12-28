# Folie 10: Zip-Pullover Navy (Troyer mit Stehkragen und kurzem Reißverschluss)

Grundablauf wie `../folie8/README.md`. Hier steht nur, was anders ist.

- `mix.py` erzeugt `form.py` aus der Fassung von Folie 8. Immer `mix.py` ändern, nicht `form.py`.
- Das Katalogbild zeigt Vorder- und Rückseite nebeneinander (766 × 514). `lage.py` vergrößert 2,08-fach, `mess.py` misst die Kanten.
- **Stehkragen**: offener Streifen von der linken Zahnreihe um den Nacken zur rechten, 27 Punkte im Profil, ab Punkt `OBEN` innen. Die unterste Reihe steckt im Stoff, die nächsten setzen darauf auf. Prüfen mit `gz.sh` und `spalt.py`.
- **Schultergrat**: Vorder- und Rückteil werden neben dem Kragen gemeinsam quer geglättet und danach wieder angehoben. Sonst sticht dort eine Spitze durch den Kragenfuß.
- **V-Schlitz**: `bau.py` lässt die Zellen zwischen den Zahnbahnen weg (`schlitz`). Die gezackte Schnittkante liegt unter dem dunklen Band.
- **Reißverschluss** (`bau.py`): Band, einzelne Zähne, geschlossener Teil, Schieber, Bügel und Zipper als eigene Geometrie. Ebenes Metall mit wenig Rauheit wird im Browser von vorn reinweiß, daher Rauheit 0,55 bis 0,66 und dunkle Grundfarbe.
- **Atlas**: Der Ärmel ragte bei PPM 1880 oben über die Textur hinaus und zeigte dort Bündchenrippen. Alle v-Werte müssen unter 1 liegen (PPM 1825).
- **Passennaht**: Lage aus dem Foto, aber über die Raumlage des Stoffs gezeichnet. Über die Fotokoordinaten bekommt sie am Kragen einen Haken.
- **Bündchenkante**: Der Rand ist ein Ring mit wenig Neigung (`NEIG`), dessen Ecken leicht nach innen rollen (`ROLL`). Vorn außen und hinten ist er etwas tiefer (`AUSSEN`, `HINT`): Dann bleibt schräg ein Bogen und von vorn die Öffnung sichtbar. Zu viel Neigung wirkt schräg von vorn wie eine Spitze, zu wenig schließt die Öffnung in der Vorderansicht. Immer mit `man.sh` aus Sicht der Browserkamera in vier Winkeln prüfen. Die Öffnung liest sich vor allem über das dunkle Futter (`innen_arm.png`).
- **Randlicht**: Das Rückenfoto hat auf den Ärmeln einen hellen Streifen. `textur.py` zieht ihn ab, sonst steht er seitlich als senkrechte Kante im Bild.
- **Kragennaht**: Geglättet wird der Abstand des Kragenfußes zur Nahtlinie, nicht seine Lage. Sonst schrumpft er in der Kurve und die Stoffkante schaut heraus.
- **Licht**: `fuell` in `ansicht/main.js` hellt die Schattenseite auf, damit Logo und Schrift in jedem Winkel weiß bleiben.
- `farb.py <ordner>` vergleicht Foto und Browserbild an festen Stellen.
- `gnah.sh`: graue Nahansichten von Kragen, Reißverschluss und Bündchen. `zip.sh <ordner>`: nur Geometrie und Material neu, Textur bleibt (rund 1 Minute).
- Das eingewebte Markenetikett im Kragen ist absichtlich nicht nachgebaut.

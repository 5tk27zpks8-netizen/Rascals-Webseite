# Folie 8: Sweater Navy (Langarm, Rückenprint senkrecht)

Gleicher Ablauf wie `../folie9/README.md`. Hier steht nur, was anders ist.

- Das Katalogbild ist nur 608 × 347 Pixel groß und zeigt Vorder- und Rückseite nebeneinander. `lage.py` vergrößert beide 2,55-fach.
- `mess.py` misst die Außenkanten selbst und schreibt `masse.py`. `kant.py` zeichnet sie zur Kontrolle ins Foto. Die verdeckte Kante des linken Ärmels hinten kommt vom gespiegelten rechten Ärmel.
- `druck.py`: Buchstaben als Vielecke, Ecke für Ecke an das Foto angepasst (`dk.png`: links Foto, rechts Nachbau). `least_squares` braucht hier Schrittweiten in Pixeln, sonst bewegt sich bei Startwert 0 nichts. HELLENSTEIN ist in Manrope gesetzt.
- `textur.py`: Der Druck wird gerade von vorn aufgelegt, in der Größe des Fotos. Über die Netzkoordinaten der Fotokontur bekommen die langen roten Linien Wellen.
- `form.py`: `heb()` hält die Schulterpunkte am Kragen auf der gemessenen Höhe. Danach läuft die Schulterlinie auf den letzten 12 Spalten in den Kragenfuß aus, sonst bleibt dort eine Kerbe. Die Ärmel stecken an der Berührungskante 2,5 Pixel unter dem Rumpf, sonst blitzt der Hintergrund durch.
- `foto.py`: Das Foto ist dunkel und stark komprimiert. Farbe und Helligkeit werden getrennt geglättet, die feine Stoffstruktur kommt als Korn dazu.
- `form.py`: `schmal()` zieht die Schultern leicht ein, weil Vorder- und Rückenfoto verschieden breit sind (rund 4 %). Die Stoffkante läuft 2,5 mm unter den Kragen. Die Saummitte ist angehoben, damit der Saum gerade hängt.
- `falten_arm.py`: Querfalten der Ärmelaußenseite, dieselbe Kurve für Form und Helligkeit. In der Form nur sehr schwach (0,055), überwiegend in der Helligkeit (0,32). Stärkere Formfalten machen den Ärmelumriss von vorn zackig (qa2).
- `welle.py <ordner>` misst die Welligkeit des Ärmelumrisses gegen das Foto. Zielwert: Foto (etwa 0,5 bis 0,7 Pixel).
- `sicht.py <ordner>`: aufgehellte Schräg- und Seitenansichten mit Achselausschnitten.
- Die senkrechte Linie am linken Ärmel im Rückenfoto ist keine Naht, sondern die Kante des überlappenden Vorderteils.
- `pruef.py <ordner>`: Foto und Modell aufgehellt nebeneinander. Dunkle Teile immer so prüfen.
- Das eingewebte Markenetikett ist absichtlich nicht nachgebaut.

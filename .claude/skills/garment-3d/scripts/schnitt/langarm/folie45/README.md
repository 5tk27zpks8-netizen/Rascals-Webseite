# Folie 45: B&C Langarmshirt Navy (nur Vorderseite im Katalog)

Gleicher Ablauf wie `../folie8/README.md`. Hier steht nur, was anders ist.

- Das Foto ist groß (944 × 1260). Kanten werden automatisch gegen Weiß gemessen (`mess.py`), Armlöcher, Achseln und Kragen sind von Hand abgelesen. `frei.py` zeichnet alle Kanten zur Kontrolle ins Foto (`kant_front.png`).
- `druck.py` zeichnet nichts nach. Es nimmt das Vereinslogo aus `assets-src/motive/hellenstein-rascals-weiss.png` und legt es per Bildabgleich aufs Foto. Bogen, Helm und die zwei Textzeilen sitzen im Foto etwas anders zueinander als in der Vorlage, deshalb wird jedes Teil einzeln angelegt. Kontrolle: `dk.png` (Foto, Nachbau, Abweichung).
- `rueck.py` baut die Rückseite: Vorderfoto ohne Druck gespiegelt, dazu ruhige Falten von Folie 46 (Rumpf) und Folie 9 (Ärmel). Es braucht `form.npz`, darum läuft `form.py` zweimal. Die Pfade `../sh46` und `../sh9` zeigen auf die Arbeitsordner dieser beiden Teile.
- Bund, Bündchen und Kragen sind im Foto fast glatt: Rippen nur sehr schwach (`RA` 0,022), Nähte fein (`NB` 0,55, `NA` 0,45).
- `det.py <ordner>`: Kragen, Bund, Schulter und Bündchen von Foto und Modell in gleicher Lage nebeneinander, dazu die Farbwerte.
- Das weiße Nackenetikett und das B&C-Logo sind absichtlich nicht nachgebaut.
- Folien 52 und 54 zeigen dasselbe Shirt in anderen Farben. Schnitt und Form lassen sich dafür übernehmen.
- `form.py`: Unter der Achsel ist der Rumpfquerschnitt eine runde Kurve (Superellipse 2,12). Die Tiefenlösung allein gibt am Saum eine Ecke. `hv()` leitet die Tiefe des vorderen Ausschnitts aus der Höhe ab, sonst steht der Kragen von der Seite als Stufe vor. Saum- und Bündchenkante sind in der Mitte leicht angehoben.
- `quer.py` zeichnet die Rumpfquerschnitte und das Seitenprofil des Kragens (`z.png`). Vor jedem vollen Durchlauf ansehen.
- Der Druck hat etwas Eigenleuchten (0,10), damit das Weiß im Schatten nicht grau wird. Die Browseransicht nutzt für dieses Teil weichere Schatten (`sch` 0,45).

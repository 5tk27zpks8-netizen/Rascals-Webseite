# Folie 61: T-Shirt mit Spieler-Motiv

Vorn liefert das Katalogfoto Stoff, Falten und Umriss. Das Rückenfoto ist fast reines Schwarz und liefert nur das Motiv und dessen Lage, der Rückenstoff wird aus dem Vorderfoto abgeleitet.

Ablauf im Arbeitsordner, mit den Katalogfotos als `fv.png` (vorn) und `fh.png` (hinten):

1. `python3 vor.py`: nimmt das Helmlogo aus dem Vorderfoto und erzeugt beide Drucke als eigene Bilder.
2. `python3 rueckfoto.py`: erzeugt den Rückenstoff ohne Logo.
3. `bash grau.sh`: schnelle graue Formvorschau.
4. `python3 hint.py`: legt das Rückenfoto für den Vergleich auf dieselbe Größe.
5. `bash bau.sh <ordner>`: voller Bau, Webversion, Browserbilder und Prüfordner. Werte stehen in `env.sh`.

Was hier anders ist als bei den Folien 14 und 15:

- `masse.py`: Die Ärmel stehen etwa 45 Grad ab. Die Ärmelunterseite ist deshalb als eigene Kontur gemessen (`inL`, `inR`).
- `TEE_BV` 0.135 statt 0.092: Der Kragen liegt vorn weiter vor. Mit dem kleinen Wert knickt die Brust unter dem Kragen in der Seitenansicht.
- `TEE_AFL` 0.46 macht die Ärmelöffnung zum Saum hin schmaler, sonst steht sie wie eine Trompete ab. Der Querschnitt läuft dort als Ellipse, sonst wird die Öffnung oben und unten eckig.
- `rueckfoto.py`: Vor dem Verziehen den Stoff über den Rand hinaus auffüllen, sonst läuft der weiße Fotohintergrund in die Ärmelkante.
- `textur.py`: Der Druck liegt nur auf dem Rumpf, die Ärmel nicht mit einbeziehen.
- `w3` in `form.py`: Die hintere Kragennaht fällt ab der Schulter ab (`TEE_HF`). Ohne das steht der Kragen als Lasche über der Schulter.
- Ärmelsaum: Zum Saum hin liegt die Öffnung waagerecht und die Perspektive ist ausgeglichen, sonst läuft der Saum im Bild als S.
- `bau.py`: Innenlage nutzt an allen Nähten eine gemeinsame Normale. Ein dunkler Abschluss im Armloch verhindert, dass heller Hintergrund durch den Ärmel scheint. Das Nackenband ist ein eigener schmaler Streifen.
- `schnell.sh <ordner>` baut nur die Browseransichten (4 statt 9 Minuten), `vgl.py` legt Katalog und Modell vorn und hinten gleich groß nebeneinander.
- Ärmel innen haben eine eigene Karte (`innen_arm.png`): am Saum Stofffarbe, zum Armloch hin dunkel. So verschwindet die Kante des Abschlusses.

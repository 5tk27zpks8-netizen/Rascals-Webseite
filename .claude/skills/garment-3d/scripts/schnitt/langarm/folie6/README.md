# Folie 6: Hoodie Navy mit senkrechtem Rückendruck

Gleicher Ablauf wie `../folie44/README.md`. Hier zeigt der Katalog Vorder- und Rückseite, deshalb ist nichts ergänzt und `rueck.py` entfällt.

- `lage.py` legt beide Ansichten auf eine Arbeitsfläche. Die Kapuze ist im Rückenfoto anders hoch, deshalb gibt es dort eine eigene Höhenkurve (`YV`).
- `ras.py`: Ausschnitt mit Koordinatengitter zum Ablesen von Kanten, z. B. `python3 -I ras.py front x0 y0 x1 y1 k schritt`.
- `mess.py` misst beide Ansichten getrennt (`F`, `B`) und legt die Kapuze in `H` ab: `Al/Ar` Öffnungskante, `Bl/Br` Unterkante, `WL/WR` innerer Wulst, `HU` Unterkante hinten, `T` Bauchtasche.
- `druck.py` legt die für Folie 8 nachgezeichneten Motive per Bildabgleich auf dieses Foto (Deckung vorn 0,99, hinten 0,98).
- `haube.py`: Oberkante (`RIM`), Umriss und Unterkante liegen auf den gemessenen Fotokanten. Falten hinten kommen aus dem Rückenfoto. `_h.py` ist das Umbauskript von Folie 44 hierher und nur noch Nachweis.
- `form.py`: Unter der Kapuze reicht der Halsausschnitt tief, das Netz steht dort schräg. Die Tiefe wird deshalb auf einem gleichmäßigen Raster geglättet, sonst gibt es Treppen im Licht.
- `textur.py`: Kapuze vorn aus dem Vorderfoto, hinten aus dem Rückenfoto, je nach Sichtbarkeit (`vis.py`, `sg=-1` von hinten). Der Schlagschatten unter der Kapuzenkante ist eigens gezeichnet.
- `seite.py`: Kapuze nur von der Seite, hinten und vorn in Grau (schnell). Erst hier prüfen, ob der hintere Rand rund ist und keine Spitze bildet.
- Der Kapuzenschatten liegt auch auf dem Rückendruck: `textur.py` dunkelt `decal_back.png` je nach Abstand zur Kapuzenkante ab.
- `lupe.py`: graue Nahansicht einer Stelle (`python3 lupe.py winkel höhe x y z maßstab`).

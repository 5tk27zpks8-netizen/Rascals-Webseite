# Rascals Cloth

Quelle der lebendigen Kleidung an Kleiderstange und Cap-Wand
(`assets/rascals-cloth.js` im Theme).

- WebGL über [OGL](https://github.com/oframe/ogl) (Unlicense, keine Abhängigkeiten).
- Gebaut mit [esbuild](https://github.com/evanw/esbuild) (MIT), nur zum Bauen, nicht im Shop.

```sh
cd shopify-theme/cloth-src
npm install
npm run build
```

Das fertige `assets/rascals-cloth.js` ist eingecheckt; der Shop braucht keinen Build.

## Was passiert

- Jedes Teil wird als verformbares Gitter gezeichnet: leichte Wölbung,
  Schattierung, Stofffalten und ein weicher Schatten an der Wand.
- Wird die Liste gewischt oder die Seite gescrollt, pendelt das Teil um den
  Bügelhaken gegen die Bewegung und schwingt gedämpft aus.
- Beim senkrechten Scrollen kippt der Saum nach vorn, und die Haken hopsen
  kurz auf der Stange.
- Hover, Fokus und Auswahl werden als Federn nachgebaut. Bügel, Preisschild
  und Trefferfläche bleiben im DOM und folgen dem Stoff.
- Ohne WebGL, bei Bildern ohne CORS-Freigabe oder mit „Bewegung reduzieren“
  bleibt die bisherige CSS-Fassung unverändert aktiv.

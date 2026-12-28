/* Kleiderstange (sections/garment-rail.liquid).
   Klick auf ein Teil: es fliegt von der Stange in die Mitte (FLIP mit der
   Web Animations API), schwingt am Buegel aus, die Farb-Etiketten pendeln
   nach. Zurueck fliegt es an seinen Platz. */
(() => {
  const COLORS = {
    schwarz: '#15181d', black: '#15181d',
    navy: '#21254b', dunkelblau: '#21254b',
    'weiß': '#f7f7f5', weiss: '#f7f7f5', white: '#f7f7f5',
    rot: '#c8161a', red: '#c8161a',
    grau: '#8b929c', grey: '#8b929c', gray: '#8b929c', anthrazit: '#3b4048',
    blau: '#2451b2', blue: '#2451b2', 'royal': '#2451b2',
    'grün': '#2e6b3f', gruen: '#2e6b3f', green: '#2e6b3f',
    gelb: '#f0c419', yellow: '#f0c419',
    beige: '#d9c9a8', braun: '#6b4a2e', brown: '#6b4a2e', pink: '#e8a5c0', rosa: '#e8a5c0'
  };
  const COLOR_OPTION = /^(farbe|color|colour)$/i;
  const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function luminance(hex) {
    const n = parseInt(hex.slice(1), 16);
    const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2];
  }

  /* Weisser Rand oben im Produktfoto: Er wuerde das Teil unter dem Buegel
     schweben lassen. Eine kleine Kopie wird (mit CORS) zeilenweise
     gelesen; der Anteil leerer Zeilen oben wird als Versatz gespeichert.
     Liefert der Server kein CORS, bleibt alles wie es ist. */
  const trimCache = new Map();
  function topMargin(url) {
    if (!url) return Promise.resolve(0);
    if (trimCache.has(url)) return trimCache.get(url);
    const job = new Promise((resolve) => {
      const probe = new Image();
      probe.crossOrigin = 'anonymous';
      probe.onload = () => {
        try {
          const w = probe.naturalWidth, h = probe.naturalHeight;
          const canvas = document.createElement('canvas');
          canvas.width = w; canvas.height = h;
          const ctx = canvas.getContext('2d', { willReadFrequently: true });
          ctx.drawImage(probe, 0, 0);
          const data = ctx.getImageData(0, 0, w, h).data;
          // Nur die mittlere Haelfte: Kragen und Schultern liegen dort,
          // Markenlogos in den Bildecken nicht.
          const x0 = Math.floor(w * .25), x1 = Math.ceil(w * .75);
          for (let y = 0; y < h; y += 1) {
            let ink = 0;
            for (let x = x0; x < x1; x += 1) {
              const i = (y * w + x) * 4;
              if (data[i + 3] > 40 && (data[i] + data[i + 1] + data[i + 2]) / 3 < 228) ink += 1;
            }
            if (ink > (x1 - x0) * .03) { resolve(Math.min(y / w, .35)); return; }
          }
          resolve(0);
        } catch (error) { resolve(0); }
      };
      probe.onerror = () => resolve(0);
      probe.src = url;
    });
    trimCache.set(url, job);
    return job;
  }
  function applyTrim(img, url) {
    topMargin(url).then((ratio) => { if (ratio > .01) img.style.setProperty('--trim', ratio.toFixed(3)); });
  }

  function init(root) {
    if (root.dataset.garmentReady) return;
    root.dataset.garmentReady = 'true';
    let products = [];
    try { products = JSON.parse(root.querySelector('[data-garment-data]')?.textContent || '[]'); } catch (e) { return; }
    const stage = root.querySelector('[data-garment-stage]');
    const detail = root.querySelector('[data-garment-detail]');
    const figure = root.querySelector('[data-garment-figure]');
    const img = root.querySelector('[data-garment-img]');
    const tags = root.querySelector('[data-garment-tags]');
    const sizes = root.querySelector('[data-garment-sizes]');
    const title = root.querySelector('[data-garment-title]');
    const price = root.querySelector('[data-garment-price]');
    const variantInput = root.querySelector('[data-garment-variant]');
    const addButton = root.querySelector('[data-garment-add]');
    const link = root.querySelector('[data-garment-link]');
    const status = root.querySelector('[data-garment-status]');
    const form = root.querySelector('[data-garment-form]');
    if (!stage || !detail || !figure) return;

    let current = null;   // { index, product, opener, selected: [] }
    let busy = false;

    root.querySelectorAll('[data-trim-src]').forEach((rackImg) => applyTrim(rackImg, rackImg.dataset.trimSrc));

    const sourceRect = (opener) => opener.querySelector('.garment__body img').getBoundingClientRect();

    function flight(from, to) {
      // Bild-Rechteck "from" auf "to" abbilden, Bezugspunkt oben Mitte.
      // An der Stange ist das Teil seitlich gedreht und damit schmaler:
      // deshalb ueber die Hoehe skalieren und die Drehung mitnehmen.
      const dx = (from.left + from.width / 2) - (to.left + to.width / 2);
      const dy = from.top - to.top;
      const s = from.height / to.height;
      const turn = getComputedStyle(root).getPropertyValue('--turn').trim() || '0deg';
      return `translate(${dx}px, ${dy}px) scale(${s}) perspective(${1100 / s}px) rotateY(${turn})`;
    }

    // Lebendige Fassung (rascals-cloth.js): freigestelltes Bild und den an der
    // Stange gemessenen Sitz am Buegel uebernehmen. So steckt der Buegel auch
    // hier im Kleidungsstueck, und kein weisses Fotofeld verdeckt den Haken.
    let hook = null;
    function fitFromRack(opener) {
      const fit = opener.__clothFit;
      const hanger = figure.querySelector('.garment__hanger');
      if (!figure.classList.contains('is-cutout') || !fit || !hanger || !hanger.offsetWidth) return;
      const [nw, nh] = opener.__clothSize;
      const content = Math.min(img.offsetWidth, img.offsetHeight * (nw / nh));
      const scale = (fit.hanger * fit.scale * content) / hanger.offsetWidth;
      figure.style.setProperty('--hanger-scale', scale.toFixed(3));
      const top = fit.top * content;
      const now = img.offsetTop - hanger.offsetTop;
      img.style.setProperty('--cloth-up', `${(now - top).toFixed(1)}px`);
      img.style.setProperty('--cloth-dx', `${(fit.dx * content).toFixed(1)}px`);
      if (!hook) {
        hook = document.createElement('span');
        hook.className = 'garment-detail__hook';
        hook.setAttribute('aria-hidden', 'true');
        const svg = hanger.querySelector('svg').cloneNode(true);
        svg.querySelectorAll('path').forEach((path, i) => { if (i > 0) path.remove(); });
        hook.append(svg);
        figure.append(hook);
      }
    }

    function findVariant(selected) {
      return current.product.variants.find((v) => v.options.every((value, i) => value === selected[i]));
    }

    function update() {
      const variant = findVariant(current.selected);
      tags.querySelectorAll('.hang-tag').forEach((tag) => tag.setAttribute('aria-checked', String(tag.dataset.value === current.selected[tag.dataset.option * 1])));
      sizes.querySelectorAll('.size-pill').forEach((pill) => {
        const i = pill.dataset.option * 1;
        pill.setAttribute('aria-checked', String(pill.dataset.value === current.selected[i]));
        const probe = current.selected.slice(); probe[i] = pill.dataset.value;
        const match = current.product.variants.find((v) => v.options.every((value, k) => value === probe[k]));
        pill.dataset.unavailable = String(!match || !match.available);
      });
      price.textContent = variant ? variant.price : '';
      variantInput.value = variant ? variant.id : '';
      const label = addButton.querySelector('span');
      if (!variant || !variant.available) { addButton.disabled = true; label.textContent = 'Ausverkauft'; }
      else { addButton.disabled = false; label.textContent = 'In den Warenkorb'; }
      status.textContent = '';
    }

    function choose(option, value) { current.selected[option] = value; update(); }

    function build(product) {
      const first = product.variants.find((v) => v.available) || product.variants[0];
      current.selected = first ? first.options.slice() : [];
      tags.innerHTML = ''; sizes.innerHTML = '';
      product.options.forEach((name, option) => {
        const values = [...new Set(product.variants.map((v) => v.options[option]))];
        if (values.length < 2 && !COLOR_OPTION.test(name)) return; // "Default Title" u. a.
        if (COLOR_OPTION.test(name)) {
          tags.setAttribute('aria-label', name);
          values.forEach((value, n) => {
            const wrap = document.createElement('span');
            wrap.className = 'hang-tag-wrap';
            wrap.style.setProperty('--n', n);
            const tag = document.createElement('button');
            tag.type = 'button';
            tag.className = 'hang-tag';
            tag.setAttribute('role', 'radio');
            tag.dataset.option = option; tag.dataset.value = value;
            const hex = COLORS[value.trim().toLowerCase()];
            if (hex) { tag.style.setProperty('--tag', hex); tag.style.setProperty('--tag-ink', luminance(hex) > .45 ? '#21254b' : '#fff'); }
            tag.innerHTML = '<span class="hang-tag__string" aria-hidden="true"></span>';
            tag.append(document.createTextNode(value));
            tag.setAttribute('aria-label', `${name}: ${value}`);
            tag.addEventListener('click', () => { choose(option, value); wrap.classList.remove('is-swinging'); void wrap.offsetWidth; if (!reduceMotion()) wrap.classList.add('is-swinging'); });
            wrap.append(tag); tags.append(wrap);
          });
        } else {
          sizes.setAttribute('aria-label', name);
          values.forEach((value) => {
            const pill = document.createElement('button');
            pill.type = 'button'; pill.className = 'size-pill';
            pill.setAttribute('role', 'radio');
            pill.dataset.option = option; pill.dataset.value = value;
            pill.textContent = value;
            pill.addEventListener('click', () => choose(option, value));
            sizes.append(pill);
          });
        }
      });
      title.textContent = product.title;
      link.href = product.url;
      img.alt = product.title;
      update();
    }

    // Die Buehne waechst mit der Detailansicht und schrumpft danach wieder.
    function resize(before) {
      const after = stage.offsetHeight;
      if (reduceMotion() || Math.abs(after - before) < 2) return;
      stage.animate([{ height: `${before}px` }, { height: `${after}px` }], { duration: 380, easing: 'cubic-bezier(.2,.8,.2,1)' });
    }

    async function open(index, opener) {
      if (busy || current) return;
      const product = products[index];
      if (!product) return;
      busy = true;
      current = { index, product, opener, selected: [] };
      build(product);
      const from = sourceRect(opener);
      // Das Original verschwindet sofort, sonst haengt das Teil kurz doppelt da.
      opener.classList.add('is-away');
      img.style.removeProperty('--trim');
      img.style.removeProperty('--cloth-up');
      img.style.removeProperty('--cloth-dx');
      figure.style.removeProperty('--hanger-scale');
      const rackImg = opener.querySelector('.garment__body img');
      const cutout = opener.__clothUrl && opener.__clothSize && opener.__clothFit;
      figure.classList.toggle('is-cutout', Boolean(cutout));
      if (cutout) {
        [img.width, img.height] = opener.__clothSize;
        img.src = opener.__clothUrl;
      } else {
        const rackTrim = rackImg?.style.getPropertyValue('--trim');
        if (rackTrim) img.style.setProperty('--trim', rackTrim);
        img.width = product.w || 1000;
        img.height = product.h || 1000;
        img.src = product.image;
      }
      const before = stage.offsetHeight;
      detail.hidden = false;
      stage.classList.add('is-open');
      fitFromRack(opener);
      resize(before);
      if (img.decode) { try { await img.decode(); } catch (e) { /* Bild laedt weiter */ } }
      const to = img.getBoundingClientRect();
      if (!reduceMotion() && to.width) {
        await figure.animate([{ transform: flight(from, to) }, { transform: 'translate(0, 0) scale(1) perspective(1100px) rotateY(0deg)' }], { duration: 650, easing: 'cubic-bezier(.2,.8,.2,1)' }).finished.catch(() => {});
        figure.classList.add('is-swinging');
        tags.querySelectorAll('.hang-tag-wrap').forEach((wrap) => wrap.classList.add('is-swinging'));
      }
      title.focus({ preventScroll: true });
      busy = false;
    }

    async function close() {
      if (busy || !current) return;
      busy = true;
      const { opener } = current;
      figure.classList.remove('is-swinging');
      stage.classList.add('is-closing');
      const to = sourceRect(opener);
      const from = img.getBoundingClientRect();
      stage.classList.remove('is-open');
      if (!reduceMotion() && from.width) {
        await figure.animate([{ transform: 'translate(0, 0) scale(1) perspective(1100px) rotateY(0deg)' }, { transform: flight(to, from) }], { duration: 520, easing: 'cubic-bezier(.4,0,.2,1)' }).finished.catch(() => {});
      }
      const before = stage.offsetHeight;
      detail.hidden = true;
      stage.classList.remove('is-closing');
      // Erst jetzt, im selben Frame, wieder an die Stange: ohne Einblenden.
      opener.style.transition = 'none';
      opener.classList.remove('is-away');
      void opener.offsetWidth;
      opener.style.transition = '';
      resize(before);
      current = null;
      busy = false;
      opener.focus({ preventScroll: true });
    }

    root.querySelectorAll('[data-garment-open]').forEach((opener) => {
      opener.addEventListener('click', () => open(Number(opener.dataset.garmentOpen), opener));
    });
    root.querySelector('[data-garment-close]')?.addEventListener('click', close);
    root.addEventListener('keydown', (event) => { if (event.key === 'Escape' && current) close(); });

    form?.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!variantInput.value || addButton.disabled) return;
      const label = addButton.querySelector('span');
      addButton.disabled = true; label.textContent = '…';
      try {
        const root_url = window.Shopify?.routes?.root || '/';
        const response = await fetch(`${root_url}cart/add.js`, { method: 'POST', headers: { Accept: 'application/json' }, body: new FormData(form) });
        if (!response.ok) throw new Error('cart');
        const cart = await (await fetch(`${root_url}cart.js`)).json();
        document.querySelectorAll('[data-cart-count]').forEach((count) => { count.textContent = cart.item_count; });
        status.textContent = 'Liegt im Warenkorb.';
      } catch (error) {
        status.textContent = 'Das hat nicht geklappt. Bitte noch einmal versuchen.';
      }
      label.textContent = 'In den Warenkorb';
      addButton.disabled = false;
    });
  }

  const start = () => document.querySelectorAll('[data-garment-rail]').forEach(init);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  document.addEventListener('shopify:section:load', (event) => event.target.querySelectorAll('[data-garment-rail]').forEach(init));
})();

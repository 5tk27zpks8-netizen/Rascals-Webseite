/* Showroom (sections/collection-showroom.liquid).
   Ein Klick auf ein Teil an Stange oder Wand laesst im Produktraster
   darunter nur noch dieses Produkt stehen. Ohne JavaScript sind die Teile
   normale Links zum Produkt, und das Raster bleibt vollstaendig. */
(() => {
  const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const PARAM = 'teil';

  /* Ein Blick auf eine kleine Kopie des Fotos (per CORS):
     - clean: Ist der Rand hell? Screenshots mit schwarzen Balken oder
       graue Fotos wuerden auf der Wand als Kasten stehen -> aussortieren.
     - trim:  Wie viel weisser Rand liegt oben? So sitzt das Teil direkt am
       Buegel oder Haken, statt darunter zu schweben.
     Ohne CORS bleibt alles, wie es ist (clean, kein Versatz). */
  const cache = new Map();
  function inspect(url) {
    if (!url) return Promise.resolve({ clean: true, trim: 0 });
    if (cache.has(url)) return cache.get(url);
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
          const light = (x, y) => {
            const i = (y * w + x) * 4;
            return data[i + 3] < 40 || (data[i] + data[i + 1] + data[i + 2]) / 3 > 232;
          };
          // Rand: aeussere 3 % rundherum.
          const b = Math.max(2, Math.round(Math.min(w, h) * .03));
          let edge = 0, edgeLight = 0;
          for (let x = 0; x < w; x += 1) for (let y = 0; y < b; y += 1) { edge += 2; edgeLight += light(x, y) + light(x, h - 1 - y); }
          for (let y = 0; y < h; y += 1) for (let x = 0; x < b; x += 1) { edge += 2; edgeLight += light(x, y) + light(w - 1 - x, y); }
          const clean = edgeLight / edge > .9;
          // Oberkante der Ware in der mittleren Haelfte (Markenlogos in den Ecken zaehlen nicht).
          const x0 = Math.floor(w * .25), x1 = Math.ceil(w * .75);
          let trim = 0;
          for (let y = 0; y < h; y += 1) {
            let ink = 0;
            for (let x = x0; x < x1; x += 1) if (!light(x, y)) ink += 1;
            if (ink > (x1 - x0) * .03) { trim = Math.min(y / w, .35); break; }
          }
          resolve({ clean, trim });
        } catch (error) { resolve({ clean: true, trim: 0 }); }
      };
      probe.onerror = () => resolve({ clean: true, trim: 0 });
      probe.src = url;
    });
    cache.set(url, job);
    return job;
  }

  function init(root) {
    if (root.dataset.srReady) return;
    root.dataset.srReady = '1';
    const picks = [...root.querySelectorAll('[data-sr-pick]')];
    const status = root.querySelector('[data-sr-status]');
    const current = root.querySelector('[data-sr-current]');
    const live = root.querySelector('[data-sr-live]');
    const reset = root.querySelector('[data-sr-reset]');
    const grid = document.querySelector('.product-grid--collection');
    const cards = grid ? [...grid.querySelectorAll('[data-product-handle]')] : [];
    const extras = [...document.querySelectorAll('.collection-main .pagination, .collection-empty')];
    const countEl = document.querySelector('.collection-head__count');
    const countText = countEl ? countEl.textContent : '';
    let picked = null;
    let leaveTimer = 0;

    // Fotos pruefen: unpassende raus, der Rest an den Buegel/Haken.
    picks.forEach((pick) => {
      const img = pick.querySelector('img[data-sr-probe]');
      if (!img) return;
      inspect(img.dataset.srProbe).then(({ clean, trim }) => {
        if (!clean) {
          pick.closest('[data-sr-item]').hidden = true;
          root.querySelectorAll('[data-sr-zone]').forEach((zone) => {
            zone.hidden = !zone.querySelector('[data-sr-item]:not([hidden])');
          });
          return;
        }
        if (trim) img.style.setProperty('--trim', trim.toFixed(4));
      });
    });

    function showCards(handle) {
      window.clearTimeout(leaveTimer);
      const keep = (card) => !handle || card.dataset.productHandle === handle;
      const leaving = cards.filter((card) => !keep(card) && !card.classList.contains('is-sr-hidden'));
      const entering = cards.filter((card) => keep(card));
      const finish = () => {
        leaving.forEach((card) => { card.classList.remove('is-sr-leaving'); card.classList.add('is-sr-hidden'); });
        entering.forEach((card, i) => {
          const wasHidden = card.classList.contains('is-sr-hidden');
          card.classList.remove('is-sr-hidden', 'is-sr-leaving', 'is-sr-entering');
          if (!reduceMotion() && (wasHidden || handle)) {
            card.style.setProperty('--sr-i', handle ? 0 : Math.min(i, 8));
            void card.offsetWidth;
            card.classList.add('is-sr-entering');
          }
        });
        extras.forEach((el) => { el.hidden = Boolean(handle); });
        if (countEl) countEl.textContent = handle ? '1 PRODUKT' : countText;
        if (handle && entering[0]) {
          const box = entering[0].getBoundingClientRect();
          if (box.bottom > window.innerHeight || box.top < 0) entering[0].scrollIntoView({ behavior: reduceMotion() ? 'auto' : 'smooth', block: 'nearest' });
        }
      };
      if (reduceMotion() || !leaving.length) { finish(); return; }
      leaving.forEach((card) => card.classList.add('is-sr-leaving'));
      leaveTimer = window.setTimeout(finish, 160);
    }

    function setUrl(handle) {
      const url = new URL(window.location.href);
      if (handle) url.searchParams.set(PARAM, handle); else url.searchParams.delete(PARAM);
      window.history.replaceState(window.history.state, '', url);
    }

    function select(pick, { scroll = true } = {}) {
      const handle = pick ? pick.dataset.srPick : null;
      if (handle && !cards.some((card) => card.dataset.productHandle === handle)) {
        // Steht das Produkt nicht auf dieser Seite des Rasters, direkt hin.
        window.location.href = pick.href;
        return;
      }
      picked = handle ? pick : null;
      picks.forEach((p) => {
        const on = p === picked;
        p.classList.toggle('is-picked', on);
        p.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      root.classList.toggle('has-pick', Boolean(picked));
      if (picked) {
        // Auf schmalen Schirmen wischt die Reihe zum gewaehlten Teil.
        const list = picked.closest('.showroom__list');
        const item = picked.closest('[data-sr-item]');
        if (list && item && list.scrollWidth > list.clientWidth) {
          const l = list.getBoundingClientRect(), r = item.getBoundingClientRect();
          list.scrollTo({ left: list.scrollLeft + (r.left - l.left) - (list.clientWidth - r.width) / 2, behavior: reduceMotion() ? 'auto' : 'smooth' });
        }
      }
      status.hidden = !picked;
      if (picked) current.textContent = picked.dataset.srTitle;
      live.textContent = picked ? `Nur noch ${picked.dataset.srTitle} im Raster.` : 'Alle Produkte werden wieder gezeigt.';
      if (scroll) setUrl(handle);
      showCards(handle);
    }

    if (!cards.length) return; // Kein Raster auf der Seite: die Teile bleiben Links.

    picks.forEach((pick) => {
      pick.setAttribute('role', 'button');
      pick.setAttribute('aria-pressed', 'false');
      pick.addEventListener('click', (event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.button === 1) return; // neuer Tab bleibt moeglich
        event.preventDefault();
        select(pick === picked ? null : pick);
      });
      pick.addEventListener('keydown', (event) => {
        if (event.key === ' ') { event.preventDefault(); select(pick === picked ? null : pick); }
      });
    });
    reset?.addEventListener('click', () => {
      const back = picked;
      select(null);
      back?.focus({ preventScroll: true });
    });
    root.addEventListener('keydown', (event) => { if (event.key === 'Escape' && picked) { const back = picked; select(null); back.focus({ preventScroll: true }); } });

    const start = new URL(window.location.href).searchParams.get(PARAM);
    if (start) {
      const pick = picks.find((p) => p.dataset.srPick === start);
      if (pick) select(pick, { scroll: false });
    }
  }

  const boot = () => document.querySelectorAll('[data-showroom]').forEach(init);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  document.addEventListener('shopify:section:load', boot);
})();

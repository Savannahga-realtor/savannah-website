/* Neighborhood guide map: one pin per neighborhood card, synced with the zone filter buttons.
   Uses Google Maps when #hoodMap has a data-gkey; falls back to Leaflet + OpenStreetMap if Google can't load. */
{
  const el = document.getElementById('hoodMap');
  const wrap = el && el.closest('.hmap');
  if (el) {
    // approximate center of each neighborhood, keyed by the card's name
    const COORDS = {
      'Historic District': [32.0770, -81.0925],
      'Starland District': [32.0568, -81.0990],
      'Ardsley Park': [32.0425, -81.0930],
      'Victorian District': [32.0625, -81.0970],
      'Parkside': [32.0385, -81.0790],
      'Live Oak': [32.0545, -81.0725],
      'Baldwin Park': [32.0525, -81.0885],
      'Isle of Hope': [31.9800, -81.0560],
      'Wilmington Island': [32.0040, -80.9740],
      'Windsor Forest': [31.9760, -81.1380],
      'Coffee Bluff': [31.9400, -81.1505],
      'Georgetown': [31.9830, -81.2200],
      'Pooler': [32.1155, -81.2470],
      'Richmond Hill': [31.9383, -81.3034],
      'Tybee Island': [32.0010, -80.8460],
      'Habersham Woods / Kensington Park': [32.0245, -81.1035]
    };
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const touch = matchMedia('(pointer: coarse)').matches;
    const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    const text = (tag, cls, s) => { const n = document.createElement(tag); n.className = cls; n.textContent = s; return n; };

    // ---- read the neighborhoods from the cards
    const items = [];
    document.querySelectorAll('.hood-card').forEach(card => {
      const nm = ((card.querySelector('.card-name') || {}).textContent || '').trim();
      const ll = COORDS[nm];
      if (!ll) return;
      if (!card.id) card.id = 'hood-' + slug(nm);
      items.push({
        card, nm, ll, zone: card.dataset.zone,
        zip: ((card.querySelector('.card-zip') || {}).textContent || '').trim(),
        price: ((card.querySelector('.card-price') || {}).textContent || '').trim()
      });
    });

    // popup content, shared by both map engines
    const popupBody = (it, close) => {
      const box = document.createElement('div');
      box.className = 'hm-pop';
      box.append(text('p', 'hm-zip', it.zip), text('h3', 'hm-name', it.nm));
      if (it.price) box.append(text('p', 'hm-price', it.price));
      const a = text('a', 'hm-go', 'See the neighborhood guide');
      a.href = '#' + it.card.id;
      a.addEventListener('click', e => {
        e.preventDefault();
        close();
        it.card.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
        it.card.classList.add('flash');
        setTimeout(() => it.card.classList.remove('flash'), 1800);
      });
      box.append(a);
      return box;
    };

    // wire the cards' "Map" buttons and the zone filter to whichever engine starts
    let engine = null;
    const start = eng => {
      engine = eng;
      items.forEach(it => {
        it.h = eng.add(it);
        if (it.btn) return;
        it.btn = document.createElement('button');
        it.btn.type = 'button';
        it.btn.className = 'map-btn';
        it.btn.setAttribute('aria-label', 'Show ' + it.nm + ' on the map');
        it.btn.innerHTML = '<svg class="ic" aria-hidden="true"><use href="#i-pin"/></svg><span>Map</span>';
        it.btn.addEventListener('click', () => {
          wrap.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
          engine.show(it, true);
          engine.focus(it);
        });
        const head = it.card.querySelector('.card-header');
        if (head) head.append(it.btn);
      });
      eng.fit(items);
    };
    let zoneNow = 'all';
    const orig = window.filterCards;
    if (typeof orig === 'function') {
      window.filterCards = function (zone, btn) {
        orig(zone, btn);
        zoneNow = zone;
        if (!engine) return;
        engine.close();
        const shown = items.filter(it => zone === 'all' || it.zone === zone);
        items.forEach(it => engine.show(it, shown.includes(it)));
        engine.fit(shown);
      };
    }

    // ---- Leaflet + OpenStreetMap (fallback)
    const loadLeaflet = () => new Promise((ok, fail) => {
      if (window.L) return ok();
      const css = document.createElement('link');
      css.rel = 'stylesheet';
      css.href = el.dataset.leafletCss || 'css/leaflet.css';
      document.head.prepend(css);
      const s = document.createElement('script');
      s.src = el.dataset.leafletJs || 'js/leaflet.js';
      s.onload = ok; s.onerror = fail;
      document.body.append(s);
    });
    const leaflet = () => {
      el.innerHTML = '';
      const map = L.map(el, {
        scrollWheelZoom: false, dragging: !touch,
        zoomSnap: 0.5, minZoom: 9, maxZoom: 17,
        maxBounds: [[31.6, -81.7], [32.4, -80.5]]
      });
      el.classList.add('is-osm');
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }).addTo(map);
      map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
      new ResizeObserver(() => map.invalidateSize()).observe(el);
      start({
        add(it) {
          const icon = L.divIcon({ className: 'hm-pin', html: '<span></span>', iconSize: [24, 24], iconAnchor: [12, 12], popupAnchor: [0, -12] });
          const m = L.marker(it.ll, { icon, title: it.nm, alt: it.nm, riseOnHover: true }).addTo(map);
          m.bindPopup(popupBody(it, () => map.closePopup()), { maxWidth: 260, autoPanPadding: [24, 24] });
          if (!touch) m.bindTooltip(it.nm, { direction: 'top', offset: [0, -12] });
          m.on('popupopen', () => m.getElement() && m.getElement().classList.add('on'));
          m.on('popupclose', () => m.getElement() && m.getElement().classList.remove('on'));
          return m;
        },
        show(it, on) {
          if (on && !map.hasLayer(it.h)) it.h.addTo(map);
          if (!on && map.hasLayer(it.h)) map.removeLayer(it.h);
        },
        fit(list) {
          if (list.length) map.fitBounds(L.latLngBounds(list.map(i => i.ll)), { padding: [40, 40], maxZoom: 14 });
        },
        focus(it) {
          map.flyTo(it.ll, 14, { duration: reduce ? 0 : 0.8 });
          setTimeout(() => it.h.openPopup(), reduce ? 0 : 850);
        },
        close() { map.closePopup(); }
      });
    };
    let fellBack = false;
    const fallback = () => {
      if (fellBack) return;
      fellBack = true;
      items.forEach(it => { if (it.h && it.h.setMap) it.h.setMap(null); });
      engine = null;
      loadLeaflet().then(() => {
        leaflet();
        if (zoneNow !== 'all' && window.filterCards) {
          const b = [...document.querySelectorAll('.filter-btn')].find(x => x.classList.contains('active'));
          window.filterCards(zoneNow, b);
        }
      }).catch(() => wrap.remove());
    };

    // ---- Google Maps
    const DARK = [
      { elementType: 'geometry', stylers: [{ color: '#1d1a1b' }] },
      { elementType: 'labels.text.fill', stylers: [{ color: '#9a908a' }] },
      { elementType: 'labels.text.stroke', stylers: [{ color: '#131011' }] },
      { elementType: 'labels.icon', stylers: [{ visibility: 'off' }] },
      { featureType: 'administrative', elementType: 'geometry.stroke', stylers: [{ color: '#3a3334' }] },
      { featureType: 'administrative.land_parcel', stylers: [{ visibility: 'off' }] },
      { featureType: 'poi', stylers: [{ visibility: 'off' }] },
      { featureType: 'poi.park', elementType: 'geometry', stylers: [{ visibility: 'on' }, { color: '#1f261c' }] },
      { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#2d2829' }] },
      { featureType: 'road', elementType: 'labels.text.fill', stylers: [{ color: '#7d746f' }] },
      { featureType: 'road.arterial', elementType: 'geometry', stylers: [{ color: '#383132' }] },
      { featureType: 'road.highway', elementType: 'geometry', stylers: [{ color: '#463c3d' }] },
      { featureType: 'road.highway', elementType: 'geometry.stroke', stylers: [{ color: '#2d2829' }] },
      { featureType: 'transit', stylers: [{ visibility: 'off' }] },
      { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#0c1519' }] },
      { featureType: 'water', elementType: 'labels.text.fill', stylers: [{ color: '#4d5c62' }] }
    ];
    const google_ = () => {
      const g = window.google.maps;
      el.classList.add('is-google');
      const map = new g.Map(el, {
        center: { lat: 32.02, lng: -81.1 }, zoom: 11, minZoom: 9, maxZoom: 17,
        styles: DARK, backgroundColor: '#131011',
        disableDefaultUI: true, zoomControl: true, clickableIcons: false,
        gestureHandling: 'cooperative',
        restriction: { latLngBounds: { north: 32.4, south: 31.6, west: -81.7, east: -80.5 } }
      });

      // a pin is a real button, placed by an OverlayView
      class Pin extends g.OverlayView {
        constructor(it) {
          super();
          this.it = it;
          this.pos = new g.LatLng(it.ll[0], it.ll[1]);
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'hm-pin hm-g';
          b.title = it.nm;
          b.setAttribute('aria-label', it.nm + ' on the map');
          b.innerHTML = '<span></span>';
          b.addEventListener('click', e => { e.stopPropagation(); pop.open(it); });
          g.OverlayView.preventMapHitsAndGesturesFrom(b);
          this.div = b;
        }
        onAdd() { this.getPanes().overlayMouseTarget.append(this.div); }
        draw() {
          const p = this.getProjection().fromLatLngToDivPixel(this.pos);
          if (p) { this.div.style.left = p.x + 'px'; this.div.style.top = p.y + 'px'; }
        }
        onRemove() { this.div.remove(); }
      }

      // one shared popup, drawn above the pin
      class Pop extends g.OverlayView {
        constructor() {
          super();
          this.div = document.createElement('div');
          this.div.className = 'hm-gpop';
          this.div.setAttribute('role', 'dialog');
          g.OverlayView.preventMapHitsAndGesturesFrom(this.div);
          this.it = null;
        }
        open(it) {
          this.close();
          this.it = it;
          const x = document.createElement('button');
          x.type = 'button'; x.className = 'hm-x'; x.setAttribute('aria-label', 'Close'); x.textContent = '×';
          x.addEventListener('click', () => this.close());
          this.div.replaceChildren(x, popupBody(it, () => this.close()));
          this.div.setAttribute('aria-label', it.nm);
          this.pos = it.h.pos;
          it.h.div.classList.add('on');
          this.setMap(map);
          requestAnimationFrame(() => this.nudge());
        }
        nudge() {   // pan just enough to keep the popup inside the map
          const r = this.div.getBoundingClientRect(), m = el.getBoundingClientRect(), pad = 14;
          let dx = 0, dy = 0;
          if (r.left < m.left + pad) dx = r.left - m.left - pad;
          else if (r.right > m.right - pad) dx = r.right - m.right + pad;
          if (r.top < m.top + pad) dy = r.top - m.top - pad;
          if (dx || dy) map.panBy(dx, dy);
        }
        close() {
          if (this.it && this.it.h) this.it.h.div.classList.remove('on');
          this.it = null;
          this.setMap(null);
        }
        onAdd() { this.getPanes().floatPane.append(this.div); }
        draw() {
          const p = this.getProjection().fromLatLngToDivPixel(this.pos);
          if (p) { this.div.style.left = p.x + 'px'; this.div.style.top = p.y + 'px'; }
        }
        onRemove() { this.div.remove(); }
      }
      const pop = new Pop();
      map.addListener('click', () => pop.close());
      el.addEventListener('keydown', e => { if (e.key === 'Escape') pop.close(); });

      start({
        add(it) { const p = new Pin(it); p.setMap(map); return p; },
        show(it, on) { it.h.setMap(on ? map : null); if (!on && pop.it === it) pop.close(); },
        fit(list) {
          if (!list.length) return;
          const b = new g.LatLngBounds();
          list.forEach(i => b.extend({ lat: i.ll[0], lng: i.ll[1] }));
          map.fitBounds(b, 40);
          g.event.addListenerOnce(map, 'idle', () => { if (map.getZoom() > 14) map.setZoom(14); });
        },
        focus(it) {
          map.setZoom(14);
          map.panTo({ lat: it.ll[0], lng: it.ll[1] });
          setTimeout(() => pop.open(it), reduce ? 0 : 400);
        },
        close() { pop.close(); }
      });
    };

    const key = el.dataset.gkey;
    if (!key) fallback();
    else {
      // Google calls this if the key is rejected (wrong site, billing off, API not enabled)
      window.gm_authFailure = () => { el.classList.remove('is-google'); el.innerHTML = ''; fallback(); };
      const timer = setTimeout(fallback, 10000);
      window.__hoodMapReady = () => {
        clearTimeout(timer);
        if (fellBack) return;
        try { google_(); } catch (err) { fallback(); }
      };
      const s = document.createElement('script');
      s.src = 'https://maps.googleapis.com/maps/api/js?key=' + encodeURIComponent(key) + '&v=weekly&loading=async&callback=__hoodMapReady';
      s.async = true;
      s.onerror = () => { clearTimeout(timer); fallback(); };
      document.head.append(s);
    }
  }
}

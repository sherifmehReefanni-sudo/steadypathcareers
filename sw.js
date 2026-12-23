/* Steady Path Careers service worker. Pages: network first, offline fallback; page cache keys drop the query string so sign-in tokens never land in Cache Storage, and a page opened with ?t= or ?k= is not stored at all. Assets: cache first. Backend calls (Apps Script or Supabase, both on other hosts) are never touched, so no client data is ever cached. assets/backend.js (the backend address) always comes from the network first. */
var V = 'sp-20261223road';
var ASSETS = ['/', '/offline.html', '/assets/site.js?v=sp-20261223road', '/assets/road-pages.css?v=sp-20261223road', '/assets/road-pages.js?v=sp-20261223road', '/assets/fx.js?v=20261024d', '/assets/resume-read.js?v=sp-20261209r3a', '/assets/intake2.js?v=sp-20261223road', '/assets/backend.js', '/assets/favicon.svg', '/img/icon-192.png', '/manifest.webmanifest', '/assets/start.css?v=sp-20261223road'];
/* r43: '/' is precached, so the home page opens offline after one visit (stored under its path, the key navigations look up). Nothing under /media/ is ever precached. */
/* r26: new logo. Install fetches every file above past the browser's HTTP cache (cache: 'reload'), so the new mark and icons arrive fresh. */
/* the portal's app shell: the page and its two files (Nov 15, 2026: one portal-app.css and one portal-app.js replace the round
   files). Never client data: the API is cross-origin and never touched. */
ASSETS = ASSETS.concat(['/portal/', '/assets/portal-app.css?v=sp-20261223road', '/assets/portal-app.js?v=sp-20261223road']);
/* the pictures behind Sam in the portal: the two an offline portal needs (the open road: sign in, opening, offline), by day, wide and tall */
ASSETS = ASSETS.concat(['/img/portal/place-road-side.webp?v=sp-20261223road', '/img/portal/place-road-band.webp?v=sp-20261223road']);
/* Sam live: the script and the stills. His 3D files (assets/sam3d.js and sam3d.bin, about 660 KB) are never precached: a page fetches them when he is near the screen, and the asset rule below then keeps them */
ASSETS = ASSETS.concat(['/assets/sam-live.css?v=sp-20261223road', '/assets/sam-live.js?v=sp-20261223road', '/img/sam/3d/sam-rest.webp?v=sp-20261223road']);
/* the home page: its styles, script, fonts and first picture. The live road (assets/road.js, about 18 KB) comes with Sam's 3D files, only where a device can draw it */
ASSETS = ASSETS.concat(['/assets/home.css?v=sp-20261223road', '/assets/home.js?v=sp-20261223road', '/assets/fonts/overpass-600.woff2', '/assets/fonts/overpass-800.woff2', '/assets/fonts/abril-fatface.woff2', '/img/road/1-start.webp?v=sp-20261223road', '/img/road/1-start-tall.webp?v=sp-20261223road']);
/* the portal's data files (r44 client tools, r45 training and benefits finder) and Sam */
ASSETS = ASSETS.concat(['/assets/data/followup-scripts.json', '/assets/data/interview-bank.json', '/img/sam/3d/sam-cheer.webp?v=sp-20261223road', '/img/sam/3d/sam-wave.webp?v=sp-20261223road', '/img/sam/3d/sam-think.webp?v=sp-20261223road', '/img/sam/3d/sam-check.webp?v=sp-20261223road', '/assets/data/training-finder.json']);
/* r38: the How we check every job page */
ASSETS = ASSETS.concat(['/how-we-check/']);
self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(V).then(function (c) { return c.addAll(ASSETS.map(function (u) { return new Request(u, { cache: 'reload' }); })); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== V; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== location.origin) return; // never intercept the API or fonts
  if (url.pathname.indexOf('/media/') === 0) return; // r41: video and captions go straight to the network (range requests are never cached)
  var tok = url.searchParams.has('t') || url.searchParams.has('k'); // round 18: a URL with a sign-in token or link key is never stored
  if (tok && req.mode !== 'navigate') return;
  if (req.mode === 'navigate') {
    var key = url.origin + url.pathname; // no query string: tokens (?t=) and flags are never cached
    e.respondWith(fetch(req).then(function (res) {
      if (res && res.ok && !tok) { var copy = res.clone(); caches.open(V).then(function (c) { c.put(key, copy); }); }
      return res;
    }).catch(function () {
      return caches.match(key).then(function (hit) { return hit || caches.match('/offline.html'); });
    }));
    return;
  }
  /* data files (testimonials, pay data) always come from the network, so a change or a withdrawn quote shows on the next visit */
  if (/\.json$/i.test(url.pathname)) { e.respondWith(fetch(req).catch(function () { return caches.match(req); })); return; }
  /* the backend address (assets/backend.js, no ?v=): network first, so the cutover flip reaches every page on its next load; each
     fresh copy replaces the stored one, so offline the portal keeps the newest address, not the one from install */
  if (url.pathname === '/assets/backend.js') {
    e.respondWith(fetch(req).then(function (res) {
      if (res && res.ok) { var copy = res.clone(); caches.open(V).then(function (c) { c.put('/assets/backend.js', copy); }); }
      return res;
    }).catch(function () { return caches.match('/assets/backend.js'); }));
    return;
  }
  e.respondWith(caches.match(req).then(function (hit) {
    if (hit) return hit;
    return fetch(req).then(function (res) {
      if (res && res.ok) { var copy = res.clone(); caches.open(V).then(function (c) { c.put(req, copy); }); }
      return res;
    });
  }));
});

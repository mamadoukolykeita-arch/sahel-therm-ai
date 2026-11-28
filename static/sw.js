// Service worker minimal pour l'installation sur téléphone.
// Il ne met PAS en cache les fichiers JavaScript de Streamlit : cela cassait
// le chargement des modules dynamiques (Slider, Radio, Metric...).
const CACHE = 'sahel-therm-v2';
const SHELL = ['/app/static/manifest.webmanifest', '/app/static/icon-192.png', '/app/static/icon-512.png'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(SHELL))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (url.pathname === '/app/static/manifest.webmanifest' || url.pathname.startsWith('/app/static/icon-')) {
    event.respondWith(caches.match(event.request).then((hit) => hit || fetch(event.request)));
  }
  // Tout le reste (Streamlit, _stcore, données) est géré normalement par le navigateur.
});

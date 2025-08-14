const CACHE_NAME = 'kamertemperatuur-cache-v1';
const urlsToCache = [
  '/',
  '/index.html',
  '/manifest.json',
  // Voeg eventueel andere assets toe
];

// Installatie van de service worker
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        console.log('Cache geopend');
        return cache.addAll(urlsToCache);
      })
  );
});

// Intercepteer fetch requests
self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request)
      .then((response) => {
        return response || fetch(event.request);
      })
  );
});

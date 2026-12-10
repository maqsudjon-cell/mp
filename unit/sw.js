const CACHE = 'yodla-app-v3';
const CORE = [
  './', './index.html', './app.css', './app.js', './hikoya.css', './hikoya.js', './hikoya-data.js', './manifest.webmanifest',
  './assets/unit-M36XMUG4.js', './assets/unit-DUs8fYy1.css',
  './unit-1-2-3-4-5.pdf', './unit-1-2-3.txt',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-maskable-512.png', './icons/apple-touch-icon.png'
];
const GREETINGS = ['france', 'india', 'japan', 'maori', 'philippines', 'russia', 'thai', 'tibet'];
const ASSETS = CORE.concat(GREETINGS.flatMap(name => [`./greetings/${name}.jpg`, `./greetings/${name}-sq.jpg`]));

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('yodla-app-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).then(response => {
      if (response.ok) caches.open(CACHE).then(cache => cache.put('./index.html', response.clone()));
      return response;
    }).catch(() => caches.match('./index.html')));
    return;
  }
  event.respondWith(caches.match(request, { ignoreSearch: true }).then(cached => cached || fetch(request).then(response => {
    if (response.ok) caches.open(CACHE).then(cache => cache.put(request, response.clone()));
    return response;
  })));
});

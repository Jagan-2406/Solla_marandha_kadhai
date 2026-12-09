const CACHE_NAME = 'tamil-nlp-v3';
const ASSETS_TO_CACHE = [
  '/',
  '/vocabulary',
  '/dialogues',
  '/quiz',
  '/grammar',
  '/saved',
  '/chatbot',
  '/story',
  '/conversation',
  '/pronunciation',
  '/debate',
  '/writing',
  '/literature',
  '/emotion',
  '/avatar',
  '/battle',
  '/revision',
  '/profile_dashboard',
  '/learning_path',
  '/heatmap',
  '/daily_goals',
  '/teacher',
  '/static/css/style.css',
  '/static/js/app_common.js',
  '/static/js/offline_ai.js',
  '/static/manifest.json'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(ASSETS_TO_CACHE))
      .catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  const url = event.request.url;
  if (
    event.request.method !== 'GET' ||
    url.includes('/api/') ||
    url.includes('/socket.io/')
  ) {
    return;
  }
  event.respondWith(
    caches.match(event.request).then(cached => cached || fetch(event.request))
  );
});

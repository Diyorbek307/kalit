// Сервис-воркер: сайт ставится на телефон как приложение и повторно открывается быстрее.
// API (статусы, цены, заявки) всегда идёт в сеть — данные должны быть свежими.
const CACHE = 'kalit-v3';
const CDN = 'https://cdn.jsdelivr.net/';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(
  caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()),
));

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/admin')) return;

  // библиотеки 3D с CDN: версия зафиксирована в адресе, поэтому из кэша
  if (req.url.startsWith(CDN)) {
    e.respondWith(caches.open(CACHE).then(async (c) => (await c.match(req)) || fetch(req).then((r) => { if (r.ok) c.put(req, r.clone()); return r; })));
    return;
  }
  // свои файлы: сначала сеть (чтобы обновления приходили сразу), без сети — из кэша
  if (url.origin === location.origin) {
    e.respondWith(fetch(req).then((r) => { if (r.ok) caches.open(CACHE).then((c) => c.put(req, r.clone())); return r; }).catch(() => caches.match(req)));
  }
});

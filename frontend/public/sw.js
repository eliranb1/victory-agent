const CACHE = 'victory-agent-v1';
const ASSETS = ['/', '/index.html', '/manifest.json'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)));
  self.skipWaiting();
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys =>
    Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
  ));
  self.clients.claim();
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);

  // Share target POST – files
  if (url.pathname === '/share-target' && e.request.method === 'POST') {
    e.respondWith((async () => {
      const data = await e.request.formData();
      const file = data.get('file');
      if (file) {
        // Pass to main page via postMessage
        const clients = await self.clients.matchAll({ type: 'window' });
        if (clients[0]) {
          const buf = await file.arrayBuffer();
          clients[0].postMessage({ type: 'shared_file', name: file.name, mime: file.type, data: buf }, [buf]);
        }
      }
      return Response.redirect('/', 303);
    })());
    return;
  }

  // API calls – network only
  if (url.pathname.startsWith('/parse') || url.pathname.startsWith('/shop')) {
    e.respondWith(fetch(e.request));
    return;
  }

  // Static assets – cache first
  e.respondWith(
    caches.match(e.request).then(cached => cached || fetch(e.request).then(res => {
      const clone = res.clone();
      caches.open(CACHE).then(c => c.put(e.request, clone));
      return res;
    }))
  );
});

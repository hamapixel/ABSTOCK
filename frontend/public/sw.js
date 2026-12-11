/* No cached API, session, invoice, financial data or queued transactions. */
const CACHE = 'quincapro-offline-v1';
const OFFLINE = '/offline.html';
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll([OFFLINE])).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('quincapro-offline-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const r=event.request, u=new URL(r.url);
  if(r.method!=='GET' || u.origin!==self.location.origin || u.pathname.startsWith('/api/') || r.mode!=='navigate') return;
  event.respondWith(fetch(r).catch(async()=> (await caches.match(OFFLINE)) || Response.error()));
});

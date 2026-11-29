// Legacy local service-worker asset; normal HTTP operation does not require it.
// Installable app shell only. Never cache telemetry, credentials or management requests.
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',()=>{});

const CACHE = "sv-supervisor-v1";
const SHELL = ["./index.html", "./app.js", "./manifest.json", "../images/shivji-logo.png"];
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
	const u = new URL(e.request.url);
	if (u.pathname.startsWith("/api/")) return; // API calls go to the network; the app queues them offline
	e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open(CACHE).then((x) => x.put(e.request, c)); return r; }).catch(() => caches.match(e.request)));
});

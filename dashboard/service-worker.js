const VERSION = "v1";
const STATIC_CACHE = `shepherdcare-static-${VERSION}`;
const RUNTIME_CACHE = `shepherdcare-runtime-${VERSION}`;

const PRECACHE_URLS = [
  "/dashboard/",
  "/dashboard/manifest.json",
  "/dashboard/icons/icon-192.png",
  "/dashboard/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE).then((cache) => cache.addAll(PRECACHE_URLS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key !== STATIC_CACHE && key !== RUNTIME_CACHE)
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

function isStaticAsset(request) {
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return false;
  return (
    url.pathname.startsWith("/dashboard/_next/static/") ||
    url.pathname.startsWith("/dashboard/icons/") ||
    /\.(?:png|jpg|jpeg|svg|gif|webp|ico|woff2?|css)$/.test(url.pathname)
  );
}

function isApiRequest(request) {
  const url = new URL(request.url);
  return url.pathname.startsWith("/api/") || url.origin !== self.location.origin;
}

// Cache-First: static assets rarely change; serve from cache, fall back to network and cache the result.
async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  try {
    const response = await fetch(request);
    if (response && response.ok) {
      const cache = await caches.open(STATIC_CACHE);
      cache.put(request, response.clone());
    }
    return response;
  } catch {
    return cached || Response.error();
  }
}

// Network-First: API / dynamic data should be fresh when online, cached fallback when offline.
async function networkFirst(request) {
  const cache = await caches.open(RUNTIME_CACHE);
  try {
    const response = await fetch(request);
    if (response && response.ok && request.method === "GET") {
      cache.put(request, response.clone());
    }
    return response;
  } catch (err) {
    const cached = await cache.match(request);
    if (cached) return cached;
    throw err;
  }
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  if (isStaticAsset(request)) {
    event.respondWith(cacheFirst(request));
    return;
  }

  if (isApiRequest(request)) {
    event.respondWith(networkFirst(request));
    return;
  }

  // Navigation / app shell requests: network-first with offline fallback to cached shell.
  event.respondWith(
    networkFirst(request).catch(() => caches.match("/dashboard/"))
  );
});

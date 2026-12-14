const CACHE_NAME = "joy-12-video-v6"; // Versi dinaikkan agar cache lama terhapus
const STATIC_ASSETS = ["./", "./index.html", "./manifest.json", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  // Jangan cache API Gemini, Groq, atau HuggingFace
  if (url.origin.includes('googleapis.com') || url.origin.includes('huggingface.co') || url.origin.includes('groq.com')) {
    return; 
  }

  // Network First untuk history.json (agar data dari robot Python selalu update)
  if (url.pathname.endsWith("/history.json")) {
    event.respondWith(
      fetch(event.request).catch(() => caches.match(event.request))
    );
    return;
  }

  // Cache First untuk file statis
  event.respondWith(
    caches.match(event.request).then((cached) => {
      return cached || fetch(event.request).catch(() => cached);
    })
  );
});

/* Service Worker de Nuestra Historia — Caché de shell, recursos estáticos y fotografías */
const CACHE_VERSION = "nh-v9";
const SHELL_CACHE = `${CACHE_VERSION}-shell`;
const MEDIA_CACHE = `${CACHE_VERSION}-media`;
const DATA_CACHE = `${CACHE_VERSION}-data`;

const PRECACHE_URLS = [
  "/",
  "/recuerdos",
  "/historia",
  "/galeria",
  "/offline",
  "/manifest.webmanifest",
  "/static/fonts/fonts.css",
  "/static/fonts/font-01.woff2",
  "/static/fonts/font-02.woff2",
  "/static/fonts/font-03.woff2",
  "/static/fonts/font-04.woff2",
  "/static/fonts/font-05.woff2",
  "/static/fonts/font-06.woff2",
  "/static/fonts/font-07.woff2",
  "/static/fonts/font-08.woff2",
  "/static/fonts/font-09.woff2",
  "/static/fonts/font-10.woff2",
  "/static/fonts/font-11.woff2",
  "/static/fonts/font-12.woff2",
  "/static/fonts/font-13.woff2",
  "/static/fonts/font-14.woff2",
  "/static/css/tokens.css",
  "/static/css/base.css",
  "/static/css/layout.css",
  "/static/css/components.css",
  "/static/css/pages.css",
  "/static/css/book.css",
  "/static/css/intro.css",
  "/static/js/offline-db.js",
  "/static/js/sync-manager.js",
  "/static/js/sfx.js",
  "/static/js/app.js",
  "/static/js/gallery.js",
  "/static/js/memory-form.js",
  "/static/js/music-player.js",
  "/static/js/book-navigator.js",
  "/static/js/story-intro.js",
  "/static/js/pwa.js",
  "/static/assets/branding/logo-symbol.png",
  "/static/assets/branding/cover-social.jpg",
  "/static/assets/backgrounds/paper-main.webp",
  "/static/assets/backgrounds/paper-main-mobile.webp",
  "/static/assets/backgrounds/paper-butter.webp",
  "/static/assets/backgrounds/paper-pink.webp",
  "/static/assets/backgrounds/paper-lavender.webp",
  "/static/assets/backgrounds/paper-gingham.webp",
  "/static/assets/textures/torn-paper-edge.png",
  "/static/assets/textures/paper-grain.webp",
  "/static/assets/textures/paper-folded.webp",
  "/static/assets/frames/frame-polaroid-classic.png",
  "/static/assets/frames/frame-polaroid-butter.png",
  "/static/assets/frames/frame-polaroid-pink.png",
  "/static/assets/decorations/washi-tape-yellow.png",
  "/static/assets/decorations/washi-tape-pink.png",
  "/static/assets/decorations/washi-tape-sage.png",
  "/static/assets/decorations/label-paper-blank.png",
  "/static/assets/decorations/label-butter-blank.png",
  "/static/assets/decorations/stamp-heart.png",
  "/static/assets/decorations/stamp-flower.png",
  "/static/assets/decorations/heart-doodle.png",
  "/static/assets/decorations/arrow-doodle.png",
  "/static/assets/decorations/dotted-trail.png",
  "/static/assets/decorations/tiny-sparkles.png",
  "/static/assets/decorations/friendship-ribbon.png",
  "/static/assets/decorations/cat-sleeping.png",
  "/static/assets/decorations/cat-peeking.png",
  "/static/assets/decorations/flowers-corner.png",
  "/static/assets/stickers/leaf-sprig.png",
  "/static/assets/stickers/camera-vintage.png",
  "/static/assets/stickers/envelope-love.png",
  "/static/assets/stickers/flower-bouquet.png",
  "/static/assets/stickers/flower-daisy.png",
  "/static/assets/stickers/heart-butter.png",
  "/static/assets/stickers/heart-pink.png",
  "/static/assets/stickers/butterfly-yellow.png",
  "/static/assets/stickers/star-yellow.png",
  "/static/assets/stickers/bow-yellow.png",
  "/static/assets/stickers/paper-plane.png",
  "/static/assets/stickers/sparkle-set.png",
  "/static/assets/sfx/page-flip.mp3"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => {
      return Promise.allSettled(PRECACHE_URLS.map((url) => cache.add(url)));
    })
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((k) => !k.startsWith(CACHE_VERSION))
          .map((oldKey) => caches.delete(oldKey))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // No almacenar en caché rutas privadas administrativas, sesiones ni endpoints Open Graph / robots
  if (
    url.pathname.startsWith("/admin") ||
    url.pathname.startsWith("/mi-cuenta") ||
    url.pathname.startsWith("/iniciar-sesion") ||
    url.pathname.startsWith("/og/") ||
    url.pathname === "/robots.txt"
  ) {
    return;
  }

  // Fotografías publicadas: Cache-first con actualización en segundo plano
  if (url.pathname.startsWith("/media/photos/")) {
    event.respondWith(
      caches.open(MEDIA_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        if (cached) return cached;
        try {
          const response = await fetch(request);
          if (response.ok && response.headers.get("Cache-Control")?.includes("public")) {
            cache.put(request, response.clone());
          }
          return response;
        } catch {
          return cached || Response.error();
        }
      })
    );
    return;
  }

  // API de lectura: Network-first con respaldo en caché
  if (url.pathname.startsWith("/api/v1/")) {
    event.respondWith(
      caches.open(DATA_CACHE).then(async (cache) => {
        try {
          const response = await fetch(request);
          if (response.ok) cache.put(request, response.clone());
          return response;
        } catch {
          const cached = await cache.match(request);
          return cached || new Response(JSON.stringify({ offline: true, items: [] }), {
            status: 503,
            headers: { "Content-Type": "application/json" }
          });
        }
      })
    );
    return;
  }

  // Recursos estáticos: Stale-while-revalidate
  if (url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.open(SHELL_CACHE).then(async (cache) => {
        const cached = await cache.match(request);
        const fetchPromise = fetch(request)
          .then((response) => {
            if (response.ok) cache.put(request, response.clone());
            return response;
          })
          .catch(() => cached);
        return cached || fetchPromise;
      })
    );
    return;
  }

  // Navegación HTML: Network-first, fallback a página cacheada o /offline
  if (request.mode === "navigate" || (request.headers.get("accept") || "").includes("text/html")) {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(SHELL_CACHE).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(async () => {
          const cached = await caches.match(request);
          return cached || caches.match("/offline");
        })
    );
  }
});

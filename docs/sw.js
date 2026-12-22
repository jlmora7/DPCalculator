// Guarda solo los archivos de la app para que funcione sin conexión.
// No guarda datos de pacientes: la app no los escribe en ningún lado.
// Estrategia: responde desde la caché (rápido y sin conexión) y en paralelo pide a la red la
// versión publicada y la guarda. Así una corrección llega en la siguiente apertura, aunque no se
// cambie el nombre de la caché (cambiarlo sigue siendo buena práctica en cada versión).
const CACHE = "pdpro-v3";
const ARCHIVOS = ["./", "index.html", "styles.css", "app.js", "calc.js", "manifest.webmanifest", "tema.js",
  "icons/icon.svg", "icons/icon-192.png", "icons/icon-512.png", "icons/apple-touch-icon.png"];
self.addEventListener("install", (e) => e.waitUntil(
  caches.open(CACHE)
    .then((c) => c.addAll(ARCHIVOS.map((u) => new Request(u, { cache: "reload" })))) // sin la caché HTTP del navegador
    .then(() => self.skipWaiting())
));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())
));
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  const red = fetch(req).then((r) => {
    if (!r.ok || r.redirected) return r;
    const copia = r.clone();
    return caches.open(CACHE).then((c) => c.put(req, copia)).then(() => r, () => r);
  });
  e.waitUntil(red.catch(() => {}));
  e.respondWith(caches.match(req, { ignoreSearch: req.mode === "navigate" }).then((g) => g || red));
});

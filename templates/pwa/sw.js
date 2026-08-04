{% load static %}/*
 * RegistonLife — Service Worker
 *
 * Strategiya:
 *   /api/, /admin/  → faqat tarmoq (dinamik va shaxsiy ma'lumot, keshlanmaydi)
 *   /static/        → avval kesh (tez ishlash uchun)
 *   sahifalar       → avval tarmoq, uzilsa keshdan yoki oflayn sahifa
 */
const VERSION = 'registonlife-v2';
const STATIC_CACHE = `${VERSION}-static`;
const PAGE_CACHE = `${VERSION}-pages`;

const PRECACHE = [
  '{% static "icons/icon-192.png" %}',
  '{% static "icons/icon-512.png" %}',
  '{% static "img/logo-mark.png" %}',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then((c) => c.addAll(PRECACHE))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Shaxsiy/dinamik yo'nalishlar — hech qachon keshlanmaydi
  if (url.pathname.startsWith('/api/') ||
      url.pathname.startsWith('/admin/') ||
      url.pathname.startsWith('/media/')) {
    return;
  }

  // Statik fayllar — avval kesh
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(STATIC_CACHE).then((c) => c.put(req, copy));
        return res;
      }))
    );
    return;
  }

  // Sahifalar — avval tarmoq, uzilganda keshdan
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(PAGE_CACHE).then((c) => c.put(req, copy));
          return res;
        })
        .catch(() => caches.match(req).then((hit) => hit || caches.match('/')))
    );
  }
});

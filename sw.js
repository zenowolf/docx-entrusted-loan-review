/* DocX 文鉴审单工作台 · service worker
   作用：让浏览器给出「安装」入口，并在断网时还能打开壳页。
   策略：页面与静态资源网络优先（保证看到最新版），失败回落缓存；接口请求一律不走缓存。 */
const CACHE = 'docx-wb-v2';
const SHELL = ['/docx/', '/docx/wb.html', '/docx/manifest.json',
  '/docx/assets/icon-192.png', '/docx/assets/icon-512.png', '/docx/assets/apple-touch-icon.png', '/docx/assets/brand-badge.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL).catch(() => {})).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const u = new URL(req.url);
  if (u.origin !== location.origin) return;
  if (u.pathname.startsWith('/docx-api/')) return;
  if (!u.pathname.startsWith('/docx/')) return;
  e.respondWith(
    fetch(req)
      .then((r) => {
        if (r && r.ok) {
          const cp = r.clone();
          caches.open(CACHE).then((c) => c.put(req, cp)).catch(() => {});
        }
        return r;
      })
      .catch(() => caches.match(req).then((m) => m || caches.match('/docx/')))
  );
});

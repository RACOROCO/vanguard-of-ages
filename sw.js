// 선봉장: 시대를 가르다 — 서비스 워커 (앱 설치 + 오프라인 실행)
// 게임 파일을 고치면 VERSION을 올린다 → 휴대폰이 다음 실행 때 새 버전을 받는다
const VERSION = 'voa-2026-12-16-b';
const CORE = ['./', './index.html', './%EC%84%A0%EB%B4%89%EC%9E%A5_%EC%8B%9C%EB%8C%80%EB%A5%BC%EA%B0%80%EB%A5%B4%EB%8B%A4.html',
  './manifest.json', './audio/sfx_data.js', './icons/icon-180.png', './icons/icon-192.png', './icons/icon-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
// HTML·스크립트: 네트워크 먼저(최신 반영), 실패하면 저장본 · BGM 등 나머지: 저장본 먼저
self.addEventListener('fetch', e => {
  const req = e.request; if (req.method !== 'GET' || req.headers.has('range')) return;
  const fresh = /\.(html|js|json)$|\/$/.test(new URL(req.url).pathname);
  const save = r => { if (r && r.ok && r.status === 200) { const c = r.clone(); caches.open(VERSION).then(ca => ca.put(req, c)); } return r; };
  e.respondWith(fresh ? fetch(req).then(save).catch(() => caches.match(req))
                      : caches.match(req).then(h => h || fetch(req).then(save)));
});

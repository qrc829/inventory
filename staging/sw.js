// 앱 파일을 휴대폰에 저장해 두고 다음부터 바로 여는 도우미 (같은 주소의 앱 화면만 다룸)
// - 앱 화면: 저장해 둔 것을 바로 보여 주고, 뒤에서 새 버전을 받아 두었다가 다르면 [새로 고침] 안내
// - Firebase 프로그램 파일(버전 번호가 붙은 주소)은 한 번 받으면 휴대폰에 저장해서 다시 받지 않음
// - 전표 인식 엔진 파일(ocr/ort/)도 한 번 받으면 휴대폰에 저장
// - 앱 화면에 '교차 출처 격리' 표시를 붙여 전표 인식이 코어 여러 개를 쓰게 함 (준비된 화면 파일일 때만)
// - 아이콘 글꼴(구글 글꼴)도 휴대폰에 저장 (r175)
// - 그 밖의 요청(데이터·사진·관리자 페이지 등)은 건드리지 않음
const SCOPE = new URL(self.registration.scope);
const CACHE = 'app-shell:' + SCOPE.pathname;
const APP_URL = new URL('index.html', SCOPE).href;
const SDK_CACHE = 'fb-sdk';
const SDK_RE = /^https:\/\/www\.gstatic\.com\/firebasejs\/\d+\.\d+\.\d+\//;
const ORT_CACHE = 'ocr-rt-1.31.1';
function isOrtFile(url) { return url.origin === SCOPE.origin && /\/ocr\/ort\/[^/]+$/.test(url.pathname); }
// 상품 모양 인식 엔진 파일(vendor/mediapipe/)도 한 번 받으면 휴대폰에 저장
const MP_CACHE = 'look-mp-1.4.0';
function isMpFile(url) { return url.origin === SCOPE.origin && /\/vendor\/mediapipe\/.+\.(mjs|js|wasm|tflite)$/.test(url.pathname); }
// 여러 코어용 일꾼(worker) 파일도 격리 표시가 있어야 실행됨
function ortHeaders(res) {
  const h = new Headers(res.headers);
  h.set('Cross-Origin-Embedder-Policy', 'require-corp');
  h.set('Cross-Origin-Resource-Policy', 'same-origin');
  return new Response(res.body, { status: res.status, statusText: res.statusText, headers: h });
}
async function ortCacheFirst(req, name = ORT_CACHE) {
  const c = await caches.open(name);
  const hit = await c.match(req.url);
  if (hit) return ortHeaders(hit);
  const res = await fetch(req.url, { credentials: 'same-origin' });
  if (res.ok && res.type === 'basic') { await c.put(req.url, res.clone()).catch(() => {}); return ortHeaders(res); }
  return res;
}
// 화면 파일에 준비 표시(<meta name="coi-ready">)가 있을 때만 격리 머리말을 붙임
async function withIsolation(res) {
  try {
    if (!res || !res.ok || res.type !== 'basic') return res;
    const text = await res.clone().text();
    if (!text.includes('<meta name="coi-ready" content="1">')) return res;
    const h = new Headers(res.headers);
    h.set('Cross-Origin-Opener-Policy', 'same-origin');
    h.set('Cross-Origin-Embedder-Policy', 'require-corp');
    return new Response(text, { status: res.status, statusText: res.statusText, headers: h });
  } catch (_) { return res; }
}

async function sdkCacheFirst(req) {
  const c = await caches.open(SDK_CACHE);
  const hit = await c.match(req.url);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok && (res.type === 'cors' || res.type === 'basic')) c.put(req.url, res.clone()).catch(() => {});
  return res;
}

// (r175) 아이콘 글꼴도 휴대폰에 저장: 신호가 약한 창고에서도 화면이 글꼴을 기다리며 멈추지 않게
//  - 글꼴 주소 안내(fonts.googleapis.com/css2): 저장해 둔 것을 바로 쓰고 뒤에서 새로 받아 둠
//  - 글꼴 파일(fonts.gstatic.com): 주소에 버전이 붙어 있어 한 번 받으면 다시 받지 않음
const FONT_CACHE = 'fonts-1';
const FONT_CSS_RE = /^https:\/\/fonts\.googleapis\.com\/css2\?/;
const FONT_FILE_RE = /^https:\/\/fonts\.gstatic\.com\//;
async function fontPut(c, url, res) {
  if (!res || !res.ok || (res.type !== 'cors' && res.type !== 'basic')) return;
  try { await c.put(url, res); const keys = await c.keys(); if (keys.length > 30) for (const k of keys.slice(0, keys.length - 30)) await c.delete(k); } catch (_) {}
}
async function fontCss(ev) {
  const req = ev.request; const c = await caches.open(FONT_CACHE);
  const hit = await c.match(req.url);
  const net = fetch(req).then(async res => { await fontPut(c, req.url, res.clone()); return res; }, () => null);
  if (hit) { ev.waitUntil(net); return hit; }
  return (await net) || Response.error();
}
async function fontFile(req) {
  const c = await caches.open(FONT_CACHE);
  const hit = await c.match(req.url);
  if (hit) return hit;
  const res = await fetch(req);
  await fontPut(c, req.url, res.clone());
  return res;
}

function isAppPage(url) {
  return url.origin === SCOPE.origin && (url.pathname === SCOPE.pathname || url.pathname === SCOPE.pathname + 'index.html');
}

async function fetchFresh() {
  const res = await fetch(APP_URL, { cache: 'no-cache', credentials: 'same-origin' });
  if (!res.ok || res.type !== 'basic') throw new Error('bad ' + res.status);
  return res;
}

self.addEventListener('install', ev => {
  ev.waitUntil((async () => {
    try { const c = await caches.open(CACHE); await c.put(APP_URL, await fetchFresh()); } catch (_) {}
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', ev => {
  ev.waitUntil((async () => {
    const keep = CACHE;
    for (const k of await caches.keys()) if (k.startsWith('app-shell:' + SCOPE.pathname) && k !== keep) await caches.delete(k);
    // 예전 버전 Firebase 파일 정리 (지금 앱이 쓰는 버전만 남김은 앱 쪽에서 알 수 없으므로 50개 넘으면 비움)
    try { const c = await caches.open(SDK_CACHE); if ((await c.keys()).length > 50) await caches.delete(SDK_CACHE); } catch (_) {}
    await self.clients.claim();
  })());
});

// 뒤에서 새 버전 받기 → 저장해 둔 것과 다르면 열린 화면에 알림
async function refresh(cached) {
  try {
    const res = await fetchFresh();
    const fresh = await res.clone().text();
    const c = await caches.open(CACHE);
    const old = cached ? await cached.clone().text() : null;
    await c.put(APP_URL, res);
    if (old !== null && old !== fresh) {
      for (const cl of await self.clients.matchAll({ type: 'window', includeUncontrolled: true })) cl.postMessage({ type: 'app-updated' });
    }
  } catch (_) {}
}

self.addEventListener('fetch', ev => {
  const req = ev.request;
  if (req.method !== 'GET') return;
  if (SDK_RE.test(req.url)) { ev.respondWith(sdkCacheFirst(req)); return; }
  if (FONT_CSS_RE.test(req.url)) { ev.respondWith(fontCss(ev)); return; }
  if (FONT_FILE_RE.test(req.url)) { ev.respondWith(fontFile(req)); return; }
  const url = new URL(req.url);
  if (isOrtFile(url)) { ev.respondWith(ortCacheFirst(req)); return; }
  if (isMpFile(url)) { ev.respondWith(ortCacheFirst(req, MP_CACHE)); return; }
  if (req.mode !== 'navigate') return;
  if (!isAppPage(url)) return;
  ev.respondWith((async () => {
    const c = await caches.open(CACHE);
    const cached = await c.match(APP_URL);
    if (cached) {
      ev.waitUntil(refresh(cached.clone()));
      return withIsolation(cached);
    }
    try {
      const res = await fetchFresh();
      ev.waitUntil(c.put(APP_URL, res.clone()));
      return withIsolation(res);
    } catch (_) {
      return fetch(req);
    }
  })());
});

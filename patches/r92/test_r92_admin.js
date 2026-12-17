// r92: 관리자 페이지 매장 [상품] — 30개씩 · 칩 · 검색 · 최고관리자 고치기/빼기/추가 · 운영자 보기만 · 매장 앱 실시간 반영
const C = require('./v2_common');
const fs = require('fs');
const path = require('path');
const { results, check: _check } = C.makeChecker();
const check = (...a) => { _check(...a); console.error('[live]', results[results.length - 1]); };
const step = t => console.error('[step]', t);
const REST = `http://127.0.0.1:8080/v1/projects/${C.PROJECT}/databases/(default)/documents`;
const toFs = v => v === null ? { nullValue: null }
  : typeof v === 'boolean' ? { booleanValue: v }
  : typeof v === 'number' ? (Number.isInteger(v) ? { integerValue: String(v) } : { doubleValue: v })
  : typeof v === 'string' ? { stringValue: v }
  : Array.isArray(v) ? { arrayValue: { values: v.map(toFs) } }
  : { mapValue: { fields: Object.fromEntries(Object.entries(v).map(([k, x]) => [k, toFs(x)])) } };
async function adminSet(docPath, obj) {
  const r = await fetch(`${REST}/${docPath}`, { method: 'PATCH', headers: { Authorization: 'Bearer owner', 'Content-Type': 'application/json' }, body: JSON.stringify({ fields: toFs(obj).mapValue.fields }) });
  if (r.status !== 200) throw new Error('adminSet ' + r.status + ' ' + await r.text());
}
async function authSignUp(email, pw) {
  const r = await fetch('http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signUp?key=fake', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password: pw, returnSecureToken: true }) });
  return (await r.json()).localId;
}
const get = async p => { const f = await C.adminGet(p); return f ? Object.fromEntries(Object.entries(f).map(([k, v]) => [k, C.fv(v)])) : null; };

const MSR = require('fs').readFileSync(__dirname + '/libs/ms/package/material-symbols-rounded.woff2');
const extraRoute = (route, u) => {
  if (u.includes('fonts.googleapis.com') && u.includes('Material+Symbols')) { route.fulfill({ contentType: 'text/css', body: "@font-face{font-family:'Material Symbols Rounded';font-style:normal;font-weight:100 700;font-display:block;src:url(https://fonts.gstatic.com/local/msr.woff2) format('woff2')}" }); return true; }
  if (u.includes('fonts.gstatic.com/local/msr.woff2')) { route.fulfill({ contentType: 'font/woff2', headers: { 'access-control-allow-origin': '*' }, body: MSR }); return true; }
  return false;
};
function prepareAdmin(srcPath) {
  const html = fs.readFileSync(srcPath, 'utf8').replace(/projectId: "inventory-2256a"/, `projectId: "${C.PROJECT}"`);
  if (!html.includes(C.PROJECT)) throw new Error('admin projectId not replaced');
  fs.writeFileSync(path.join(__dirname, 'emu_site/admin.html'), html);
}
async function openAdmin(browser, label, opts = {}) {
  const p = await C.openDevice(browser, label, { viewport: { width: 1024, height: 900 }, extraRoute, ...opts });
  await p.goto('http://127.0.0.1:5199/admin.html');
  await p.waitForFunction(() => !document.getElementById('v-login').classList.contains('hidden') || !document.getElementById('v-app').classList.contains('hidden'), null, { timeout: 15000 });
  return p;
}
async function adminLogin(p, email, pw) {
  await p.fill('#login-email', email);
  await p.fill('#login-pw', pw);
  await p.click('#btn-login');
}
// 확인 창: 값 채우고 확인
async function confirmDlg(p, fields = {}) {
  await C.waitVisible(p, 'dlg', 5000);
  for (const [k, v] of Object.entries(fields)) {
    const sel = `#dlgf-${k}`;
    const tag = await p.evaluate(s => { const el = document.querySelector(s); return el ? (el.type === 'checkbox' ? 'checkbox' : el.tagName) : ''; }, sel);
    if (tag === 'SELECT') await p.selectOption(sel, v);
    else if (tag === 'checkbox') { if (v) await p.check(sel); else await p.uncheck(sel); }
    else await p.fill(sel, v);
  }
  await p.click('#dlg-ok');
  await p.waitForFunction(() => document.getElementById('dlg').classList.contains('hidden') || (!document.getElementById('dlg-err').classList.contains('hidden') && !document.getElementById('dlg-ok').disabled), null, { timeout: 10000 });
  return p.evaluate(() => document.getElementById('dlg').classList.contains('hidden') ? '' : document.getElementById('dlg-err').textContent);
}
const mainText = p => p.textContent('#main');


const U = '/tmp/claude-0/-home-user-inventory/fe172b71-81ad-5c23-b21c-8c60f9e9f1a5/scratchpad';
(async () => {
  C.prepareSite(process.argv[2]);
  prepareAdmin(process.argv[3]);
  await C.resetEmulators();
  const browser = await C.chromium.launch();
  const MA = await C.openDevice(browser, '점주A', { viewport: { width: 390, height: 844 } });
  await C.signupManager(MA, { storeName: '씨유 강남점', name: '김점주', email: 'boss@t.com', pw: 'pass1234' });
  const storeId = await MA.evaluate(() => cloud.storeId);
  const drinks = Array.from({ length: 35 }, (_, i) => ({ code: String(8801111000100 + i), name: `음료 ${String(i + 1).padStart(2, '0')}`, price: i % 7 ? 1000 + i * 100 : 0, hasPrice: Boolean(i % 7), systemQty: 3 }));
  drinks[0] = { code: '8801111000001', name: '가나 콜라 500ml', price: 2000, hasPrice: true, systemQty: 5 };
  await adminSet(`stores/${storeId}/categories/cat1`, { name: '음료', sheetUrl: '', lastSynced: '', sortIndex: 0, updatedAt: 1, items: drinks });
  await adminSet(`stores/${storeId}/categories/cat2`, { name: '과자', sheetUrl: '', lastSynced: '', sortIndex: 1, updatedAt: 1,
    items: [{ code: '8801222000001', name: '가나 새우과자', price: 1800, hasPrice: true }, { code: '8801111000001', name: '가나 콜라 500ml', price: 2000, hasPrice: true }] });
  await MA.waitForTimeout(1500);

  const adminUid = await authSignUp('owner@admin.com', 'admin1234');
  await adminSet(`admins/${adminUid}`, { name: '사장님' });
  const AD = await openAdmin(browser, '최고관리자', { viewport: { width: 390, height: 844 }, dpr: process.env.SHOT ? 2 : 1 });
  const errs = []; AD.on('pageerror', e => errs.push(String(e)));
  await adminLogin(AD, 'owner@admin.com', 'admin1234');
  await C.waitVisible(AD, 'v-app', 15000);
  await AD.waitForFunction(() => A.stores && A.stores.length === 1, null, { timeout: 10000 });
  await AD.evaluate(id => go(`store/${id}`), storeId);
  await AD.waitForTimeout(800);
  check('매장 탭 이름: 상품', (await AD.textContent('#main')).includes('상품') && !(await AD.evaluate(() => STORE_TABS.some(t => t[1] === '재고'))));
  await AD.evaluate(id => go(`store/${id}/stock`), storeId);
  await AD.waitForSelector('#stock-q');
  await AD.waitForSelector('[data-stock-row]');
  const tiles = await AD.evaluate(() => [...document.querySelectorAll('#stock-stats .text-xl')].map(e => e.textContent).join(','));
  check('숫자: 카테고리 2 · 상품 36종 · 판매가 미입력 4', tiles === '2,36종,4', tiles);
  check('칩: 전체 37 · 음료 35 · 과자 2', (await AD.$$eval('[data-stock-chip]', b => b.map(x => x.textContent.replace(/\s+/g, ' ').trim()).join('|'))) === '전체 37|음료 35|과자 2');
  let n = await AD.$$eval('[data-stock-row]', r => r.length);
  check('처음 30개 + [더보기 (남은 7개)]', n === 30 && (await AD.textContent('#btn-stock-more')).includes('남은 7개'), n);
  const first = await AD.$$eval('[data-stock-row]', r => r.slice(0, 3).map(x => x.querySelector('p').textContent));
  check('가나다순 (같은 상품은 카테고리마다 한 줄)', first.join('|') === '가나 새우과자|가나 콜라 500ml|가나 콜라 500ml', first.join('|'));
  check('최고관리자: 고치기·빼기·상품 추가 버튼', (await AD.$$('[data-stock-edit]')).length === 30 && (await AD.$$('[data-stock-del]')).length === 30 && await AD.isVisible('#btn-stock-add'));
  if (process.env.SHOT) await AD.screenshot({ path: `${U}/관리자_상품_1_목록.png` });
  await AD.click('#btn-stock-more'); await AD.waitForTimeout(200);
  n = await AD.$$eval('[data-stock-row]', r => r.length);
  check('[더보기] → 37개 전부 · 버튼 사라짐', n === 37 && !(await AD.$('#btn-stock-more')), n);
  await AD.click('[data-stock-chip="cat2"]'); await AD.waitForTimeout(200);
  check('칩: 과자만 2개', (await AD.$$eval('[data-stock-row]', r => r.length)) === 2);
  await AD.click('[data-stock-chip="all"]');
  await AD.fill('#stock-q', '콜라'); await AD.waitForTimeout(200);
  check('검색: 콜라 2줄 (음료·과자)', (await AD.$$eval('[data-stock-row]', r => r.map(x => x.dataset.stockCat).sort().join(','))) === 'cat1,cat2');

  // 고치기
  await AD.click('[data-stock-row][data-stock-cat="cat1"] [data-stock-edit]');
  if (process.env.SHOT) { await C.waitVisible(AD, 'dlg', 5000); await AD.fill('#dlgf-price', '2,300'); await AD.screenshot({ path: `${U}/관리자_상품_2_고치기.png` }); }
  let err = await confirmDlg(AD, { name: '가나 콜라 500ml', price: '2천' });
  check('판매가에 글자 → 오류', err.includes('숫자만'), err);
  err = await confirmDlg(AD, { name: '가나 콜라 제로 500ml', price: '2,300' });
  const c1 = await get(`stores/${storeId}/categories/cat1`);
  const it = c1.items.find(x => x.code === '8801111000001');
  check('고치기 저장: 이름·가격 · 다른 칸(전산재고) 그대로', err === '' && it.name === '가나 콜라 제로 500ml' && it.price === 2300 && it.hasPrice === true && it.systemQty === 5 && c1.items.length === 35 && c1.name === '음료', JSON.stringify(it));
  const appName = await MA.waitForFunction(() => { const c = state.categories.find(x => x.id === 'cat1'); const i = c && c.items.find(x => x.code === '8801111000001'); return i && i.name === '가나 콜라 제로 500ml' && i.price === 2300; }, null, { timeout: 8000 }).then(() => true).catch(() => false);
  check('매장 앱에 바로 반영', appName);
  // 빼기
  await AD.click('[data-stock-row][data-stock-cat="cat2"] [data-stock-del]');
  err = await confirmDlg(AD, {});
  const c2 = await get(`stores/${storeId}/categories/cat2`);
  check('과자에서 콜라 빼기 (음료 쪽은 그대로)', err === '' && c2.items.length === 1 && c2.items[0].code === '8801222000001' && (await get(`stores/${storeId}/categories/cat1`)).items.length === 35, JSON.stringify(c2.items));
  await AD.fill('#stock-q', ''); await AD.evaluate(id => { A.ui.stockQ = ''; renderStockList(id); }, storeId);
  // 추가
  await AD.click('#btn-stock-add');
  err = await confirmDlg(AD, { cat: 'cat2', code: '8801222000001', name: '중복', price: '' });
  check('추가: 같은 카테고리 같은 바코드 → 오류', err === "'과자'에 이미 있는 바코드입니다.", err);
  err = await confirmDlg(AD, { cat: 'cat2', code: '12', name: '짧음', price: '' });
  check('추가: 바코드 형식 오류', err.includes('4~32자'), err);
  err = await confirmDlg(AD, { cat: 'cat2', code: '8801222000009', name: '가나 감자칩', price: '' });
  const c2b = await get(`stores/${storeId}/categories/cat2`);
  const added = c2b.items.find(x => x.code === '8801222000009');
  check('추가 저장 (가격 비움 → 미입력) · 과자 칩으로 이동', err === '' && added && added.name === '가나 감자칩' && added.price === 0 && added.hasPrice === false && (await AD.getAttribute('[data-stock-chip="cat2"]', 'class')).includes('adm-sub-on'), JSON.stringify(added));
  if (process.env.SHOT) { await AD.evaluate(() => scrollTo(0, 0)); await AD.waitForTimeout(300); await AD.screenshot({ path: `${U}/관리자_상품_3_추가후.png` }); }
  const logs = await AD.evaluate(async () => (await F.getDocs(F.collection(db, 'adminLogs'))).docs.map(d => d.data().action).sort().join(','));
  check('작업 기록 3건 (수정·빼기·추가)', logs === 'store_item_add,store_item_edit,store_item_remove', logs);
  await AD.evaluate(() => go('logs')); await AD.waitForTimeout(800);
  check('작업 기록 화면에 이름 표시', (await AD.textContent('#main')).includes('매장 상품 수정'));
  // 규칙: 카테고리 이름 바꾸기·지우기는 거부
  const bad = await AD.evaluate(async id => {
    const r = {};
    try { await F.updateDoc(F.doc(db, 'stores', id, 'categories', 'cat1'), { name: '바꿈' }); r.rename = 'ok'; } catch (e) { r.rename = e.code; }
    return r;
  }, storeId);
  check('최고관리자도 카테고리 이름 바꾸기는 거부', bad.rename === 'permission-denied', JSON.stringify(bad));

  // 운영자: 보기만
  const opUid = await authSignUp('op@admin.com', 'admin1234');
  await adminSet(`admins/${opUid}`, { name: '운영자', role: 'operator' });
  const OP = await openAdmin(browser, '운영자', { viewport: { width: 390, height: 844 } });
  await adminLogin(OP, 'op@admin.com', 'admin1234');
  await C.waitVisible(OP, 'v-app', 15000);
  await OP.waitForFunction(() => A.stores && A.stores.length === 1, null, { timeout: 10000 });
  await OP.evaluate(id => go(`store/${id}/stock`), storeId);
  await OP.waitForSelector('[data-stock-row]');
  check('운영자: 목록은 보임 · 고치기/빼기/추가 버튼 없음', (await OP.$$('[data-stock-row]')).length === 30 && (await OP.$$('[data-stock-edit]')).length === 0 && !(await OP.$('#btn-stock-add')) && (await OP.textContent('#store-body')).includes('볼 수만'));
  const opw = await OP.evaluate(async id => { try { await F.updateDoc(F.doc(db, 'stores', id, 'categories', 'cat1'), { items: [], updatedAt: 2 }); return 'ok'; } catch (e) { return e.code; } }, storeId);
  check('운영자: 직접 저장 → 서버 거부', opw === 'permission-denied', opw);
  check('페이지 오류 없음', errs.length === 0, JSON.stringify(errs));
  results.forEach(l => console.log(l));
  const fails = results.filter(x => x.startsWith('FAIL')).length;
  console.log(`== r92 admin: ${results.length - fails}/${results.length}`);
  await browser.close(); process.exit(fails ? 1 : 0);
})();

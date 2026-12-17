// r92: 홈 [전체 상품] — 30개씩 보이고 더보기로 30개씩 추가
const C = require('./v2_common');
const U = '/tmp/claude-0/-home-user-inventory/fe172b71-81ad-5c23-b21c-8c60f9e9f1a5/scratchpad';
const MSR = require('fs').readFileSync(__dirname + '/libs/ms/package/material-symbols-rounded.woff2');
const extraRoute = (route, u) => {
  if (u.includes('fonts.googleapis.com') && u.includes('Material+Symbols')) { route.fulfill({ contentType: 'text/css', body: "@font-face{font-family:'Material Symbols Rounded';font-style:normal;font-weight:100 700;font-display:block;src:url(https://fonts.gstatic.com/local/msr.woff2) format('woff2')}" }); return true; }
  if (u.includes('fonts.gstatic.com/local/msr.woff2')) { route.fulfill({ contentType: 'font/woff2', headers: { 'access-control-allow-origin': '*' }, body: MSR }); return true; }
  return false;
};
let pass = 0, fail = 0;
const check = (n, ok, d) => { if (ok) pass++; else fail++; console.log(`${ok ? 'PASS' : 'FAIL'} ${n}${ok ? '' : ' :: ' + (d || '')}`); };
(async () => {
  C.prepareSite(process.argv[2]); await C.resetEmulators();
  const browser = await C.chromium.launch();
  const A = await C.openDevice(browser, '점주', { extraRoute, dpr: process.env.SHOT ? 2 : 1, viewport: { width: 390, height: 844 } });
  const errs = []; A.on('pageerror', e => errs.push(String(e)));
  await C.signupManager(A, { storeName: '씨유', name: '전일성', email: 'r92a@t.com', pw: 'pass1234' });
  const mk = (pre, n, from) => Array.from({ length: n }, (_, i) => [`88010${pre}${String(from + i).padStart(6, '0')}`, `${pre === '11' ? '과자' : '음료'} ${String(from + i).padStart(3, '0')}`, i % 9 === 0 ? 0 : 1000 + i * 10]);
  const cats = { '과자': mk('11', 70, 0), '음료': [...mk('22', 5, 0), ...mk('11', 3, 0)] }; // 과자 3개는 두 카테고리에 같이 있음
  for (const [name, items] of Object.entries(cats)) {
    await A.evaluate(({ name, items }) => { openNewCategoryModal(); const dd = document.getElementById('select-cat-name-dropdown');
      if (![...dd.options].some(o => o.value === name)) { const o = document.createElement('option'); o.value = name; o.textContent = name; dd.appendChild(o); }
      dd.value = name;
      state.editingCategoryItems = items.map(([code, n, p]) => ({ code, name: n, price: p, hasPrice: p > 0, systemQty: 0 })); saveCategoryModalChanges(); }, { name, items });
    await A.waitForTimeout(1200);
  }
  await A.evaluate(() => dashTab('home')); await A.waitForTimeout(800);
  const entry = (await A.textContent('#btn-dash-all-products')).replace(/\s+/g, ' ');
  check('홈 버튼: 전체 75종 (겹치는 바코드는 한 번만)', /75/.test(await A.textContent('#dash-all-products-count')), entry);
  await A.click('#btn-dash-all-products'); await A.waitForTimeout(600);
  const rows = () => A.evaluate(() => document.querySelectorAll('#ap-list [data-ap-row]').length);
  const moreTxt = () => A.evaluate(() => { const b = document.getElementById('btn-ap-more'); return b.classList.contains('hidden') ? '(숨김)' : document.getElementById('btn-ap-more-text').textContent.trim(); });
  check('처음엔 30개만', (await rows()) === 30, await rows());
  check('더보기 버튼: 남은 45종', (await moreTxt()) === '더보기 (남은 45종)', await moreTxt());
  if (process.env.SHOT) { await A.evaluate(() => { document.getElementById('toast-container').innerHTML = ''; const b = document.getElementById('sheet-prod-body'); b.scrollTop = b.scrollHeight; }); await A.waitForTimeout(300); await A.screenshot({ path: `${U}/전체상품_1_30개_더보기.png` }); }
  await A.click('#btn-ap-more'); await A.waitForTimeout(300);
  check('더보기 1번 → 60개', (await rows()) === 60, await rows());
  check('더보기 버튼: 남은 15종', (await moreTxt()) === '더보기 (남은 15종)', await moreTxt());
  await A.click('#btn-ap-more'); await A.waitForTimeout(300);
  check('더보기 2번 → 75개 전부 · 버튼 사라짐', (await rows()) === 75 && (await moreTxt()) === '(숨김)', `${await rows()} ${await moreTxt()}`);
  if (process.env.SHOT) { await A.evaluate(() => { const b = document.getElementById('sheet-prod-body'); b.scrollTop = b.scrollHeight; }); await A.waitForTimeout(300); await A.screenshot({ path: `${U}/전체상품_2_끝까지.png` }); }
  await A.fill('#ap-search', '과자 0'); await A.waitForTimeout(400);
  check('검색하면 다시 30개부터 (과자 0xx = 70종)', (await rows()) === 30 && (await moreTxt()) === '더보기 (남은 40종)', `${await rows()} ${await moreTxt()}`);
  await A.fill('#ap-search', ''); await A.evaluate(() => apSearch(''));
  await A.click('.ap-chip:has-text("음료")'); await A.waitForTimeout(400);
  check('카테고리 칩: 음료 8종 · 더보기 없음', (await rows()) === 8 && (await moreTxt()) === '(숨김)', `${await rows()} ${await moreTxt()}`);
  await A.evaluate(() => closeAllProducts()); await A.waitForTimeout(400);
  await A.click('#btn-dash-all-products'); await A.waitForTimeout(500);
  check('다시 열면 전체 · 30개부터', (await rows()) === 30, await rows());
  check('오류 없음', errs.length === 0, JSON.stringify(errs));
  console.log(`== r92 app: ${pass}/${pass + fail}`);
  await browser.close();
})();

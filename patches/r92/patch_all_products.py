# r92: 홈 카테고리 위에 [전체 상품] 버튼 → 아래에서 올라오는 전체 화면 목록 (검색 · 카테고리 칩 · 가나다순)
P = '/home/user/스마트_재고관리_beta_방식B.html'
s = open(P, encoding='utf-8').read()


def rep(old, new, n=1, label=''):
    global s
    c = s.count(old)
    assert c == n, f'{label or old[:60]}: {c}개 (기대 {n})'
    s = s.replace(old, new)


CSS = r'''
<style id="r92-all-products">
.ap-entry { width:100%; background:#fff; border:1px solid #dbe2f0; border-radius:20px; padding:12px 14px; display:flex; align-items:center; gap:12px; text-align:left; }
.ap-entry-ic { width:44px; height:44px; border-radius:14px; background:#dbeafe; color:#1d4ed8; display:flex; align-items:center; justify-content:center; flex:none; }
#sheet-prod { position:fixed; inset:0; z-index:88; }
#sheet-prod-scrim { position:absolute; inset:0; background:rgba(15,23,42,.55); opacity:0; transition:opacity .28s ease; }
#sheet-prod-panel { position:absolute; left:0; right:0; bottom:0; margin:0 auto; width:100%; max-width:42rem; top:max(10px, env(safe-area-inset-top)); background:#f4f5fa; border-radius:28px 28px 0 0; box-shadow:0 -8px 30px rgba(0,0,0,.18); display:flex; flex-direction:column; transform:translateY(105%); transition:transform .32s cubic-bezier(.2,.8,.2,1); }
#sheet-prod.is-open #sheet-prod-scrim { opacity:1; }
#sheet-prod.is-open #sheet-prod-panel { transform:translateY(0); }
@media (prefers-reduced-motion: reduce) { #sheet-prod-scrim, #sheet-prod-panel { transition:none; } }
.ap-handle { width:40px; height:5px; border-radius:999px; background:#c7cad3; margin:10px auto 2px; }
.ap-chips { display:flex; gap:6px; overflow-x:auto; padding:0 16px 10px; flex:none; scrollbar-width:none; }
.ap-chips::-webkit-scrollbar { display:none; }
.ap-chip { flex:none; height:40px; padding:0 14px; border-radius:999px; border:1px solid #d3d7e2; background:#fff; color:#40465a; font-size:15px; font-weight:800; display:inline-flex; align-items:center; gap:5px; white-space:nowrap; }
.ap-chip em { font-style:normal; font-size:13px; font-weight:800; color:#64748b; }
.ap-chip[aria-pressed="true"] { background:#1d4ed8; border-color:#1d4ed8; color:#fff; }
.ap-chip[aria-pressed="true"] em { color:#dbeafe; }
#sheet-prod-body { flex:1; min-height:0; overflow-y:auto; overscroll-behavior:contain; -webkit-overflow-scrolling:touch; padding:0 16px calc(24px + env(safe-area-inset-bottom)); }
.ap-row { background:#fff; border:1px solid #e2e8f0; border-radius:16px; padding:10px 14px; overflow:hidden; display:flex; align-items:center; gap:10px; }
.ap-cat { display:inline-flex; align-items:center; height:22px; padding:0 7px; border-radius:7px; background:#eef2ff; color:#3730a3; font-size:12px; font-weight:800; white-space:nowrap; }
.ap-price { font-size:15px; font-weight:800; color:#0f172a; white-space:nowrap; }
.ap-price.is-none { font-size:13px; color:#b45309; }
mark.ap-hit { background:#fef08a; color:inherit; border-radius:3px; padding:0 1px; }
</style>
'''
rep('</head>', CSS + '</head>', label='head')

# ── 홈: 카테고리 제목 줄 아래에 [전체 상품] 버튼 ──
rep('''                <p id="dash-staff-category-hint" class="hidden text-[13px] font-semibold text-slate-600 -mt-1">카테고리는 점주가 만들고 고쳐요.</p>''',
    '''                <button type="button" id="btn-dash-all-products" onclick="openAllProducts()" class="ap-entry press-effect md-keep-shape">
                    <span class="ap-entry-ic"><span class="msr msr-24" aria-hidden="true">inventory_2</span></span>
                    <span class="min-w-0 flex-1">
                        <span class="block text-[16px] font-extrabold text-slate-900">전체 상품 <span id="dash-all-products-count" class="text-blue-700">0종</span></span>
                        <span id="dash-all-products-sub" class="block text-[13px] font-semibold text-slate-600 truncate mt-0.5">모든 카테고리 상품을 한 번에 봐요</span>
                    </span>
                    <span class="text-[13px] font-extrabold text-blue-700 shrink-0 inline-flex items-center">보기<span class="msr msr-20" aria-hidden="true">chevron_right</span></span>
                </button>
                <p id="dash-staff-category-hint" class="hidden text-[13px] font-semibold text-slate-600 -mt-1">카테고리는 점주가 만들고 고쳐요.</p>''', label='홈 버튼')

# ── 전체 화면 창 ──
SHEET = '''
    <div id="sheet-prod" class="hidden" role="dialog" aria-modal="true" aria-labelledby="sheet-prod-title">
        <div id="sheet-prod-scrim" onclick="closeAllProducts()"></div>
        <div id="sheet-prod-panel">
            <div class="ap-handle" aria-hidden="true"></div>
            <div class="flex items-center justify-between gap-2 px-4 pt-1 pb-2 flex-none">
                <div class="min-w-0">
                    <h2 id="sheet-prod-title" class="text-xl font-extrabold text-slate-900">전체 상품</h2>
                    <p id="sheet-prod-sub" class="text-[13px] font-semibold text-slate-600 mt-0.5"></p>
                </div>
                <button type="button" onclick="closeAllProducts()" class="w-11 h-11 rounded-full bg-white border border-solid border-slate-200 text-slate-700 flex items-center justify-center press-effect md-keep-shape" aria-label="닫기"><span class="msr msr-24" aria-hidden="true">close</span></button>
            </div>
            <div class="px-4 pb-2.5 flex-none">
                <label class="relative block">
                    <span class="msr msr-20 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500 pointer-events-none" aria-hidden="true">search</span>
                    <input id="ap-search" type="search" inputmode="search" autocomplete="off" placeholder="상품명이나 바코드로 찾기" oninput="apSearch(this.value)" class="w-full h-12 pl-11 pr-3 rounded-2xl border border-solid border-slate-300 bg-white text-[16px] font-bold text-slate-900 placeholder:text-slate-400 md-keep-shape">
                </label>
            </div>
            <div id="ap-chips" class="ap-chips" role="group" aria-label="카테고리"></div>
            <div id="sheet-prod-body"><div id="ap-list" class="flex flex-col gap-2"></div>
                <button type="button" id="btn-ap-more" onclick="apMore()" class="hidden mt-2 w-full h-12 rounded-2xl bg-white border border-solid border-slate-300 text-slate-800 text-[15px] font-extrabold inline-flex items-center justify-center gap-1 press-effect md-keep-shape"><span class="msr msr-20" aria-hidden="true">expand_more</span><span id="btn-ap-more-text">더보기</span></button>
            </div>
        </div>
    </div>
'''
rep('''<div id="modal-rcv-share-save" ''', SHEET + '''<div id="modal-rcv-share-save" ''', label='창')

JS = r'''
        // ===== r92: 전체 상품 (모든 카테고리 상품을 한 목록으로) =====
        const AP_STEP = 30;
        const apState = { q: '', cat: 'all', limit: AP_STEP };
        function apAllProducts() {
            const map = new Map();
            (state.categories || []).forEach(c => (c.items || []).forEach(it => {
                const code = String(it.code || '').trim();
                if (!code) return;
                let p = map.get(code);
                if (!p) { p = { code, name: it.name || '', price: Number(it.price) || 0, hasPrice: it.hasPrice !== false && Number(it.price) > 0, cats: [] }; map.set(code, p); }
                if (!p.name && it.name) p.name = it.name;
                if (!p.price && Number(it.price) > 0) { p.price = Number(it.price); p.hasPrice = true; }
                if (!p.cats.some(x => x.id === c.id)) p.cats.push({ id: c.id, name: c.name });
            }));
            return [...map.values()].sort((a, b) => (a.name || '힣').localeCompare(b.name || '힣', 'ko'));
        }
        function renderAllProductsEntry() {
            const all = apAllProducts();
            const n = document.getElementById('dash-all-products-count');
            if (n) n.textContent = `${all.length.toLocaleString()}종`;
            const sub = document.getElementById('dash-all-products-sub');
            if (sub) sub.textContent = (state.categories || []).length ? `카테고리 ${(state.categories || []).length}개 · 검색·카테고리별로 보기` : '카테고리를 만들면 상품이 여기에 모여요';
        }
        function openAllProducts() {
            apState.q = ''; apState.cat = 'all'; apState.limit = AP_STEP;
            const input = document.getElementById('ap-search');
            if (input) input.value = '';
            renderAllProducts();
            const sh = document.getElementById('sheet-prod');
            sh.classList.remove('hidden');
            document.body.style.overflow = 'hidden';
            requestAnimationFrame(() => requestAnimationFrame(() => sh.classList.add('is-open')));
        }
        function closeAllProducts() {
            const sh = document.getElementById('sheet-prod');
            if (!sh || sh.classList.contains('hidden')) return;
            sh.classList.remove('is-open');
            document.body.style.overflow = '';
            setTimeout(() => { if (!sh.classList.contains('is-open')) sh.classList.add('hidden'); }, 320);
        }
        function apSearch(v) { apState.q = String(v || ''); apState.limit = AP_STEP; renderAllProducts(); }
        function apPickCat(id) { apState.cat = id; apState.limit = AP_STEP; renderAllProducts(); const b = document.getElementById('sheet-prod-body'); if (b) b.scrollTop = 0; }
        function apMore() { apState.limit += AP_STEP; renderAllProducts(); }
        function renderAllProducts() {
            const all = apAllProducts();
            const cats = state.categories || [];
            if (apState.cat !== 'all' && !cats.some(c => c.id === apState.cat)) apState.cat = 'all';
            const chips = document.getElementById('ap-chips');
            const cnt = id => all.filter(p => p.cats.some(c => c.id === id)).length;
            if (chips) chips.innerHTML = [`<button type="button" class="ap-chip press-effect" aria-pressed="${apState.cat === 'all'}" onclick="apPickCat('all')">전체 <em>${all.length}</em></button>`]
                .concat(cats.map(c => `<button type="button" class="ap-chip press-effect" aria-pressed="${apState.cat === c.id}" onclick="apPickCat('${escapeHtml(c.id)}')">${escapeHtml(c.name)} <em>${cnt(c.id)}</em></button>`)).join('');
            const q = apState.q.trim().toLowerCase().replace(/\s+/g, '');
            let list = apState.cat === 'all' ? all : all.filter(p => p.cats.some(c => c.id === apState.cat));
            if (q) list = list.filter(p => p.code.includes(q) || (p.name || '').toLowerCase().replace(/\s+/g, '').includes(q));
            const sub = document.getElementById('sheet-prod-sub');
            if (sub) sub.textContent = q || apState.cat !== 'all' ? `${list.length.toLocaleString()}종 찾음 · 전체 ${all.length.toLocaleString()}종` : `카테고리 ${cats.length}개 · 상품 ${all.length.toLocaleString()}종 · 가나다순`;
            const el = document.getElementById('ap-list');
            const more = document.getElementById('btn-ap-more');
            if (!el) return;
            if (!list.length) {
                el.innerHTML = `<div class="bg-white rounded-2xl border border-slate-200 p-6 text-center text-[15px] font-bold text-slate-500">${all.length ? '찾는 상품이 없어요.' : '아직 등록된 상품이 없어요.<br>카테고리를 만들고 상품을 넣으면 여기에 모여요.'}</div>`;
                if (more) more.classList.add('hidden');
                return;
            }
            const hl = t => {
                const raw = String(t || '');
                if (!q) return escapeHtml(raw);
                const i = raw.toLowerCase().indexOf(apState.q.trim().toLowerCase());
                return i < 0 ? escapeHtml(raw) : escapeHtml(raw.slice(0, i)) + `<mark class="ap-hit">${escapeHtml(raw.slice(i, i + apState.q.trim().length))}</mark>` + escapeHtml(raw.slice(i + apState.q.trim().length));
            };
            el.innerHTML = list.slice(0, apState.limit).map(p => `
                <div class="ap-row" data-ap-row="${escapeHtml(p.code)}">
                    <div class="min-w-0 flex-1">
                        <p class="text-[15px] font-extrabold text-slate-900 truncate">${p.name ? hl(p.name) : '<span class="text-slate-500">이름 없음</span>'}</p>
                        <div class="flex items-center gap-1.5 mt-1 min-w-0"><span class="text-[13px] font-semibold text-slate-600 tabular-nums shrink-0">${hl(p.code)}</span>${p.cats.map(c => `<span class="ap-cat">${escapeHtml(c.name)}</span>`).join('')}</div>
                    </div>
                    <span class="ap-price ${p.hasPrice ? '' : 'is-none'}">${p.hasPrice ? `${p.price.toLocaleString()}원` : '가격 없음'}</span>
                </div>`).join('');
            const left = list.length - apState.limit;
            if (more) {
                more.classList.toggle('hidden', left <= 0);
                const t = document.getElementById('btn-ap-more-text');
                if (t) t.textContent = `더보기 (남은 ${left.toLocaleString()}종)`;
            }
        }
'''
rep('''        // 홈 [재고조사] 칸: 카테고리 고르기''', JS + '''
        // 홈 [재고조사] 칸: 카테고리 고르기''', label='JS')

# 카테고리가 바뀔 때마다 버튼 숫자·열린 창 다시 그림
rep('''            const managerView = canDeleteActiveAudit();
            listEl.innerHTML = sortedCategories.map(cat => `''',
    '''            const managerView = canDeleteActiveAudit();
            renderAllProductsEntry();
            if (!document.getElementById('sheet-prod').classList.contains('hidden')) renderAllProducts();
            listEl.innerHTML = sortedCategories.map(cat => `''', label='카테고리 그릴 때')
rep('''            if (sortedCategories.length === 0) {
                listEl.innerHTML = `''',
    '''            if (sortedCategories.length === 0) {
                renderAllProductsEntry();
                listEl.innerHTML = `''', label='빈 카테고리')

open(P, 'w', encoding='utf-8').write(s)
print('r92 ok')

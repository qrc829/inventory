# r92: 관리자 페이지 매장 [재고] → [상품] — 매장이 가진 상품을 한 목록으로 (카테고리 칩 · 검색 · 30개씩 더보기)
#      최고관리자는 상품 고치기(이름·판매가) · 카테고리에서 빼기 · 상품 추가 (작업 기록 남김). 운영자는 보기만.
import sys
P = sys.argv[1]
s = open(P, encoding='utf-8').read()


def rep(old, new, n=1, label=''):
    global s
    c = s.count(old)
    assert c == n, f'{label or old[:60]}: {c}개 (기대 {n})'
    s = s.replace(old, new)


rep("""    ui: { storeQ: '', storeFilter: 'all', storeSort: 'created', accQ: '', accFilter: 'all', logQ: '', stockQ: '', openCat: null }""",
    """    ui: { storeQ: '', storeFilter: 'all', storeSort: 'created', accQ: '', accFilter: 'all', logQ: '', stockQ: '', openCat: null, stockCat: 'all', stockLimit: 30, stockStore: '' }""", label='ui')

rep("""    account_delete: '탈퇴 매장 자료 삭제', privacy_edit: '개인정보처리방침 수정'
};""", """    account_delete: '탈퇴 매장 자료 삭제', privacy_edit: '개인정보처리방침 수정',
    store_item_edit: '매장 상품 수정', store_item_remove: '매장 상품 빼기', store_item_add: '매장 상품 추가'
};""", label='기록 이름')

rep("""const STORE_TABS = [['overview', '개요'], ['staff', '직원'], ['stock', '재고'],""",
    """const STORE_TABS = [['overview', '개요'], ['staff', '직원'], ['stock', '상품'],""", label='탭 이름')

i0 = s.index('// 재고 (카테고리 품목, 읽기 전용)')
i1 = s.index('// 진행 중 실사 목록 (여러 개 동시에)')
NEW = r'''// 상품 (매장 카테고리 품목) — 최고관리자는 고치기·빼기·추가
const STOCK_STEP = 30;
async function loadCategories(storeId, force) {
    const c = storeCache(storeId);
    if (!c.categories || force) {
        const snap = await F.getDocs(F.collection(db, 'stores', storeId, 'categories'));
        c.categories = snap.docs.map(d => ({ id: d.id, ...d.data() }))
            .sort((a, b) => (Number(a.sortIndex) || 0) - (Number(b.sortIndex) || 0) || String(a.name).localeCompare(String(b.name), 'ko'));
    }
    return c.categories;
}
async function renderStoreStock(s) {
    const el = $('store-body');
    if (A.ui.stockStore !== s.id) { A.ui.stockStore = s.id; A.ui.stockCat = 'all'; A.ui.stockQ = ''; A.ui.stockLimit = STOCK_STEP; }
    el.innerHTML = loadingBox();
    let cats = [];
    try { cats = await loadCategories(s.id); }
    catch (e) { if (bodyEl(s.id)) el.innerHTML = emptyBox(`불러오지 못했습니다 (${errText(e)}).`); return; }
    if (!bodyEl(s.id)) return;
    el.innerHTML = `
        <div id="stock-stats" class="grid grid-cols-3 gap-2"></div>
        <div class="flex items-center gap-2">
            <div class="relative flex-1 min-w-0">
                <span class="msr msr-18 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" aria-hidden="true">search</span>
                <input id="stock-q" type="search" value="${esc(A.ui.stockQ)}" oninput="A.ui.stockQ=this.value; A.ui.stockLimit=STOCK_STEP; renderStockList('${esc(s.id)}')" placeholder="상품명 · 바코드로 찾기" class="adm-input pl-10">
            </div>
            ${isSuper() ? `<button type="button" id="btn-stock-add" onclick="stockAddItem('${esc(s.id)}')" class="h-10 px-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-extrabold inline-flex items-center gap-1 press-effect shrink-0"><span class="msr msr-16" aria-hidden="true">add</span>상품 추가</button>` : ''}
        </div>
        <div id="stock-chips" class="flex items-center gap-1.5 overflow-x-auto no-scrollbar"></div>
        <div id="stock-list" class="flex flex-col gap-2"></div>
        <p class="text-[11px] font-semibold text-slate-500">${isSuper()
            ? '고친 내용은 매장 앱에 바로 반영됩니다. 이미 진행 중인 재고조사의 품목은 바뀌지 않습니다.'
            : '운영자는 상품을 볼 수만 있습니다. 수정은 최고관리자나 매장 점주가 합니다.'}</p>`;
    renderStockList(s.id);
}
// 카테고리마다 한 줄 (같은 바코드가 여러 카테고리에 있으면 줄도 여러 개)
function stockRows(cats) {
    const rows = [];
    cats.forEach(c => (c.items || []).forEach(i => rows.push({ ...i, _cat: c.name || '카테고리', _catId: c.id })));
    return rows.sort((a, b) => String(a.name || '힣').localeCompare(String(b.name || '힣'), 'ko') || String(a._cat).localeCompare(String(b._cat), 'ko'));
}
function renderStockList(storeId) {
    const el = $('stock-list');
    const cats = (storeCache(storeId).categories) || [];
    if (!el) return;
    const all = stockRows(cats);
    const codes = new Set(all.map(r => String(r.code)));
    const noPrice = all.filter(i => !(Number(i.price) > 0)).length;
    const stats = $('stock-stats');
    // 휴대폰 폭에서도 한 줄로 읽히게: 아이콘 없이 숫자 + 짧은 이름
    const mini = (label, value, unit, tone) => `<div class="adm-card px-2 py-3 text-center min-w-0">
        <p class="text-xl font-extrabold tabular-nums ${tone || 'text-slate-900'}">${value}${unit ? `<span class="text-sm font-bold ml-0.5">${unit}</span>` : ''}</p>
        <p class="text-[11px] font-bold text-slate-500 mt-0.5 truncate">${label}</p></div>`;
    if (stats) stats.innerHTML = mini('카테고리', num(cats.length), '', '') + mini('상품 종류', num(codes.size), '종', '') + mini('판매가 없음', num(noPrice), '', noPrice ? 'text-amber-700' : 'text-emerald-700');
    if (A.ui.stockCat !== 'all' && !cats.some(c => c.id === A.ui.stockCat)) A.ui.stockCat = 'all';
    const chips = $('stock-chips');
    if (chips) chips.innerHTML = [['all', '전체', all.length]].concat(cats.map(c => [c.id, c.name || '카테고리', (c.items || []).length]))
        .map(([id, name, n]) => `<button type="button" data-stock-chip="${esc(id)}" onclick="A.ui.stockCat='${esc(id)}'; A.ui.stockLimit=STOCK_STEP; renderStockList('${esc(storeId)}')" class="adm-sub press-effect ${A.ui.stockCat === id ? 'adm-sub-on' : ''}">${esc(name)} <b class="font-extrabold">${num(n)}</b></button>`).join('');
    if (!cats.length) { el.innerHTML = emptyBox('카테고리가 없습니다. 매장 점주가 앱에서 카테고리를 만들면 상품이 보입니다.'); return; }
    const q = A.ui.stockQ.trim().toLowerCase();
    let list = A.ui.stockCat === 'all' ? all : all.filter(r => r._catId === A.ui.stockCat);
    if (q) list = list.filter(i => String(i.name || '').toLowerCase().includes(q) || String(i.code || '').toLowerCase().includes(q));
    if (!list.length) { el.innerHTML = emptyBox(q ? '찾는 상품이 없습니다.' : '이 카테고리에 상품이 없습니다.'); return; }
    const shown = list.slice(0, A.ui.stockLimit);
    const left = list.length - shown.length;
    const sup = isSuper();
    el.innerHTML = `<div class="adm-card overflow-hidden">
        <p class="px-4 pt-3 pb-1 text-[11px] font-bold text-slate-500">${q || A.ui.stockCat !== 'all' ? `${num(list.length)}개 찾음 · ` : ''}${num(shown.length)}개 보는 중 · 가나다순</p>
        ${shown.map(i => `<div class="px-4 py-2.5 border-t border-slate-100 flex items-center gap-3" data-stock-row="${esc(i.code)}" data-stock-cat="${esc(i._catId)}">
            <div class="min-w-0 flex-1">
                <p class="text-sm font-extrabold text-slate-900 truncate">${esc(i.name || '(이름 없음)')}</p>
                <p class="flex items-center gap-1.5 mt-0.5 min-w-0"><span class="font-mono text-[11px] text-slate-600">${esc(i.code)}</span><span class="text-[11px] font-extrabold text-indigo-800 bg-indigo-50 rounded-md px-1.5 py-0.5 whitespace-nowrap">${esc(i._cat)}</span></p>
            </div>
            <span class="text-sm whitespace-nowrap ${Number(i.price) > 0 ? 'font-extrabold text-slate-900' : 'text-amber-700 font-bold text-xs'}">${Number(i.price) > 0 ? won(i.price) : '미입력'}</span>
            ${sup ? `<span class="flex items-center gap-1 shrink-0">
                <button type="button" data-stock-edit onclick="stockEditItem('${esc(storeId)}','${esc(i._catId)}','${esc(i.code)}')" class="w-9 h-9 rounded-lg border border-slate-300 text-slate-700 inline-flex items-center justify-center press-effect" aria-label="고치기" title="고치기"><span class="msr msr-18" aria-hidden="true">edit</span></button>
                <button type="button" data-stock-del onclick="stockRemoveItem('${esc(storeId)}','${esc(i._catId)}','${esc(i.code)}')" class="w-9 h-9 rounded-lg border border-rose-200 text-rose-600 inline-flex items-center justify-center press-effect" aria-label="빼기" title="이 카테고리에서 빼기"><span class="msr msr-18" aria-hidden="true">delete</span></button>
            </span>` : ''}
        </div>`).join('')}
    </div>
    ${left > 0 ? `<button type="button" id="btn-stock-more" onclick="A.ui.stockLimit += STOCK_STEP; renderStockList('${esc(storeId)}')" class="w-full h-11 rounded-xl border border-slate-300 bg-white text-slate-800 text-sm font-extrabold inline-flex items-center justify-center gap-1 press-effect"><span class="msr msr-18" aria-hidden="true">expand_more</span>더보기 (남은 ${num(left)}개)</button>` : ''}`;
}
// 카테고리 문서의 items 를 거래로 바꾸고 작업 기록을 함께 남김. change(items) 가 문자열을 돌려주면 그 글을 오류로 돌려줌
async function stockChange(storeId, catId, change, log) {
    const ref = F.doc(db, 'stores', storeId, 'categories', catId);
    let msg = null;
    await F.runTransaction(db, async tx => {
        msg = null;
        const snap = await tx.get(ref);
        if (!snap.exists()) { msg = '카테고리가 지워졌습니다. 새로 불러와 주세요.'; return; }
        const items = Array.isArray(snap.data().items) ? snap.data().items.map(x => ({ ...x })) : [];
        const err = change(items);
        if (typeof err === 'string') { msg = err; return; }
        tx.update(ref, { items, updatedAt: Date.now() });
        tx.set(F.doc(F.collection(db, 'adminLogs')), log);
    });
    if (msg) return msg;
    A.logs = null;
    await loadCategories(storeId, true);
    renderStockList(storeId);
    return null;
}
const stockStore = id => A.stores.find(x => x.id === id) || { id, name: '' };
const stockCatName = (storeId, catId) => ((storeCache(storeId).categories || []).find(c => c.id === catId) || {}).name || '카테고리';
function stockPrice(v) {
    const t = String(v || '').replace(/[,\s원]/g, '');
    if (!t) return 0;
    if (!/^\d{1,8}$/.test(t)) return null;
    return Number(t);
}
async function stockEditItem(storeId, catId, code) {
    if (!isSuper()) return;
    const cat = (storeCache(storeId).categories || []).find(c => c.id === catId);
    const it = cat && (cat.items || []).find(x => String(x.code) === String(code));
    if (!it) { toast('상품을 찾지 못했습니다. 새로 불러와 주세요.', 'error'); return; }
    const st = stockStore(storeId);
    await askDialog({
        title: '상품 고치기',
        message: `${st.name || ''} · ${cat.name || ''} · 바코드 ${code}`,
        fields: [
            { id: 'name', label: '상품명', value: it.name || '', max: 80 },
            { id: 'price', label: '판매가 (원, 비우면 미입력)', value: Number(it.price) > 0 ? String(it.price) : '', max: 10, placeholder: '예: 4500' }
        ],
        confirmText: '저장',
        onConfirm: async v => {
            if (!v.name) return '상품명을 적어 주세요.';
            const price = stockPrice(v.price);
            if (price == null) return '판매가는 숫자만 적어 주세요.';
            const before = `${it.name || ''} / ${Number(it.price) > 0 ? won(it.price) : '미입력'}`;
            const after = `${v.name} / ${price > 0 ? won(price) : '미입력'}`;
            if (before === after) return null;
            const bad = await stockChange(storeId, catId, items => {
                const x = items.find(y => String(y.code) === String(code));
                if (!x) return '그사이 상품이 빠졌습니다.';
                x.name = v.name; x.price = price; x.hasPrice = price > 0;
            }, newLog('store_item_edit', { storeId, storeName: st.name, detail: `${cat.name} · ${code}: ${before} → ${after}` }));
            if (bad) return bad;
            toast('저장했습니다.', 'success');
            return null;
        }
    });
}
async function stockRemoveItem(storeId, catId, code) {
    if (!isSuper()) return;
    const cat = (storeCache(storeId).categories || []).find(c => c.id === catId);
    const it = cat && (cat.items || []).find(x => String(x.code) === String(code));
    if (!it) return;
    const st = stockStore(storeId);
    await askDialog({
        title: '이 카테고리에서 뺄까요?',
        message: `${it.name || '(이름 없음)'} (${code})을(를) ${st.name || ''} 매장의 '${cat.name || ''}' 카테고리에서 뺍니다. 다음 재고조사부터 이 상품이 나오지 않습니다.`,
        confirmText: '빼기', danger: true,
        onConfirm: async () => {
            const bad = await stockChange(storeId, catId, items => {
                const k = items.findIndex(y => String(y.code) === String(code));
                if (k < 0) return '그사이 상품이 빠졌습니다.';
                items.splice(k, 1);
            }, newLog('store_item_remove', { storeId, storeName: st.name, detail: `${cat.name} · ${code} ${it.name || ''}` }));
            if (bad) return bad;
            toast('뺐습니다.', 'success');
            return null;
        }
    });
}
async function stockAddItem(storeId) {
    if (!isSuper()) return;
    const cats = storeCache(storeId).categories || [];
    if (!cats.length) { toast('카테고리가 없어 추가할 수 없습니다.', 'error'); return; }
    const st = stockStore(storeId);
    const cur = cats.some(c => c.id === A.ui.stockCat) ? A.ui.stockCat : cats[0].id;
    await askDialog({
        title: '상품 추가',
        message: `${st.name || ''} 매장`,
        fields: [
            { id: 'cat', label: '카테고리', type: 'select', value: cur, options: cats.map(c => ({ value: c.id, label: `${c.name || '카테고리'} (${(c.items || []).length}개)` })) },
            { id: 'code', label: '바코드', max: 32, placeholder: '예: 8801234567893' },
            { id: 'name', label: '상품명', max: 80 },
            { id: 'price', label: '판매가 (원, 비우면 미입력)', max: 10, placeholder: '예: 4500' }
        ],
        confirmText: '추가',
        onConfirm: async v => {
            const code = String(v.code || '').replace(/\s+/g, '');
            if (!/^[0-9A-Za-z]{4,32}$/.test(code)) return '바코드는 숫자·영문 4~32자로 적어 주세요.';
            if (!v.name) return '상품명을 적어 주세요.';
            const price = stockPrice(v.price);
            if (price == null) return '판매가는 숫자만 적어 주세요.';
            const catName = stockCatName(storeId, v.cat);
            const bad = await stockChange(storeId, v.cat, items => {
                if (items.some(y => String(y.code) === code)) return `'${catName}'에 이미 있는 바코드입니다.`;
                items.push({ code, name: v.name, price, hasPrice: price > 0, systemQty: 0 });
            }, newLog('store_item_add', { storeId, storeName: st.name, detail: `${catName} · ${code} ${v.name} / ${price > 0 ? won(price) : '미입력'}` }));
            if (bad) return bad;
            A.ui.stockCat = v.cat;
            renderStockList(storeId);
            toast('추가했습니다.', 'success');
            return null;
        }
    });
}

'''
s = s[:i0] + NEW + s[i1:]
open(P, 'w', encoding='utf-8').write(s)
print('admin r92 ok')

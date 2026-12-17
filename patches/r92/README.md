# r92 변경 (사이트에는 영향 없음 — 합치기용)

1. **앱 홈 [전체 상품]** — `patch_all_products.py`
   - 원본(읽기 쉬운) 앱 HTML에 적용: `python3 patch_all_products.py <입력.html> [출력.html]` 형식 대신, 스크립트 안의 경로를 확인한 뒤 실행.
   - 끼워 넣는 위치(앵커): `#dash-staff-category-hint` 앞(홈 버튼), `<div id="modal-rcv-share-save" ` 앞(시트), `// 홈 [재고조사] 칸: 카테고리 고르기` 앞(JS), `renderDashboardCategories` 안(개수 갱신).
   - 30개씩 보이고 [더보기]로 30개씩 추가. 카테고리가 달라도 같은 바코드는 한 번만.
   - 테스트: `test_r92.js` (10개 확인).
2. **관리자 매장 [상품] 탭** — `patch_admin_products.py` (staging/admin.html 에 이미 반영됨, 2026.12.18-1)
   - 테스트: `test_r92_admin.js` (22개 확인).
3. **보안 규칙**: 최고관리자가 `stores/{id}/categories/{cat}` 의 `items`·`updatedAt` 만 바꿀 수 있게 추가 (2026-12-18 반영 완료).

모양 인식(2026.12.17-5 ~ -8) 작업 원본에 1번을 적용해서 테스트 버전으로 올리면 됩니다.

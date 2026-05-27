# 수작업 카테고리 보강 데이터 (~30 examples)

## 목적
Self-generated positive 만으로 부족한 카테고리를 메우는 수작업 시나리오.

## 목표 분포 (PLAN.md §Phase 3b)
- `search_flow/`     × 10 — fill + press Enter + expect URL
- `capture_variable/` × 10 — text capture + toChangeFromStored
- `multi_page/`       × 10 — 3페이지 traversal

각 시나리오 파일은 단일 suite 형식 (`{suiteId, title, ..., scenarios: [...]}`)
시나리오 1개 이상 포함. `build_sft_dataset.py` 가 자동 병합.

## 파일 명명
`<category>_<site>_<n>.json`

예시:
- `search_flow/search_naver_01.json`
- `capture_variable/capture_kakaobank_01.json`
- `multi_page/multi_google_01.json`

## 작성 가이드라인

### search_flow 필수 요소
1. `preconditions[0]` = `{type: "goto", url: "/"}`
2. `steps`:
    - `fill` on search input nodeId, input.valueTemplate=`${data.searchQuery}`
    - `press` on same nodeId, key=`Enter`, expectedSignals=[`urlChanged`]
    - `expect` matcher=`toContainURL`, value=`/search` 또는 도메인별 path
3. `data` = `{"searchQuery": "테스트"}`
4. `tags` = `[@search, @smoke]`

### capture_variable 필수 요소
1. `steps`:
    - `capture` kind=`text` (또는 innerText), saveAs=`baseline_text`,
      targetRef=특정 요소 nodeId
    - `click` 같은 페이지 내 다른 액션 (탭/필터 등)
    - `expect` matcher=`toChangeFromStored`, storedKey=`baseline_text`,
      targetRef=같은 페이지 같은 요소
2. **금지**: URL 변경 비교 (toChangeFromStored 는 same-page text 만)

### multi_page 필수 요소
1. 시나리오가 2+ 페이지를 거쳐야 함 (e.g. /, /NOTICE, /more.html)
2. 각 페이지 방문 사이에 `goto` 또는 click+urlChanged 로 이동
3. 각 페이지에서 최소 1개 `expect` 또는 `capture`

## 검증
작성 후 build_sft_dataset.py 가 검증을 수행하지만, 사전에 다음 체크리스트:

- [ ] 모든 nodeId 가 입력 analysis-summary 에 존재하는가
- [ ] step type 이 2가지 이상인가 (waitFor only X)
- [ ] data 필드에 nodeId 가 들어가지 않았는가
- [ ] expectedSignals 가 click/fill/press 같은 action step 에만 있는가
- [ ] expect step 은 assertion={matcher, value} 형식인가

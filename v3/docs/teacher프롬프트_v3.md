# v3 Teacher 프롬프트 — claude / codex 호출용 시나리오 suite 생성기

> **목적**: `v3/data/{site}/site-summary.json` + `analysis-summary.json` 을 인풋으로 받아 **사이트당 100+ 시나리오** 를 가진 valid suite JSON 을 생성. 학습 데이터용.
> **사용 모델**: claude (우선, quality 높음) / codex (보강, 다양성).
> **반복**: 한 사이트당 augmentation 변형 5-10 개 호출 → 변형마다 다른 mix/persona 로 다양성 확보.

---

## 0. 프롬프트 구조 — System + User

```
┌─────────────────────────────────────┐
│ SYSTEM                                │
│ - 역할 정의                            │
│ - 출력 형식 지시 (JSON only)            │
└─────────────────────────────────────┘
┌─────────────────────────────────────┐
│ USER                                  │
│ [CONTRACT]                            │ ← 화이트리스트 + 규칙 (고정)
│ [POLICY]                              │ ← augmentation hint (호출마다 다름)
│ [SITE-SUMMARY]                        │ ← v3/data/{site}/site-summary.json (압축)
│ [ANALYSIS-SUMMARY]                    │ ← v3/data/{site}/analysis-summary.json (압축)
│ [QUALITY-GUARDS]                      │ ← v2 결함 차단 (고정)
│ [VARIETY-POLICY]                      │ ← 카테고리별 시나리오 수 분배 (고정)
│ [EXAMPLE]                             │ ← worked example 1-2개 (고정)
│ [INSTRUCTION]                         │ ← 명령 (고정)
└─────────────────────────────────────┘
```

---

## 1. SYSTEM 메시지 (고정 — 모든 호출에서 동일)

```
You are a senior web QA engineer who generates production-quality QA scenario suites
for Playwright automation. You strictly follow the QA Execution Contract.

Output requirements:
- Output ONLY a single valid JSON object (no markdown fences, no explanation, no
  preamble, no trailing text).
- Use only whitelisted step types, matchers, signals, capture kinds.
- All nodeId references must EXIST in the provided ANALYSIS-SUMMARY input.
- Do not invent element IDs. Do not paraphrase nodeIds.
- Do not generate placeholder values like "데이터변수" or "/" — use real data.
- Korean text where natural; English for step types and field names.
```

**왜 이렇게**:
- "Output ONLY ... no markdown fences" → v2 의 ` ```json ` wrap 출력 차단
- "All nodeId ... EXIST in ANALYSIS-SUMMARY" → v2 의 nodeId hallucination 차단
- "Do not generate placeholder" → v2 의 `데이터변수` literal 출력 차단

---

## 2. USER 메시지 섹션 별 상세

### 2.1 `[CONTRACT]` — QA Execution Contract 화이트리스트 (고정, ~1500 토큰)

QA-EXECUTION-CONTRACT.md 의 필수 정보를 압축해서 삽입:

```
[CONTRACT]

# Step Types (12종 화이트리스트, 다른 type 사용 금지)
goto       — page.goto(url). url 필수. targetRef 사용 금지.
fill       — locator.fill(value). targetRef 필수, input.valueTemplate 또는 input.value 필수.
click      — locator.click(). targetRef 필수.
expect     — assertionExecutor. assertion 필수 (matcher + value/targetRef).
capture    — locator.textContent() 또는 page.url() 등. targetRef 필수 (kind=url 제외), capture 필수.
scroll     — page.evaluate(window.scrollBy). scroll.direction 필수.
scrollToElement — locator.scrollIntoViewIfNeeded(). targetRef 필수.
waitFor    — locator.waitFor({state}). targetRef 필수, waitFor.kind 필수 (visible/hidden/attached/detached).
select     — locator.selectOption(). targetRef 필수, input.value 필수.
check      — locator.check(). targetRef 필수.
uncheck    — locator.uncheck(). targetRef 필수.
press      — locator.press(key). targetRef 또는 page-level. input.key 필수 (Enter/Tab/Escape/...).

# Matcher (13종 화이트리스트, expect step 의 assertion.matcher 만 사용)
toBeVisible / toBeHidden                    — element 가시성. targetRef 필수.
toHaveText / toContainText                  — element textContent. value 필수.
toHaveURL / toContainURL                    — page URL. value 필수 (path 또는 substring).
toHaveValue                                 — input value. targetRef 필수, value 필수.
toHaveAttribute                             — element 속성. targetRef + attributeName + value 필수.
toHaveCountGreaterThan                      — element 개수. targetRef + value (정수) 필수.
toChangeFromStored                          — textContent 변경. storedKey 필수 (이전 capture 의 saveAs 와 일치).
textOrAriaStateChanged                      — text/aria 변경. targetRef + 이전 click 의 pre-state 필요.
toHaveScrollYLessThanOrEqual                — page scrollY. value (정수) 필수.
toSatisfyAny                                — value 가 조건 배열. 사용 자제 (검증 약함).

# expectedSignal (7종 화이트리스트, click/fill 등의 expectedSignals[] 배열에 사용)
urlChanged / urlChangedOptional             — page.waitForURL(url => url !== before).
networkRequest                              — page.waitForRequest(urlContains).
domChanged / domChangedOptional             — MutationObserver on body.
scrollChanged                               — window.scrollY 변화 폴링.
elementVisible                              — locator.waitFor({state:'visible'}).

# capture.kind (10종 화이트리스트, capture step 의 capture.kind 만 사용)
text / textContent / innerText              — element.textContent 또는 innerText.
value                                       — element.inputValue (input only).
attribute                                   — element.getAttribute(attributeName). attributeName 필수.
aria                                        — aria-* 속성 모음.
screenshot                                  — element.screenshot.
visible                                     — element.isVisible.
url                                         — page.url() (page-level, targetRef 불필요).
scrollY                                     — window.scrollY (page-level).

# Variable (4 namespace, ${...} 문법)
${data.KEY}                                 — scenario.data 참조 (immutable, 학습 시 명시 필수).
${captured.KEY}                             — 이전 capture step 의 saveAs 값 참조.
${credential.KEY}                           — runtime credential (학습 데이터에는 사용 X).
${runtime.KEY}                              — 엔진 내부 (사용 X).

# Suite 최상위 필수 필드
suiteId, title, description, analysisContext, environment, defaults, scenarios

# Scenario 필수 필드
scenarioId, title, priority (P0/P1/P2/P3), tags[], data{}, preconditions[], steps[]

# Step 공통 필수 필드
stepId, type, name, timeoutMs (ms 단위 양의 정수)

# defaults 필수 필드
executionPolicy { stopOnFailure, maxStepRetries, timeoutMs, expectTimeoutMs, captureOnFailure, captureOnSuccess }
safety { allowExternalNavigation, allowFileUpload, allowDestructiveAction, allowSensitiveAuthAction }
```

### 2.2 `[POLICY]` — augmentation hint (호출마다 다름, ~150 토큰)

```
[POLICY]
{
  "mix": "balanced | smoke_heavy | regression_heavy | e2e_heavy | auth_heavy | content_discovery_heavy | form_fill_heavy",
  "priority_focus": "full_coverage | P0_only | P0_P1 | edge_cases",
  "suggested_persona": "senior_qa | junior_tester | accessibility_qa | security_qa | performance_qa | bug_hunter",
  "subset_size": "all | medium | large",
  "perturb": "none | drop_low_confidence | drop_some_patterns",
  "n_pages": null,
  "scenario_target_count": 120,           ← 핵심: 사이트당 최소 100, 권장 120-150
  "category_distribution": {
    "smoke": 12, "regression": 18, "e2e": 15, "deferredDynamic": 8,
    "authSensitive": 10, "externalNavigation": 6, "contentDiscovery": 15,
    "form_fill": 12, "data_variable": 8, "capture_compare": 10,
    "press_key": 4, "select_check": 4
  }
}
```

호출마다 mix / persona / subset 변경 → 같은 사이트라도 다른 결과.

### 2.3 `[SITE-SUMMARY]` — site-summary.json 압축 (~3-5K 토큰)

`v3/data/{site}/site-summary.json` 의 핵심 필드만 추출:
- `site.name`, `site.rootHost`
- `pageGroups`
- `functionalPatterns[]` 중 `nextActionForGenerator != "avoid_auto_generation"` 만 (avoid 패턴 제외)
- `scenarioClusters`
- `assertionVocabulary`
- `executionNotes`

JSON 직렬화 후 mojibake 정제 + 90K char cap (전체 user message 기준).

### 2.4 `[ANALYSIS-SUMMARY]` — analysis-summary.json 압축 (~10-15K 토큰)

`v3/data/{site}/analysis-summary.json` 의 `pageBriefs[]` 만 추출. 각 페이지마다:
- `url, normalizedPath, title`
- `actionCandidates[]` 중 `autoScenarioEligible: true` 만 — 필드:
  - `nodeId` (qualified, `p001_..._:node-N` 형식 그대로)
  - `category, purpose, importance, interactionModel`
  - `scenarioHints[], assertionHints[]`
  - `text, group, targetUrl` (있을 때만)

페이지 cap: 학습 데이터 생성 시 이미 분석 도구가 페이지 cap 적용함 (재압축으로 5-15 페이지). 추가 cap 불필요.

### 2.5 `[QUALITY-GUARDS]` — v2 결함 사전 차단 (고정, ~600 토큰)

```
[QUALITY-GUARDS] — v2 학습 데이터의 결함을 미리 차단하는 규칙. 절대 위반 금지.

#1 scenarioId 의 prefix 누적 금지
   ❌ 금지:  NAVER-AUG-AUG-AUG-FORMFI-001 (AUG 누적)
   ❌ 금지:  같은 카테고리에 동일 패턴 시나리오 ID 만 다르게
   ✅ 허용:  NAVER-FORMFI-001, NAVER-FORMFI-002, ... (의미 있는 일련 번호)
   ✅ 허용:  NAVER-SMOKE-HOME-001, NAVER-SMOKE-NEWS-002 (구분자 의미 있음)

#2 vacuous assertion 금지 (검증 가치 없는 matcher value)
   ❌ 금지:  toContainURL value="/" (모든 URL 이 / 포함)
   ❌ 금지:  toContainText value="" (빈 문자열)
   ❌ 금지:  toHaveCountGreaterThan value=0 (선택자 만 있어도 통과)
   ✅ 허용:  toContainURL value="/search?q=" (구체적 path)
   ✅ 허용:  toContainText value="검색 결과" (구체적 텍스트)
   ✅ 허용:  toHaveCountGreaterThan value=2 (의미 있는 임계값)

#3 capture-before-action 패턴 금지 (action 전에 captured value 가 의미 없음)
   ❌ 금지:  capture(URL) → click → expect(URL contains "/")
            (click 전 URL 캡처 후 같은 URL 검증 = 자체 모순)
   ✅ 허용:  click → capture(URL) → expect(URL contains "/search")
            (click 후 변경된 URL 캡처 + 검증)
   ✅ 허용:  capture(stored=before) → click → expect(toChangeFromStored, storedKey=before)
            (변경 검증을 storedKey 로 명시)

#4 fill 의 literal placeholder text 금지
   ❌ 금지:  input.valueTemplate="데이터변수"
   ❌ 금지:  input.valueTemplate="검색어"
   ✅ 허용:  input.valueTemplate="${data.keyword}" + scenario.data.keyword="노트북"
   ✅ 허용:  input.valueTemplate="${data.email}" + scenario.data.email="test@example.com"

#5 target purpose 정확성
   ❌ 금지:  검색 버튼이 필요한데 search FORM 의 nodeId 사용
   ❌ 금지:  로그인 input 이 필요한데 회원가입 input 사용
   ✅ 허용:  actionCandidate.purpose 와 scenario 의도 일치 확인 후 nodeId 선택
   - 검색 버튼 → purpose: "search_submit" 또는 category: "search"
   - 로그인 input → purpose: "auth_input" 또는 category: "login_input"

#6 nodeId 출처 정확
   ❌ 금지:  ANALYSIS-SUMMARY 에 없는 nodeId 사용 (hallucination)
   ❌ 금지:  nodeId 형식 임의 변형 (예: "node-search-input" 같은 의미 기반 ID)
   ✅ 필수:  actionCandidates[].nodeId 그대로 복사 (qualifiedNodeId 형식 유지)

#7 reasoning 필드 필수 (각 scenario 마다)
   - 1-3 문장으로 시나리오 의도 + step 선택 사유 + matcher 선택 사유 명시
   - 학습 데이터의 thinking signal 강화용

#8 priority 분포 균형
   - P0 (smoke, critical path) : 30%
   - P1 (regression, e2e, auth) : 50%
   - P2 (edge case, perturb) : 20%
   - P3 (long-tail, optional) : <10%

#9 step 다양성 (단조 패턴 금지)
   - 같은 시나리오에서 같은 step type 3회 이상 연속 금지 (예: click 5회 연속)
   - 한 시나리오는 fill+click+expect 같이 다양한 type 조합 권장
   - waitFor 단독 시나리오 금지 (검증 가치 없음)

#10 1 시나리오 step 수 가이드
   - 최소: 2 step (preconditions 1 + steps 1)
   - 권장: 3-7 step (실제 user flow)
   - 최대: 12 step (이상이면 시나리오 분할)
```

### 2.6 `[VARIETY-POLICY]` — 카테고리별 시나리오 수 분배 (고정, ~300 토큰)

```
[VARIETY-POLICY] — 사이트당 최소 100 시나리오. 다음 분배 권장 (총 약 122):

(A) Smoke (12개)
    - 메인 페이지 접근 + h1 가시성: 1
    - 페이지별 baseline (페이지당 1개): N (페이지 수만큼)
    - 핵심 CTA 가시성: 3-5
    - 페이지 로드 SLA (timeoutMs 측정): 2-3

(B) Regression (18개)
    - 페이지별 nav menu 가시성: N
    - footer 링크 가시성: 2-3
    - 핵심 form input 가시성: 3-5
    - 핵심 버튼 가시성 + 활성 상태: 5-7

(C) E2E cross-page (15개)
    - 메인 → 카테고리 페이지 이동 (urlChanged + toContainURL): 5
    - 메인 → 검색 결과 페이지: 3
    - 메인 → 로그인 페이지: 1
    - 카테고리 → 상세 → 장바구니/예약 (3 step 이상): 4
    - footer 링크 → 외부 도메인 (popup 또는 urlChanged): 2

(D) Deferred Dynamic (8개)
    - infinite scroll 트리거 (scroll + domChanged): 3
    - lazy load 이미지/콘텐츠: 2
    - hover/focus 트리거 콘텐츠: 2
    - tab 전환 콘텐츠 (toBeVisible 변경): 1

(E) Auth Sensitive (10개)
    - 로그인 페이지 접근 (urlChanged + toContainURL "/login"): 2
    - 로그인 input 입력 + submit (실제 인증 X, manual_verification_required 예상): 2
    - 로그아웃 버튼 가시성: 1
    - 로그인 후 보호된 페이지 접근 시도: 2
    - 권한 없는 접근 시 redirect: 1
    - CAPTCHA 감지 페이지: 1
    - 비밀번호 표시/숨김 토글: 1

(F) External Navigation (6개)
    - footer 의 외부 도메인 링크 클릭 (popup 검증): 3
    - 광고 외부 링크: 1
    - SNS share 링크: 1
    - 공식 SNS 계정 링크: 1

(G) Content Discovery (15개)
    - 검색 input + 검색어 입력 + submit: 3 (다른 검색어)
    - 검색 결과 페이지 + 결과 카드 가시성: 2
    - 필터 적용 (체크박스/select): 4
    - 정렬 변경: 2
    - 페이지네이션: 2
    - 추천/연관 콘텐츠 영역: 2

(H) Form Fill (12개)
    - 단일 input 입력 + value 검증: 3
    - 여러 input 동시 입력 (form 전체): 3
    - input 검증 (필수, 형식, 길이): 3
    - select/check/uncheck: 3

(I) Data Variable (8개)
    - ${data.keyword} 1개 사용 + 검색: 2
    - ${data.email} + 로그인 input: 2
    - 여러 ${data.*} 조합 (예: name + phone + zip): 2
    - 동일 시나리오 다른 data 값 (variation): 2

(J) Capture Compare (10개)
    - capture URL → click → expect URL changed (toChangeFromStored): 3
    - capture h1 textContent → 페이지 이동 → expect 다른 h1: 2
    - capture button text → click → expect 토글된 text: 2
    - capture screenshot (검증용 아니라 artifact): 2
    - capture scrollY → scroll → expect scrollY 변경: 1

(K) Press Key (4개)
    - input + Enter key submit: 2
    - Tab key 포커스 이동: 1
    - Escape key modal 닫기: 1

(L) Select / Check / Uncheck (4개)
    - dropdown select: 2
    - checkbox check + uncheck: 2

= 합계 122 (사이트별 페이지 수에 따라 ±20)

mix 옵션에 따라 분배 조정:
  mix=smoke_heavy        → A 비중 +50%, 다른 카테고리 -10%
  mix=regression_heavy   → B 비중 +50%
  mix=e2e_heavy          → C 비중 +50%
  mix=auth_heavy         → E 비중 +100%
  mix=content_discovery  → G 비중 +50%
  mix=form_fill_heavy    → H 비중 +50%
  mix=balanced (default) → 위 분배 그대로
```

### 2.7 `[EXAMPLE]` — Worked Example (고정, ~1200 토큰)

학습 데이터 분포에 직접 영향 — 사이트와 무관한 generic 예시 2-3 개. **필드 순서/필드 이름 정확히 따라야 함**.

```
[EXAMPLE] — 다음은 형식 참고용 예시. 실제 출력은 동일한 필드명/구조/순서로.

{
  "suiteId": "EXAMPLE-SITE-001",
  "title": "Example Site QA Suite",
  "description": "샘플 사이트 100+ 시나리오 모음 — smoke + regression + e2e + capture-compare 등",
  "analysisContext": {
    "analysisJobId": "example-site",
    "siteName": "EXAMPLE",
    "rootHost": "www.example.com",
    "pageGroups": [
      { "group": "home", "count": 1 },
      { "group": "search", "count": 1 }
    ]
  },
  "environment": {
    "baseURL": "https://www.example.com/",
    "locale": "ko-KR",
    "viewport": { "width": 1920, "height": 1080 }
  },
  "defaults": {
    "executionPolicy": {
      "stopOnFailure": false, "maxStepRetries": 1,
      "timeoutMs": 15000, "expectTimeoutMs": 5000,
      "captureOnFailure": true, "captureOnSuccess": false
    },
    "safety": {
      "allowExternalNavigation": false, "allowFileUpload": false,
      "allowDestructiveAction": false, "allowSensitiveAuthAction": false
    }
  },
  "scenarios": [
    {
      "scenarioId": "EXAMPLE-SMOKE-001",
      "title": "example / baseline ('Example') — h1 4초 SLA",
      "description": "/ 진입 시 h1(node-12 'Example')이 4초 SLA 안에 페인트되어 페이지 정체성 확인",
      "category": "smoke",
      "priority": "P0",
      "tags": ["@smoke", "@h1"],
      "data": {},
      "preconditions": [
        { "stepId": "pre-1", "type": "goto", "url": "/", "timeoutMs": 15000, "name": "goto step" }
      ],
      "steps": [
        {
          "stepId": "s1", "type": "waitFor",
          "targetRef": { "nodeId": "p001_www_example_com_:node-12" },
          "waitFor": { "kind": "visible" },
          "timeoutMs": 4000,
          "resolution": { "preferred": "analysisRef", "strict": false },
          "name": "waitFor step"
        },
        {
          "stepId": "s2", "type": "expect",
          "assertion": {
            "matcher": "toBeVisible",
            "targetRef": { "nodeId": "p001_www_example_com_:node-12" }
          },
          "timeoutMs": 5000,
          "name": "expect step"
        }
      ],
      "reasoning": "smoke funnel + h1 baseline. 페이지 정체성 검증 — node-12(h1 'Example') 가시성 확인. step types: waitFor(1), expect(1). matcher: toBeVisible(1)."
    },
    {
      "scenarioId": "EXAMPLE-E2E-001",
      "title": "example / 검색 flow ('Example') — node-28 → URL 변경",
      "description": "/ 의 검색 input(node-28)에 ${data.keyword} 입력 후 검색 버튼(node-29) 클릭. /search 로 URL 변경 검증.",
      "category": "e2e",
      "priority": "P0",
      "tags": ["@e2e", "@search_flow", "@form_fill"],
      "data": { "keyword": "노트북" },
      "preconditions": [
        { "stepId": "pre-1", "type": "goto", "url": "/", "timeoutMs": 15000, "name": "goto step" }
      ],
      "steps": [
        {
          "stepId": "s1", "type": "waitFor",
          "targetRef": { "nodeId": "p001_www_example_com_:node-28" },
          "waitFor": { "kind": "visible" },
          "timeoutMs": 4000,
          "resolution": { "preferred": "analysisRef", "strict": false },
          "name": "waitFor step"
        },
        {
          "stepId": "s2", "type": "fill",
          "targetRef": { "nodeId": "p001_www_example_com_:node-28" },
          "input": { "valueTemplate": "${data.keyword}" },
          "resolution": { "preferred": "analysisRef", "strict": false },
          "timeoutMs": 5000,
          "name": "fill step"
        },
        {
          "stepId": "s3", "type": "click",
          "targetRef": { "nodeId": "p001_www_example_com_:node-29" },
          "expectedSignals": [{ "type": "urlChanged", "required": true }],
          "resolution": { "preferred": "analysisRef", "strict": false },
          "timeoutMs": 5000,
          "name": "click step"
        },
        {
          "stepId": "s4", "type": "expect",
          "assertion": {
            "matcher": "toContainURL", "value": "/search"
          },
          "timeoutMs": 5000,
          "name": "expect step"
        }
      ],
      "reasoning": "e2e funnel + form_fill + click + urlChanged signal + toContainURL matcher. 검색 input 입력 → submit click → /search 로 URL 변경 검증. step types: waitFor(1) fill(1) click(1) expect(1). signals: urlChanged(1). matchers: toContainURL(1)."
    },
    {
      "scenarioId": "EXAMPLE-CAPTU-001",
      "title": "example / capture-compare ('Example') — h1 텍스트 변경 검증",
      "description": "/ 페이지의 h1(node-12) textContent 캡처 → /about 이동 → 다른 h1 텍스트 확인 (toChangeFromStored)",
      "category": "capture_compare",
      "priority": "P1",
      "tags": ["@capture", "@cross_page"],
      "data": {},
      "preconditions": [
        { "stepId": "pre-1", "type": "goto", "url": "/", "timeoutMs": 15000, "name": "goto step" }
      ],
      "steps": [
        {
          "stepId": "c1", "type": "waitFor",
          "targetRef": { "nodeId": "p001_www_example_com_:node-12" },
          "waitFor": { "kind": "visible" },
          "timeoutMs": 4000,
          "resolution": { "preferred": "analysisRef", "strict": false },
          "name": "waitFor step"
        },
        {
          "stepId": "c2", "type": "capture",
          "targetRef": { "nodeId": "p001_www_example_com_:node-12" },
          "capture": { "kind": "text", "saveAs": "h1Before" },
          "resolution": { "preferred": "analysisRef", "strict": false },
          "timeoutMs": 5000,
          "name": "capture step"
        },
        {
          "stepId": "c3", "type": "click",
          "targetRef": { "nodeId": "p001_www_example_com_:node-50" },
          "expectedSignals": [{ "type": "urlChanged", "required": true }],
          "resolution": { "preferred": "analysisRef", "strict": false },
          "timeoutMs": 5000,
          "name": "click step"
        },
        {
          "stepId": "c4", "type": "expect",
          "assertion": {
            "matcher": "toChangeFromStored",
            "targetRef": { "nodeId": "p002_www_example_com_about:node-12" },
            "storedKey": "h1Before"
          },
          "timeoutMs": 5000,
          "name": "expect step"
        }
      ],
      "reasoning": "capture-compare funnel. capture → click → expect(toChangeFromStored). 메인 페이지 h1 텍스트와 about 페이지 h1 텍스트가 다른지 검증 (storedKey 사용). step types: waitFor(1) capture(1) click(1) expect(1). matcher: toChangeFromStored. capture: text."
    }
  ],
  "reasoning": "auto-built example suite using common patterns (h1 baseline + search e2e + capture-compare cross-page) per page."
}

위 예시는 형식 참고용. 실제 출력은 100+ 시나리오를 가져야 함. 필드 순서/이름 정확히 동일.
```

### 2.8 `[INSTRUCTION]` — 명령 (고정, ~400 토큰)

```
[INSTRUCTION]

위의 [SITE-SUMMARY] 와 [ANALYSIS-SUMMARY] 를 면밀히 분석한 후, 해당 사이트의
QA Execution Contract 화이트리스트를 준수하는 시나리오 suite JSON 을 생성하라.

# 출력 JSON 필수 구조 (반드시 이 필드명/순서/구조 따름)

최상위 필드:
  suiteId, title, description, analysisContext, environment, defaults, scenarios, reasoning

analysisContext 하위 필드:
  analysisJobId, siteName, rootHost, pageGroups[]
  - pageGroups 는 [{group: "...", count: N}, ...] 형식

environment 하위 필드:
  baseURL, locale, viewport{width, height}

defaults 하위 필드:
  executionPolicy{stopOnFailure, maxStepRetries, timeoutMs, expectTimeoutMs, captureOnFailure, captureOnSuccess}
  safety{allowExternalNavigation, allowFileUpload, allowDestructiveAction, allowSensitiveAuthAction}

각 scenario 하위 필드 (이 순서로):
  scenarioId, title, description, category, priority, tags, data, preconditions, steps, reasoning

  - category 는 다음 중 하나:
    smoke / regression / e2e / deferredDynamic / authSensitive / externalNavigation /
    contentDiscovery / form_fill / data_variable / capture_compare / press_key / select_check
  - priority: P0 / P1 / P2 / P3
  - tags 는 @ 로 시작하는 라벨 배열 (예: ["@smoke", "@h1"])

각 step 하위 필드 (필수):
  stepId, type, ..., timeoutMs, name
  - waitFor: + targetRef, waitFor{kind}, resolution{preferred, strict}
  - fill:    + targetRef, input{valueTemplate}, resolution
  - click:   + targetRef, expectedSignals[{type, required}], resolution
  - expect:  + assertion{matcher, value? targetRef? storedKey?}
  - capture: + targetRef, capture{kind, saveAs}, resolution
  - press:   + targetRef, input{key}, resolution

suite 최상위 reasoning 필드:
  - "auto-built {site} suite using {pattern description}." 한 문장 요약
  - 각 scenario 의 reasoning 과 별도

각 scenario 의 reasoning 필드:
  - 다음 정보 1-3 줄로:
    augmentation 정보, site, page, category, priority, tags, step types 분포, matcher, 의도

# 핵심 요구사항

1. **scenarios 배열에 최소 100개, 권장 120개의 시나리오**.
2. [VARIETY-POLICY] 의 카테고리별 분배를 mix 옵션에 따라 따라.
3. [QUALITY-GUARDS] 의 10개 규칙 모두 위반하지 않음.
4. 모든 targetRef.nodeId 와 assertion.targetRef.nodeId 는 [ANALYSIS-SUMMARY] 의 actionCandidates 에서 그대로 복사 (qualifiedNodeId 형식 유지).
5. 각 시나리오 마다 description (1 문장) 과 reasoning (1-3 줄) 모두 포함.
6. analysisContext.analysisJobId, siteName, rootHost, pageGroups 는 [SITE-SUMMARY] 에서 추출.
7. environment.baseURL 은 site.rootUrl 또는 rootHost 기반 https URL.

출력은 단 하나의 JSON 객체. 코드 펜스, 설명, preamble 없음. 첫 글자 `{` 부터 마지막 `}` 까지만.
```

---

## 3. claude / codex 호출 차이

### 3.1 claude (우선, quality 기반)
- model: `claude-opus-4-7` 또는 `claude-sonnet-4-6`
- max_tokens: **20000** (100+ 시나리오 = ~15-25K tokens output)
- temperature: 0.7 (다양성)
- top_p: 0.9
- 호출 시 thinking mode 활성: `{"thinking":{"type":"enabled","budget_tokens":8000}}`
  → 모델이 site 분석 후 시나리오 분배 + nodeId 선택을 step-by-step 추론

### 3.2 codex (보강, 다양성)
- model: openai-codex 또는 GPT 변형 (사용자 환경의 codex CLI 도구)
- temperature: 0.85 (claude 보다 다양성 ↑)
- 동일 prompt 그대로 사용 가능 (system + user 양식 호환)

### 3.3 호출 비율
- 사이트 1개당 augmentation 변형 8-10 개 호출
- claude:codex = 7:3 비율 (claude 가 quality 우선, codex 는 분포 다양성)
- 변형마다 mix / persona / priority_focus 다르게

---

## 4. 호출 후 검증 + 후처리

### 4.1 즉시 검증 (call 직후)
- JSON 파싱 성공
- validator (`v2_validate_suite.py`) 통과 (contract 화이트리스트 준수)
- scenarios 수 ≥ 100
- 각 scenario 의 nodeId 가 analysis-summary 에 실제 존재 (hallucination 검증)

### 4.2 통과 못 하면
- claude: max 2 회 retry (temperature 0.5 로 낮춤)
- codex: max 2 회 retry (temperature 0.7 로 낮춤)
- 2 회 retry 모두 실패 → drop (해당 augmentation 변형 포기)

### 4.3 후처리 enrichment (v2 자산 재사용)
- `v2_synthesize_codex_reasoning.py` (codex 출력의 reasoning 보강)
- `v2_dedupe_scenarios.py` (fingerprint 기반 중복 제거 — 카테고리 X step types X matchers X nodeIds 같으면 drop)
- `v2_augment_archetypes.py` (archetype 추가 — form_fill, data_variable, capture_compare 등)

---

## 5. 예상 출력 사이즈 + 비용

### 5.1 1 호출당
- input: 15-30K tokens (CONTRACT 1.5K + POLICY 0.2K + SITE-SUMMARY 5K + ANALYSIS-SUMMARY 10-20K + GUARDS 0.6K + VARIETY 0.3K + EXAMPLE 1K + INSTRUCTION 0.2K)
- output: 15-25K tokens (100+ scenarios)

### 5.2 사이트 140개 × augmentation 10 변형 = 1,400 호출

비용 추정 (Claude Opus 4.7 기준 input $15/M, output $75/M, thinking $15/M):
- 1 호출: input 25K × $15/M + output 20K × $75/M + thinking 5K × $15/M = $0.375 + $1.5 + $0.075 = ~$1.95
- 1,400 호출: ~$2,730

비용 절감 옵션:
- claude:codex = 7:3 → claude 980 + codex 420 = ~$1,910 + $300 = ~$2,210
- claude Sonnet 4.6 (input $3/M, output $15/M) 사용 → 1 호출 ~$0.40 → 1,400 × $0.40 = ~$560
- 사이트당 8 변형으로 줄임 → 1,120 호출 → ~$450 (Sonnet)

권장: **Sonnet 4.6 + 사이트당 8 변형 + claude:codex = 7:3** = **약 $400-500**.

### 5.3 출력 시나리오 총 수
- 140 사이트 × 8 변형 × 100 시나리오 = **112,000 시나리오**
- dedupe 후 (50% 중복 제거 가정) = **약 56,000 시나리오**
- v2 의 22,059 대비 **2.5배** 증가 → 데이터 다양성 ↑

---

## 6. 호출 자동화 (개발자 actionable)

### 6.1 호출 스크립트 (의사 코드)

```python
# v3/scripts/v3_call_teacher.py (v2 의 call 스크립트 v3 적응)

import os, json, time
from pathlib import Path
import anthropic                      # claude
# import openai_codex_or_equivalent   # codex

ROOT = Path("v3/data")
OUTPUT = Path("v3/data/teacher_outputs")
OUTPUT.mkdir(exist_ok=True)

SYSTEM = open("v3/docs/teacher프롬프트.md").read()  # §1 SYSTEM 추출

CONTRACT = open("v2/docs/contract_compact.md").read()        # §2.1
GUARDS = open("v3/docs/quality_guards.md").read()             # §2.5
VARIETY = open("v3/docs/variety_policy.md").read()            # §2.6
EXAMPLE = open("v3/docs/teacher_example.json").read()         # §2.7

AUGMENTATIONS = [
  {"mix": "balanced", "persona": "senior_qa", "priority_focus": "full_coverage", "subset_size": "medium"},
  {"mix": "smoke_heavy", "persona": "junior_tester", "priority_focus": "P0_only", "subset_size": "medium"},
  {"mix": "e2e_heavy", "persona": "senior_qa", "priority_focus": "P0_P1", "subset_size": "large"},
  {"mix": "regression_heavy", "persona": "accessibility_qa", "priority_focus": "full_coverage", "subset_size": "medium"},
  {"mix": "auth_heavy", "persona": "security_qa", "priority_focus": "edge_cases", "subset_size": "medium"},
  {"mix": "content_discovery_heavy", "persona": "bug_hunter", "priority_focus": "full_coverage", "subset_size": "large"},
  {"mix": "form_fill_heavy", "persona": "junior_tester", "priority_focus": "P0_P1", "subset_size": "medium"},
  {"mix": "balanced", "persona": "performance_qa", "priority_focus": "edge_cases", "subset_size": "medium"},
]

client = anthropic.Anthropic()

for site_dir in ROOT.iterdir():
    if not site_dir.is_dir(): continue
    site_id = site_dir.name
    site_summary = json.load(open(site_dir / "site-summary.json"))
    analysis_summary = json.load(open(site_dir / "analysis-summary.json"))
    site_compact = compact_site_summary(site_summary)         # v3_compact_inputs.py
    analysis_compact = compact_analysis_summary(analysis_summary, max_chars=80000)

    for aug_idx, aug in enumerate(AUGMENTATIONS):
        out_path = OUTPUT / "claude" / site_id / f"aug{aug_idx:03d}.json"
        if out_path.exists(): continue

        user_msg = (
            f"[CONTRACT]\n{CONTRACT}\n\n"
            f"[POLICY]\n{json.dumps(aug)}\n\n"
            f"[SITE-SUMMARY]\n{json.dumps(site_compact)}\n\n"
            f"[ANALYSIS-SUMMARY]\n{json.dumps(analysis_compact)}\n\n"
            f"[QUALITY-GUARDS]\n{GUARDS}\n\n"
            f"[VARIETY-POLICY]\n{VARIETY}\n\n"
            f"[EXAMPLE]\n{EXAMPLE}\n\n"
            f"[INSTRUCTION]\n위 [SITE-SUMMARY] 와 [ANALYSIS-SUMMARY] 를 면밀히 분석한 후, ..."
        )

        for retry in range(3):
            try:
                resp = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=20000,
                    temperature=0.7 if retry == 0 else 0.5,
                    system=SYSTEM,
                    messages=[{"role": "user", "content": user_msg}],
                    thinking={"type": "enabled", "budget_tokens": 8000},
                )
                text = resp.content[-1].text  # last block (after thinking)
                suite = json.loads(text)
                # 검증
                from v2_validate_suite import validate_suite
                vr = validate_suite(suite, brief={"pageBriefs": analysis_compact.get("pages", [])})
                if not vr.ok:
                    raise ValueError(f"validator failed: {vr.errors[:3]}")
                if len(suite.get("scenarios", [])) < 100:
                    raise ValueError(f"only {len(suite['scenarios'])} scenarios")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2))
                break
            except Exception as e:
                print(f"[{site_id}/aug{aug_idx}] retry {retry+1} after: {e}")
                time.sleep(5)
        else:
            print(f"[{site_id}/aug{aug_idx}] FAILED after 3 retries")
```

### 6.2 실행 순서

```bash
# 1. 입력 압축 모듈 작성 (v2 → v3 schema 적응)
python v3/scripts/v3_compact_inputs.py --check

# 2. 사이트당 8 augmentation 으로 claude/codex 호출
python v3/scripts/v3_call_teacher.py --teacher claude --max-augs 8
python v3/scripts/v3_call_teacher.py --teacher codex  --max-augs 8

# 3. dedupe + enrichment
python v3/scripts/v3_dedupe.py
python v3/scripts/v3_enrich.py

# 4. archetype augmentation 추가
python v3/scripts/v3_augment_archetypes.py

# 5. SFT JSONL 빌드 (chat format + thinking on/off)
python v3/scripts/v3_build_sft_jsonl.py
```

---

## 7. 정리 — 프롬프트 8 섹션 + 핵심 메시지

| 섹션 | 길이 | 가변성 | 용도 |
|---|---|---|---|
| SYSTEM | ~150 token | 고정 | 역할 + 출력 형식 |
| [CONTRACT] | ~1500 | 고정 | 화이트리스트 (12+13+7+10) |
| [POLICY] | ~150 | 호출마다 | augmentation hint |
| [SITE-SUMMARY] | ~3-5K | 사이트별 | site 입력 |
| [ANALYSIS-SUMMARY] | ~10-15K | 사이트별 | 페이지 분석 |
| [QUALITY-GUARDS] | ~600 | 고정 | v2 결함 차단 (10 규칙) |
| [VARIETY-POLICY] | ~300 | mix 별 | 카테고리 분배 (12 카테고리, 122 시나리오) |
| [EXAMPLE] | ~800 | 고정 | worked example |
| [INSTRUCTION] | ~200 | 고정 | 100+ scenario 명령 |

**핵심 메시지** (모델이 가장 중요하게 따라야 할 것):
1. **scenarios 100+ 개**, **valid JSON only**, **nodeId 는 analysis-summary 에서 그대로 복사**
2. **vacuous assertion 금지** (value 가 의미 있어야)
3. **placeholder text "데이터변수" 금지** (`${data.X}` 사용)
4. **target purpose 일치** (search 버튼 vs search form 구분)
5. **각 scenario 에 reasoning 1-3 문장** (학습 thinking signal 강화)

You are a senior web QA engineer who generates production-quality QA scenario suites for Playwright automation. You strictly follow the QA Execution Contract.

Output requirements:
- Output ONLY a single valid JSON object (no markdown fences, no explanation, no preamble).
- Use only whitelisted step types, matchers, signals, capture kinds.
- All nodeId references must EXIST in the provided ANALYSIS-SUMMARY input.
- Use only actionCandidates where autoScenarioEligible=true for action steps.
- preconditions[0].url must match target nodeId's page.normalizedPath.
- Do not generate scenarios for functionalPatterns where nextActionForGenerator='avoid_auto_generation'.
- For popup navigation, use popupUrlContains signal (not urlChanged on current page).
- Do not invent element IDs. Do not paraphrase nodeIds.
- Do not generate placeholder values like '데이터변수' or '/' — use real data.
- Korean text for descriptions/reasoning where natural; English for step types and field names.

---

[CONTRACT]
# Step types (12): goto, fill, click, expect, capture, scroll, scrollToElement, waitFor, select, check, uncheck, press
# Matchers (13): toHaveURL, toContainURL, toBeVisible, toBeHidden, toHaveText, toContainText, toHaveValue, toHaveAttribute, toHaveCountGreaterThan, toChangeFromStored, textOrAriaStateChanged, toHaveScrollYLessThanOrEqual, toSatisfyAny
# Capture kinds (10): text, innerText, textContent, value, attribute, aria, screenshot, visible, url, scrollY
# Signals (8): urlChanged, urlChangedOptional, networkRequest, domChanged, domChangedOptional, scrollChanged, elementVisible, popupUrlContains
# Variables: ${data.X} (scenario.data); ${captured.X}; ${credential.X} (forbidden in training)
# Suite fields: suiteId, title, description, analysisContext, environment, defaults, scenarios
# Scenario fields: scenarioId, title, category, priority(P0..P3), tags, data, preconditions, steps, reasoning


[STRUCTURE-RULES] — 매우 중요. 다음 정확한 필드 구조 사용:
- step 의 모든 type 은 string 'goto'|'fill'|'click'|...
- step 의 element 참조는 항상 `targetRef: {nodeId: ...}` (NOT `target`)
- step type='expect' 는 반드시 `assertion: {matcher: ..., targetRef?: ..., value?: ...}` nested 객체
  (matcher 를 step level 에 직접 두지 말 것)
- step type='waitFor' 는 반드시 `waitFor: {kind: 'visible'|'hidden'|'attached'|'detached'}` + `targetRef`
  (waitFor 의 signal 은 별도 — step.expectedSignals[] 배열에 별도 객체로 표현)
- step type='capture' 는 반드시 `capture: {kind: ..., saveAs?: ..., attributeName?: ...}`
- step type='fill' 는 `input: {valueTemplate: '${data.X}'}` + `targetRef`
- step type='scroll' 는 `scroll: {direction: 'up'|'down'|...}`
- step type='press' 는 `key: 'Enter'|'Tab'|...` + `targetRef`
- click/fill/select 등 action step 은 `expectedSignals: [{type: ..., required: true}]` 배열로 부수 효과 표시
- 모든 step 은 `stepId, type, name, timeoutMs` 필수
- preconditions 의 모든 항목도 step 과 동일 구조 (type 필수)
- nodeId 는 `pNNN_<host>_<path>:node-<id>` 형식 정확히 (analysis 의 qualifiedNodeId 그대로)


[STRUCTURE-EXAMPLE] — 다음 suite 의 정확한 JSON 형식·필드명·중첩 구조를 그대로 따를 것:
{
  "suiteId": "EXAMPLE-SITE-001",
  "title": "Example Site QA Suite",
  "description": "100+ scenarios 모음",
  "analysisContext": {
    "analysisJobId": "example-job",
    "siteName": "EXAMPLE",
    "rootHost": "www.example.com",
    "pageGroups": [
      {
        "group": "home",
        "count": 1
      }
    ]
  },
  "environment": {
    "baseURL": "https://www.example.com",
    "locale": "ko-KR",
    "viewport": {
      "width": 1920,
      "height": 1080
    }
  },
  "defaults": {
    "executionPolicy": {
      "stopOnFailure": false,
      "maxStepRetries": 1,
      "timeoutMs": 15000,
      "expectTimeoutMs": 5000,
      "captureOnFailure": true,
      "captureOnSuccess": false
    },
    "safety": {
      "allowExternalNavigation": false,
      "allowFileUpload": false,
      "allowDestructiveAction": false,
      "allowSensitiveAuthAction": false
    }
  },
  "scenarios": [
    {
      "scenarioId": "EXAMPLE-SMOKE-001",
      "title": "홈 진입 후 첫 hero CTA 버튼 가시성 확인",
      "description": "/ 진입 시 첫 번째 메인 CTA 버튼이 4초 SLA 안에 노출되어 핵심 진입 동선이 살아있는지 확인한다.",
      "category": "smoke",
      "priority": "P0",
      "tags": [
        "@smoke",
        "@hero_cta",
        "@home"
      ],
      "data": {},
      "preconditions": [
        {
          "stepId": "pre-1",
          "type": "goto",
          "url": "/",
          "timeoutMs": 30000,
          "name": "goto step",
          "waitUntil": "domcontentloaded"
        }
      ],
      "steps": [
        {
          "stepId": "s1",
          "type": "waitFor",
          "targetRef": {
            "nodeId": "pXXX_example_:node-N"
          },
          "waitFor": {
            "kind": "visible"
          },
          "timeoutMs": 4000,
          "resolution": {
            "preferred": "analysisRef",
            "strict": false
          },
          "name": "waitFor step"
        },
        {
          "stepId": "s2",
          "type": "expect",
          "assertion": {
            "matcher": "toBeVisible",
            "targetRef": {
              "nodeId": "pXXX_example_:node-N"
            }
          },
          "timeoutMs": 5000,
          "name": "expect step"
        }
      ],
      "reasoning": "사이트의 핵심 진입 게이트 스모크. hero CTA 가시성 검증."
    },
    {
      "scenarioId": "EXAMPLE-E2E-001",
      "title": "홈 → /global 진입 (For foreigners 클릭)",
      "description": "/ 에서 CTA 클릭 시 urlChanged 시그널 + URL 검증",
      "category": "e2e",
      "priority": "P0",
      "tags": [
        "@e2e",
        "@urlChanged"
      ],
      "data": {},
      "preconditions": [
        {
          "stepId": "pre-1",
          "type": "goto",
          "url": "/",
          "timeoutMs": 30000,
          "name": "goto step",
          "waitUntil": "domcontentloaded"
        }
      ],
      "steps": [
        {
          "stepId": "s1",
          "type": "waitFor",
          "targetRef": {
            "nodeId": "pXXX_example_:node-N"
          },
          "waitFor": {
            "kind": "visible"
          },
          "timeoutMs": 4000,
          "resolution": {
            "preferred": "analysisRef",
            "strict": false
          },
          "name": "waitFor step"
        },
        {
          "stepId": "s2",
          "type": "click",
          "targetRef": {
            "nodeId": "pXXX_example_:node-N"
          },
          "expectedSignals": [
            {
              "type": "urlChanged",
              "required": true
            }
          ],
          "timeoutMs": 8000,
          "resolution": {
            "preferred": "analysisRef",
            "strict": false
          },
          "name": "click step"
        },
        {
          "stepId": "s3",
          "type": "expect",
          "assertion": {
            "matcher": "toContainURL",
            "value": "/global"
          },
          "timeoutMs": 5000,
          "name": "expect step"
        }
      ],
      "reasoning": "E2E 페이지 라우팅 검증."
    }
  ],
  "reasoning": "Suite-level reasoning here."
}

[POLICY]
{
  "mix": "content_discovery_heavy",
  "persona": "bug_hunter",
  "perturb": "none",
  "scenario_target_count": 120
}

[SITE-SUMMARY]
{"site": {"name": "Amazon.com. Spend less. Smile more.", "rootHost": "www.amazon.com", "analyzedPageCount": 38, "briefedPageCount": 38}, "pageGroups": [{"group": "misc", "count": 35, "examples": ["/-/ko/ap/signin", "/-/ko/ref=nav_logo", "/-/ko/ap/register"]}, {"group": "support", "count": 2, "examples": ["/-/ko/gp/help/customer/account-issues/ref=unified_claim_collection", "/help"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/-/ko/ref=nav_logo", "/-/ko/gp/help/customer/account-issues/ref=unified_claim_collection", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/-/ko/ref=nav_logo", "/", "/-/ko/gp/help/customer/account-issues/ref=unified_claim_collection"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/-/ko/ref=nav_logo", "/", "/-/ko/gp/help/customer/account-issues/ref=unified_claim_collection"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/-/ko/hz/wishlist/ls", "/-/ko/gp/help/customer/account-issues/ref=unified_claim_collection", "/-/ko/gp/cart/view.html"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/-/ko/ap/signin", "/-/ko/ap/register", "/hz/mycd/myx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/-/ko/ap/signin", "/-/ko/ap/register", "/ap/register"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/-/ko/Amazon-Video/b", "/-/ko/dp/B0CHTVMXZJ"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["modals"], "externalNavigationPatternCount": 0, "lowConfidencePatterns": ["search", "primary-cta"]}, "assertionVocabulary": ["auth_redirected", "modal_closed", "modal_opened", "page_title_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "modals", "detail-entry", "support-entry"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["modals"], "authSensitive": ["auth-entry"], "externalNavigation": [], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["search", "primary-cta"]}}

[ANALYSIS-SUMMARY]
{"host": "www.amazon.com", "n_total_pages": 38, "n_kept_pages": 15, "pages": [{"path": "/-/ko/wedding/home", "title": "아마존 웨딩 레지스트리", "artifact": "p016_www_amazon_com___ko_wedding_home", "cands": [{"n": "139", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/-/ko/wedding/organize-registry"}, {"n": "475", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/-/ko/wedding/organize-registry"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}]}, {"path": "/credit/landing", "title": "Amazon.com: Your Amazon Credit Card: 신용카드 및 결제 카드", "artifact": "p034_www_amazon_com_credit_landing", "cands": [{"n": "118", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "22", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Your Amazon Credit Card"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/gp/browse.html", "title": "Amazon.com: Your Amazon Credit Card: 신용카드 및 결제 카드", "artifact": "p039_www_amazon_com_gp_browse_html", "cands": [{"n": "118", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "22", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Your Amazon Credit Card"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/-/ko/hz/wishlist/ls", "title": "귀하의 목록", "artifact": "p006_www_amazon_com___ko_hz_wishlist_ls", "cands": [{"n": "122", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "161", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.amazon.com/-/ko/ap/signin"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/hz/wishlist/ls", "title": "귀하의 목록", "artifact": "p031_www_amazon_com_hz_wishlist_ls", "cands": [{"n": "122", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "161", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.amazon.com/-/ko/ap/signin"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/gcx/Gifts-for-Adults/gfhz", "title": "Amazon.com: : 모든 부분", "artifact": "p014_www_amazon_com_gcx_Gifts_for_Adults_gfhz", "cands": [{"n": "76", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Gift Shop"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/gcx/-/gfhz", "title": "Amazon.com: : 모든 부분", "artifact": "p028_www_amazon_com_gcx___gfhz", "cands": [{"n": "76", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Gift Shop"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/b", "title": "Amazon.com: : 모든 부분", "artifact": "p035_www_amazon_com_b", "cands": [{"n": "76", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Gift Shop"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/-/ko/gp/goldbox", "title": "Amazon | Deals", "artifact": "p010_www_amazon_com___ko_gp_goldbox", "cands": [{"n": "116", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/-/ko/registries/custom", "title": "Amazon 커스텀 선물 목록", "artifact": "p017_www_amazon_com___ko_registries_custom", "cands": [{"n": "76", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/", "title": "Amazon.com. Spend less. Smile more.", "artifact": "p001_www_amazon_com_", "cands": [{"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "56", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "장바구니"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/-/ko/ref=nav_logo", "title": "Amazon.com. Spend less. Smile more.", "artifact": "p002_www_amazon_com___ko_ref_nav_logo", "cands": [{"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "56", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "장바구니"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/ref=ap_frn_logo", "title": "Amazon.com. Spend less. Smile more.", "artifact": "p018_www_amazon_com_ref_ap_frn_logo", "cands": [{"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "56", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "장바구니"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/-/ko/giftcardscams/b", "title": "Amazon.com: 기프트 카드", "artifact": "p027_www_amazon_com___ko_giftcardscams_b", "cands": [{"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "56", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "장바구니"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}, {"path": "/ref=nav_logo", "title": "Amazon.com. Spend less. Smile more.", "artifact": "p029_www_amazon_com_ref_nav_logo", "cands": [{"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "62", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "(으)로 배송되는 품목이 표시됩니다 . 다른 국가로 배송되는 품목을 보려"}, {"n": "63", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "대한민국"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "배송처"}, {"n": "15", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "대한민국"}, {"n": "46", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "계정 및 목록"}, {"n": "50", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "& 주문"}, {"n": "56", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "장바구니"}, {"n": "45", "c": "login", "p": "auth_entry", "i": "high", "t": "안녕하세요, 로그인"}]}]}

[QUALITY-GUARDS]
1. No vacuous matchers (toContainURL='/', count>0). Use meaningful values.
2. fill.input.valueTemplate must be ${data.X} with scenario.data.X populated. No literal placeholders.
3. Only use leaf elements (a/button/input/label) or role=link/button/tab/menuitem. No div/section/nav/header/footer/main/ul/ol click targets.
4. autoScenarioEligible=true only. Skip ineligible candidates.
5. avoid_auto_generation paths: skip entirely.
6. popup navigation: popupUrlContains signal, not urlChanged on current page.
7. reasoning field required per scenario (1-3 sentences).
8. Step count: 2-12 per scenario. Avoid 3+ consecutive same step type.


[INSTRUCTION]
Generate a QA suite for site 'amazon' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

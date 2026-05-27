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
{"site": {"name": "예스24", "rootHost": "www.yes24.com", "analyzedPageCount": 28, "briefedPageCount": 28}, "pageGroups": [{"group": "misc", "count": 26, "examples": ["/Mall/Main/Book/001", "/Mall/Main/used/018", "/Main/default.aspx"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "support", "count": 1, "examples": ["/Mall/Help/Main"]}], "functionalPatterns": [{"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/Mall/Main/Book/001", "/Mall/Help/Main", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/Mall/Main/Book/001", "/", "/Mall/Help/Main"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/Mall/Main/Book/001", "/Mall/Help/Main", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/Mall/Main/Book/001", "/", "/Mall/Help/Main"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/Mall/Main/Book/001", "/", "/Mall/Help/Main"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/Mall/Main/used/018", "/notice/FirstClass/newmemCoupon.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc"], "representativePaths": ["/product/giftpick/superprice", "/notice/FirstClass/newmemCoupon.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/Product/Category/Display/{id}"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/Member/Join/Accept.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "skip-link", "type": "accessibility", "subtype": "skip_link", "description": "Accessibility skip links (\"본문/메뉴 바로가기\") that jump focus past the header.", "representativePageGroups": ["misc"], "representativePaths": ["/Mall/Main/Gift/006"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["accessibility_navigation"], "assertionHints": ["focus_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["carousels", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["carousels", "search", "global-navigation", "modals"]}, "assertionVocabulary": ["auth_redirected", "focus_changed", "modal_closed", "modal_opened", "page_title_changed", "slide_index_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry"], "regression": ["support-entry", "detail-entry", "external-links", "pagination", "skip-link"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["carousels", "modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["carousels", "search", "global-navigation", "modals"]}}

[ANALYSIS-SUMMARY]
{"host": "www.yes24.com", "n_total_pages": 28, "n_kept_pages": 15, "pages": [{"path": "/Mall/Main/Gift/006", "title": "문구/GIFT - 예스24", "artifact": "p010_www_yes24_com_Mall_Main_Gift_006", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "892", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "893", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "894", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "127", "c": "link", "p": "detail_link", "e": 1, "t": "배송비채우기", "u": "https://www.yes24.com/product/giftpick/directshop"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "슈퍼특가", "u": "https://www.yes24.com/product/giftpick/superprice"}, {"n": "343", "c": "link", "p": "detail_link", "e": 1, "t": "'스카이 핏 버스트 노이즈캔슬링 블루투스 무선 이어폰 (무선충전) S33", "u": "/product/goods/134799898"}]}, {"path": "/", "title": "예스24", "artifact": "p001_www_yes24_com_", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "1010", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "737", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이전 예스티비 영상"}, {"n": "739", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "다음 예스티비 영상"}, {"n": "1011", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "1012", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}]}, {"path": "/Main/default.aspx", "title": "예스24", "artifact": "p002_www_yes24_com_Main_default_aspx", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "1005", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "732", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이전 예스티비 영상"}, {"n": "734", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "다음 예스티비 영상"}, {"n": "1006", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "1007", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}]}, {"path": "/main/default.aspx", "title": "예스24", "artifact": "p003_www_yes24_com_main_default_aspx", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "1005", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "732", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이전 예스티비 영상"}, {"n": "734", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "다음 예스티비 영상"}, {"n": "1006", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "1007", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}]}, {"path": "/Mall/Main/used/018", "title": "중고샵 - 예스24", "artifact": "p006_www_yes24_com_Mall_Main_used_018", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "1153", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "275", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "내가게에서 팔기", "u": "https://uscm.yes24.com"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "273", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "예스24에 팔기", "u": "/Mall/Buyback"}, {"n": "1154", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "1155", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/bestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/newproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "중고전집", "u": "https://www.yes24.com/product/category/display/0180010010160"}]}, {"path": "/Mall/Main/Dvd/004", "title": "DVD/DB - 예스24", "artifact": "p009_www_yes24_com_Mall_Main_Dvd_004", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "712", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "305", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이전 예약상품"}, {"n": "713", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "714", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "한정판스틸북", "u": "https://www.yes24.com/24/Category/Display/004001061"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "예약판매", "u": "https://www.yes24.com/24/Category/Display/004001042"}]}, {"path": "/Mall/Main/Book/001", "title": "국내도서 - 예스24", "artifact": "p004_www_yes24_com_Mall_Main_Book_001", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "891", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "892", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "893", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "추천도서", "u": "https://www.yes24.com/product/category/display/001005"}, {"n": "138", "c": "link", "p": "detail_link", "e": 1, "t": "대량/법인", "u": "https://www.yes24.com/mall/corplargeorder/corpmain"}]}, {"path": "/Mall/Main/Foreign/002", "title": "외국도서 - 예스24", "artifact": "p005_www_yes24_com_Mall_Main_Foreign_002", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "922", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "923", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "924", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/newproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "130", "c": "link", "p": "detail_link", "e": 1, "t": "캐릭터북", "u": "https://www.yes24.com/24/Category/Display/002001050"}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "원작소설", "u": "https://www.yes24.com/product/category/more/002001004"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "어린이특가세트", "u": "https://www.yes24.com/product/category/more/002001001"}]}, {"path": "/Mall/Main/eBook/017", "title": "eBook - 예스24", "artifact": "p007_www_yes24_com_Mall_Main_eBook_017", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "752", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "753", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "754", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "eBook리더기", "u": "https://www.yes24.com/24/category/display/017001033"}, {"n": "295", "c": "link", "p": "detail_link", "e": 1, "t": "'카구라바치 09권' 상품상세 페이지 이동", "u": "/Product/Goods/188600225"}, {"n": "302", "c": "link", "p": "detail_link", "e": 1, "t": "카구라바치 09권", "u": "/Product/Goods/188600225"}]}, {"path": "/Mall/Main/Music/003", "title": "CD/LP - 예스24", "artifact": "p008_www_yes24_com_Mall_Main_Music_003", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "841", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "842", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "843", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "미리듣기", "u": "https://www.yes24.com/24/Category/Display/003001035006"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "예약음반", "u": "https://www.yes24.com/24/Category/Display/003001018"}, {"n": "130", "c": "link", "p": "detail_link", "e": 1, "t": "Vinyl전문관", "u": "https://www.yes24.com/24/Category/Display/003001033"}]}, {"path": "/product/giftpick/superprice", "title": "기프트픽 슈퍼특가 - 예스24", "artifact": "p021_www_yes24_com_product_giftpick_superprice", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "1277", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "1278", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "1279", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "추천도서", "u": "https://www.yes24.com/product/category/display/001005"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "대량/법인", "u": "https://www.yes24.com/mall/corplargeorder/corpmain"}]}, {"path": "/Templates/FTCusMain.aspx", "title": "고객센터 - 예스24", "artifact": "p020_www_yes24_com_Templates_FTCusMain_aspx", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "472", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "647", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "648", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "649", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "추천도서", "u": "https://www.yes24.com/product/category/display/001005"}]}, {"path": "/Mall/Help/Main", "title": "고객센터 - 예스24", "artifact": "p028_www_yes24_com_Mall_Help_Main", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "471", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "646", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "647", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "648", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "추천도서", "u": "https://www.yes24.com/product/category/display/001005"}]}, {"path": "/notice/FirstClass/newmemCoupon.aspx", "title": "신규 회원 혜택 | 서비스/혜택 - 예스24", "artifact": "p027_www_yes24_com_notice_FirstClass_newmemCoupon_aspx", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "397", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "398", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "399", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "베스트", "u": "https://www.yes24.com/product/category/daybestseller"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "신상품", "u": "https://www.yes24.com/product/category/attentionnewproduct"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "바이백", "u": "https://www.yes24.com/Mall/Buyback/Search"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "매장안내", "u": "https://www.yes24.com/Mall/UsedStore/Main"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "예스펀딩", "u": "https://www.yes24.com/Mall/YesFunding/Main"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "클래스24", "u": "https://www.yes24.com/Product/Class"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "특가할인", "u": "https://www.yes24.com/product/search"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "추천도서", "u": "https://www.yes24.com/product/category/display/001005"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "대량/법인", "u": "https://www.yes24.com/mall/corplargeorder/corpmain"}]}, {"path": "/Product/Category/Display/{id}", "title": "소설/시/희곡 - 예스24", "artifact": "p022_www_yes24_com_Product_Category_Display__id_", "cands": [{"n": "55", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.yes24.com/Member/Join/Accept.aspx"}, {"n": "6293", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "1:1 문의하기", "u": "https://www.yes24.com/Mall/Help/Main"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빠른분야찾기"}, {"n": "811", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "분야 내 검색"}, {"n": "6294", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자주 묻는 질문", "u": "https://www.yes24.com/Mall/Help/Faq"}, {"n": "6295", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상담시간 안내"}, {"n": "5253", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "처음"}, {"n": "5256", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "5257", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "5258", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "5259", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "5260", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "5261", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "5262", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "8"}]}]}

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
Generate a QA suite for site 'yes24' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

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
{"site": {"name": "11번가", "rootHost": "www.11st.co.kr", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 14, "examples": ["/page/martplus", "/page/best", "/browsing/CouponPlace.tmall"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/martplus", "/", "/page/best"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/martplus", "/", "/page/best"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/martplus", "/", "/page/best"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/martplus", "/", "/page/best"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/best", "/", "/browsing/CouponPlace.tmall"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/martplus", "/", "/page/best"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "home"], "representativePaths": ["/browsing/CouponPlace.tmall", "/", "/annc/AnncMainPreview.tmall"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/browsing/CouponPlace.tmall", "/", "/annc/AnncMainPreview.tmall"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/page/best", "/annc/AnncMainPreview.tmall", "/amazon/main"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/page/best", "/", "/amazon/main"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "scroll-controls", "type": "utility", "subtype": "utility_scroll_control", "description": "Floating scroll-to-top utility buttons.", "representativePageGroups": ["misc"], "representativePaths": ["/browsing/CouponPlace.tmall", "/annc/AnncMainPreview.tmall", "/browsing/MembershipBenefitPlace.tmall"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["scroll_navigation"], "assertionHints": ["scroll_position_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/amazon/main"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["carousels", "tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "primary-cta", "carousels", "tabs-and-accordions"]}, "assertionVocabulary": ["auth_redirected", "page_title_changed", "region_expanded", "scroll_position_changed", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry", "global-navigation"], "regression": ["expand-more", "global-navigation", "support-entry", "external-links", "footer-navigation"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["carousels", "tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["expand-more", "detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["search", "primary-cta", "carousels", "tabs-and-accordions"]}}

[ANALYSIS-SUMMARY]
{"host": "www.11st.co.kr", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/page/martplus/emart", "title": "11번가", "artifact": "p006_www_11st_co_kr_page_martplus_emart", "cands": [{"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "165", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "80", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "마트플러스 카테고리"}, {"n": "156", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "당일배송"}, {"n": "159", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "새벽배송"}, {"n": "299", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "노브랜드"}, {"n": "300", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "피코크"}, {"n": "301", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "5K PRICE"}, {"n": "302", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "DAIZ"}, {"n": "303", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "일렉트로마트"}, {"n": "304", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "몰리스"}, {"n": "337", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 감소"}, {"n": "338", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 증가"}, {"n": "339", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}]}, {"path": "/display-view/deal-group", "title": "11번가", "artifact": "p009_www_11st_co_kr_display_view_deal_group", "cands": [{"n": "64", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "65", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "115", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 감소"}, {"n": "116", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 증가"}, {"n": "117", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "156", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 감소"}, {"n": "157", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 증가"}, {"n": "158", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "194", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 감소"}, {"n": "195", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 증가"}, {"n": "196", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "232", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 감소"}, {"n": "233", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 증가"}, {"n": "234", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "270", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1씩 감소"}]}, {"path": "/page/martplus", "title": "마트플러스 | 11번가", "artifact": "p003_www_11st_co_kr_page_martplus", "cands": [{"n": "67", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "40", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "79", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "마트플러스 카테고리"}, {"n": "519", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 감소"}, {"n": "520", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 증가"}, {"n": "521", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "554", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 감소"}, {"n": "555", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 증가"}, {"n": "556", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "595", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "실시간 구매 상품"}, {"n": "910", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 감소"}, {"n": "911", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 증가"}, {"n": "912", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "964", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "수량 1 씩 감소"}]}, {"path": "/safety/SafetyMain.tmall", "title": "안전거래센터 - 11번가", "artifact": "p014_www_11st_co_kr_safety_SafetyMain_tmall", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "64", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "141", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "more", "u": "https://www.consumer.go.kr/user/bbs/consumer/122/463/bbsData"}, {"n": "36", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "32", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "68", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "183", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "248", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "230", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "232", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "12", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "14", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "22", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}, {"n": "26", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "나의 11번가", "u": "https://buy.11st.co.kr/my11st/order/myTmall.tmall"}, {"n": "28", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "주문", "u": "https://buy.11st.co.kr/my11st/order/OrderList.tmall"}]}, {"path": "/page/best", "title": "11번가", "artifact": "p002_www_11st_co_kr_page_best", "cands": [{"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "41", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "99", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "전체", "u": "https://www.11st.co.kr/page/best"}, {"n": "101", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "남성", "u": "https://www.11st.co.kr/page/best"}, {"n": "103", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "여성", "u": "https://www.11st.co.kr/page/best"}, {"n": "188", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "37", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "73", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "95", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "도움말"}, {"n": "8809", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "8874", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "27", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}]}, {"path": "/browsing/MembershipBenefitPlace.tmall", "title": "[혜택존] 보상제혜택 | 11번가", "artifact": "p012_www_11st_co_kr_browsing_MembershipBenefitPlace_tmall", "cands": [{"n": "67", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "80", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "268", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "최상단으로 이동"}, {"n": "40", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "36", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "72", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "215", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "위조품 110% 신청하기"}, {"n": "267", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "314", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "296", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "298", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}]}, {"path": "/annc/AnncMainPreview.tmall", "title": "서비스이용약관 - 11번가", "artifact": "p010_www_11st_co_kr_annc_AnncMainPreview_tmall", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "64", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "226", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "최상단으로 이동"}, {"n": "36", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "32", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "68", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "207", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "272", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "254", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "256", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "12", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "14", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "22", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}, {"n": "26", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "나의 11번가", "u": "https://buy.11st.co.kr/my11st/order/myTmall.tmall"}, {"n": "28", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "주문", "u": "https://buy.11st.co.kr/my11st/order/OrderList.tmall"}]}, {"path": "/biz11st/Biz11stMainAction.tmall", "title": "비즈 - 11번가", "artifact": "p007_www_11st_co_kr_biz11st_Biz11stMainAction_tmall", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "64", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "36", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "32", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "68", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "643", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "702", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "684", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "686", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "12", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "14", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "22", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}, {"n": "82", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "26", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "나의 11번가", "u": "https://buy.11st.co.kr/my11st/order/myTmall.tmall"}, {"n": "28", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "주문", "u": "https://buy.11st.co.kr/my11st/order/OrderList.tmall"}]}, {"path": "/browsing/CouponPlace.tmall", "title": "[쿠폰존] | 11번가", "artifact": "p004_www_11st_co_kr_browsing_CouponPlace_tmall", "cands": [{"n": "67", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "80", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "183", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "최상단으로 이동"}, {"n": "40", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "36", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "72", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "164", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "229", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "211", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "213", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}, {"n": "30", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "나의 11번가", "u": "https://buy.11st.co.kr/my11st/order/myTmall.tmall"}]}, {"path": "/", "title": "11번가", "artifact": "p001_www_11st_co_kr_", "cands": [{"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "41", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "367", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "706", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "750", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "794", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "37", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "73", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "819", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "884", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "866", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "868", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "19", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}]}, {"path": "/main", "title": "11번가", "artifact": "p015_www_11st_co_kr_main", "cands": [{"n": "68", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "41", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "246", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "659", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "703", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기", "u": "https://www.11st.co.kr/display-view/deal-group"}, {"n": "37", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "73", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "796", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "861", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "843", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "845", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "19", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "27", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}]}, {"path": "/contents/Contents.tmall", "title": "모바일11번가 | 11번가", "artifact": "p013_www_11st_co_kr_contents_Contents_tmall", "cands": [{"n": "64", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "65", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "111", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "최상단으로 이동"}, {"n": "37", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "33", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "69", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "92", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "157", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "고객센터"}, {"n": "139", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "셀러서비스"}, {"n": "141", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "FAMILY SITE"}, {"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}, {"n": "27", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "나의 11번가", "u": "https://buy.11st.co.kr/my11st/order/myTmall.tmall"}, {"n": "29", "c": "nav", "p": "external_link", "i": "medium", "e": 1, "t": "주문", "u": "https://buy.11st.co.kr/my11st/order/OrderList.tmall"}]}, {"path": "/products/{id}", "title": "불 맛 제대로 낸 을지로 연탄불고기 4팩", "artifact": "p008_www_11st_co_kr_products__id_", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "104", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "정보 보기"}, {"n": "108", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "스토어 찜"}, {"n": "122", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "카테고리 목록 열기"}, {"n": "176", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "이전"}, {"n": "198", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "리뷰 보기"}, {"n": "208", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "찜하기"}, {"n": "211", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "공유하기"}, {"n": "232", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "쿠폰보기"}, {"n": "238", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "최대 적립 포인트 열기"}, {"n": "245", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "277", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고표기"}, {"n": "539", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "이전"}, {"n": "546", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고표기"}]}, {"path": "/commons/CommonAbout.tmall", "title": "서비스맵 | 11번가", "artifact": "p011_www_11st_co_kr_commons_CommonAbout_tmall", "cands": [{"n": "64", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "65", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://member.11st.co.kr/register/intro"}, {"n": "89", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "93", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "37", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "카테고리 전체보기"}, {"n": "33", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "최근 본 상품"}, {"n": "69", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "바로가기 안내"}, {"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "실시간검색어 순위 전체보기"}, {"n": "8", "c": "link", "p": "global_nav", "e": 1, "t": "11번가", "u": "https://www.11st.co.kr/main"}, {"n": "43", "c": "link", "p": "global_nav", "e": 1, "t": "베스트", "u": "https://www.11st.co.kr/page/best"}, {"n": "47", "c": "link", "p": "global_nav", "e": 1, "t": "마트플러스", "u": "https://www.11st.co.kr/page/martplus"}, {"n": "86", "c": "login", "p": "auth_entry", "i": "high", "t": "회원"}, {"n": "97", "c": "login", "p": "auth_entry", "i": "high", "t": "아이디찾기"}]}, {"path": "/amazon/main", "title": "아마존 | 11번가", "artifact": "p005_www_11st_co_kr_amazon_main", "cands": [{"n": "294", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기"}, {"n": "8", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "아마존 카테고리"}, {"n": "29", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "이전 프로모션"}, {"n": "32", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "자동슬라이드 멈춤"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "아마존 딜", "u": "https://www.11st.co.kr/amazon/deal"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "아마존 베스트", "u": "https://www.11st.co.kr/amazon/best"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "실시간구매", "u": "https://www.11st.co.kr/amazon/realtime"}, {"n": "18", "c": "link", "p": "detail_link", "e": 1, "t": "브랜드", "u": "https://www.11st.co.kr/amazon/brand"}, {"n": "42", "c": "link", "p": "expand_more", "e": 1, "t": "더보기", "u": "http://www.11st.co.kr/display-view/acme/deal-list"}, {"n": "30", "c": "button", "p": "carousel_next", "i": "high", "t": "다음 프로모션"}, {"n": "154", "c": "button", "p": "carousel_next", "i": "high", "t": "다음 핫딜"}, {"n": "571", "c": "button", "p": "carousel_next", "i": "high", "t": "다음 우주패스 30%~ 할인!"}, {"n": "302", "c": "tab", "p": "tab_switch", "i": "medium"}]}]}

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
Generate a QA suite for site '11st' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

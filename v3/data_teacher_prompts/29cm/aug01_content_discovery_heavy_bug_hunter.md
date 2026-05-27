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
{"site": {"name": "감도 깊은 취향 셀렉트샵 29CM", "rootHost": "www.29cm.co.kr", "analyzedPageCount": 23, "briefedPageCount": 23}, "pageGroups": [{"group": "misc", "count": 21, "examples": ["/list/pt", "/store/showcase", "/store/event"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "support", "count": 1, "examples": ["/order/my-order/cscenter/faq"]}], "functionalPatterns": [{"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/list/pt", "/", "/order/my-order/cscenter/faq"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/list/pt", "/", "/order/my-order/cscenter/faq"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/list/pt", "/", "/order/my-order/cscenter/faq"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/list/pt", "/", "/order/my-order/cscenter/faq"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/list/pt", "/", "/order/my-order/cscenter/faq"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/content/29-tech-trend-report/2026/05/54th", "/content/29-brand-commentary/2026/04/nilbyp", "/content/promotion/benefit-guide"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/content/29-editors-pick/2026/04/gromit"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions"], "externalNavigationPatternCount": 1}, "assertionVocabulary": ["auth_redirected", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["external-links", "global-navigation", "detail-entry", "support-entry", "tabs-and-accordions"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": []}}

[ANALYSIS-SUMMARY]
{"host": "www.29cm.co.kr", "n_total_pages": 23, "n_kept_pages": 15, "pages": [{"path": "/content/29magazine", "title": "29Magazine - 감도 깊은 취향 셀렉트샵 29CM", "artifact": "p005_www_29cm_co_kr_content_29magazine", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 테크 트렌드 리포트"}, {"n": "98", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 에디터스 픽"}, {"n": "112", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 에디터스 픽"}, {"n": "126", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 먼슬리 킥스"}, {"n": "144", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 에디터스 픽"}, {"n": "155", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 브랜드 코멘터리"}, {"n": "166", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 액티브 플러스"}, {"n": "177", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 터치"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 스타일 레시피"}, {"n": "199", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 에디터스 픽"}, {"n": "210", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 어라운드 쇼룸"}, {"n": "221", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 잘사나보세"}, {"n": "232", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 아이 라이크"}, {"n": "243", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "# 29 에디터스 픽"}]}, {"path": "/", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p001_www_29cm_co_kr_", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/store/special-order", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p002_www_29cm_co_kr_store_special_order", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/store/showcase", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p003_www_29cm_co_kr_store_showcase", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/list/pt", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p004_www_29cm_co_kr_list_pt", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/store/best-items", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p006_www_29cm_co_kr_store_best_items", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/store/event", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p007_www_29cm_co_kr_store_event", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/list/lookbook", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p008_www_29cm_co_kr_list_lookbook", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/order/my-order/cscenter/faq", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p009_www_29cm_co_kr_order_my_order_cscenter_faq", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/best-products", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p012_www_29cm_co_kr_best_products", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/store/brand/{id}", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p022_www_29cm_co_kr_store_brand__id_", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "LOGIN"}, {"n": "7", "c": "link", "p": "global_nav", "e": 1, "t": "29CM", "u": "https://www.29cm.co.kr"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "BEST", "u": "https://www.29cm.co.kr/store/best-items"}, {"n": "67", "c": "link", "p": "global_nav", "e": 1, "t": "Event", "u": "/store/event"}, {"n": "69", "c": "link", "p": "global_nav", "e": 1, "t": "Lookbook", "u": "https://www.29cm.co.kr/list/lookbook"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.29cm.co.kr/home/agreement"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "분쟁해결기준", "u": "https://www.29cm.co.kr/home/dispute-resolution-standard"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "결제대행 위탁사", "u": "https://www.29cm.co.kr/home/payment-agency"}, {"n": "81", "c": "link", "p": "support_entry", "e": 1, "t": "FAQ", "u": "https://www.29cm.co.kr/order/my-order/cscenter/faq"}, {"n": "84", "c": "link", "p": "support_entry", "e": 1, "t": "1:1 문의", "u": "https://www.29cm.co.kr/order/my-order/cscenter/qna/qna-manto"}, {"n": "30", "c": "link", "p": "section_nav", "e": 1, "t": "Special-Order", "u": "/store/special-order"}, {"n": "32", "c": "link", "p": "section_nav", "e": 1, "t": "Showcase", "u": "/store/showcase"}, {"n": "34", "c": "link", "p": "section_nav", "e": 1, "t": "PT", "u": "https://www.29cm.co.kr/list/pt"}, {"n": "36", "c": "link", "p": "section_nav", "e": 1, "t": "29Magazine", "u": "https://www.29cm.co.kr/content/29magazine"}, {"n": "130", "c": "link", "p": "external_link", "e": 1, "t": "안전거래센터", "u": "https://trust.musinsa.com"}]}, {"path": "/content/29-editors-pick/2026/04/watercolormakeup", "title": "29 에디터스 픽 Ep.29 워터컬러 메이크업", "artifact": "p015_www_29cm_co_kr_content_29_editors_pick_2026_04_watercolormakeup", "cands": [{"n": "392", "c": "link", "p": "external_link", "e": 1, "t": "포그 밤 3.2g (4colors) + [증정] 헤어케어 3종 증정", "u": "https://product.29cm.co.kr/catalog/3285847"}, {"n": "417", "c": "link", "p": "external_link", "e": 1, "t": "정샘물 아티스트 쿠션 블러쉬 (키링 케이스 증정)", "u": "https://product.29cm.co.kr/catalog/3152828"}, {"n": "438", "c": "link", "p": "external_link", "e": 1, "t": "플러쉬 립 앤 치크 밤 (5colors)", "u": "https://product.29cm.co.kr/catalog/3675540"}, {"n": "459", "c": "link", "p": "external_link", "e": 1, "t": "소프트글로우 리퀴드 치크 8종", "u": "https://product.29cm.co.kr/catalog/3941751"}, {"n": "390", "c": "button", "p": "external_link", "i": "high", "u": "https://product.29cm.co.kr/catalog/3285847"}, {"n": "415", "c": "button", "p": "external_link", "i": "high", "u": "https://product.29cm.co.kr/catalog/3152828"}, {"n": "436", "c": "button", "p": "external_link", "i": "high", "u": "https://product.29cm.co.kr/catalog/3675540"}, {"n": "457", "c": "button", "p": "external_link", "i": "high", "u": "https://product.29cm.co.kr/catalog/3941751"}, {"n": "482", "c": "button", "p": "external_link", "i": "high", "u": "https://product.29cm.co.kr/catalog/3222274"}, {"n": "232", "c": "form", "p": "form_submit", "i": "high"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "86", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "88", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "129", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "138", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/content/promotion/benefit-guide", "title": "감도 깊은 취향 셀렉트샵 29CM", "artifact": "p011_www_29cm_co_kr_content_promotion_benefit_guide", "cands": [{"n": "19", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "웰컴 쿠폰"}, {"n": "22", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "멤버십"}, {"n": "24", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "적립금"}, {"n": "17", "c": "tab", "p": "tab_switch", "i": "medium"}, {"n": "18", "c": "tab", "p": "tab_switch", "i": "medium"}, {"n": "21", "c": "tab", "p": "tab_switch", "i": "medium"}, {"n": "23", "c": "tab", "p": "tab_switch", "i": "medium"}]}, {"path": "/content/29-style-recipe/2026/04/longsleeve", "title": "29 스타일 레시피 Ep.50 개성을 담은 긴소매 티셔츠", "artifact": "p021_www_29cm_co_kr_content_29_style_recipe_2026_04_longsleeve", "cands": [{"n": "32", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "메인 상품"}, {"n": "35", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "스타일 가이드"}, {"n": "224", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "359", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "365", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "371", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "383", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "385", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "387", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "397", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "403", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "409", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "626", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "632", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "638", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/content/29-monthly-kicks/2026/04/newbalance", "title": "29 먼슬리킥스 Ep.41 뉴발란스", "artifact": "p016_www_29cm_co_kr_content_29_monthly_kicks_2026_04_newbalance", "cands": [{"n": "93", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "연관 상품"}, {"n": "96", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "베네핏"}, {"n": "8", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "122", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "134", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "146", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "154", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "156", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "158", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "160", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "91", "c": "tab", "p": "tab_switch", "i": "medium"}, {"n": "92", "c": "tab", "p": "tab_switch", "i": "medium"}, {"n": "95", "c": "tab", "p": "tab_switch", "i": "medium"}]}]}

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
Generate a QA suite for site '29cm' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

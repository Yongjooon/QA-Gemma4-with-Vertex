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
{"site": {"name": "Electronics, Cars, Fashion, Collectibles & More | eBay", "rootHost": "www.ebay.com", "analyzedPageCount": 10, "briefedPageCount": 10}, "pageGroups": [{"group": "misc", "count": 9, "examples": ["/sl/sell", "/mye/buyagain", "/globaldeals"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/sl/sell", "/", "/mye/buyagain"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/sl/sell", "/", "/mye/buyagain"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/sl/sell", "/", "/mye/buyagain"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/sl/sell", "/", "/globaldeals"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/sl/sell", "/mye/buyagain", "/globaldeals"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/sl/sell", "/b/Collectibles/1/bn_1858810"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/sl/sell", "/globaldeals"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/sl/sell", "/mye/buyagain"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/sl/sell", "/globaldeals"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "primary-cta"]}, "assertionVocabulary": ["auth_redirected", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "detail-entry", "support-entry", "tabs-and-accordions", "external-links"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "primary-cta"]}}

[ANALYSIS-SUMMARY]
{"host": "www.ebay.com", "n_total_pages": 10, "n_kept_pages": 10, "pages": [{"path": "/b/Electronics/bn_7000259124", "title": "Electronics | eBay", "artifact": "p020_www_ebay_com_b_Electronics_bn_7000259124", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "79", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "Surveillance & Smart Home Electronics", "u": "https://www.ebay.com/b/Surveillance-Smart-Home-Electronics/1"}, {"n": "105", "c": "link", "p": "detail_link", "e": 1, "t": "TV, 비디오 및 홈 오디오 전자", "u": "https://www.ebay.com/b/TV-Video-Home-Audio-Electronics/32852"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "가상 현실 헤드셋, 부품 및 액세서리", "u": "https://www.ebay.com/b/Virtual-Reality-Headsets-Parts-Access"}, {"n": "111", "c": "link", "p": "detail_link", "e": 1, "t": "가정용 감시 시스템", "u": "https://www.ebay.com/b/Home-Surveillance-Systems/48633/bn_16"}]}, {"path": "/b/Collectibles/1/bn_1858810", "title": "Collectibles | eBay", "artifact": "p016_www_ebay_com_b_Collectibles_1_bn_1858810", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "79", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "447", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}, {"n": "178", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "더 보기"}, {"n": "107", "c": "link", "p": "detail_link", "e": 1, "t": "수집품 및 예술", "u": "https://www.ebay.com/b/Collectibles-Art/bn_7000259855"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "Breweriana & 맥주 수집품", "u": "https://www.ebay.com/b/Breweriana-Beer-Collectibles/562/bn_1"}]}, {"path": "/b/Antiques/{id}/bn_1851017", "title": "Antiques | eBay", "artifact": "p017_www_ebay_com_b_Antiques__id__bn_1851017", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "79", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "289", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}, {"n": "107", "c": "link", "p": "detail_link", "e": 1, "t": "수집품 및 예술", "u": "https://www.ebay.com/b/Collectibles-Art/bn_7000259855"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "Antique Furniture", "u": "https://www.ebay.com/b/Antique-Furniture/20091/bn_1865102"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "Antique Musical Instruments", "u": "https://www.ebay.com/b/Antique-Musical-Instruments/181726/bn"}]}, {"path": "/sl/sell", "title": "Selling on eBay | Electronics, Fashion, Home & Garden | eBay", "artifact": "p004_www_ebay_com_sl_sell", "cands": [{"n": "9", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "4", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "95", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "List an item", "u": "https://www.ebay.com/sl/prelist/suggest"}, {"n": "137", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Learn more", "u": "https://www.ebay.com/sl/tof/business-selling"}, {"n": "105", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Sell now", "u": "https://www.ebay.com/sl/prelist/suggest"}, {"n": "261", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "List an item", "u": "https://www.ebay.com/sl/prelist/suggest"}, {"n": "33", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "관심 목록 확장"}, {"n": "39", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "내 eBay 확장"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "장바구니 확장"}, {"n": "67", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "70", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "74", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/b/Collectibles-Art/bn_7000259855", "title": "수집품 및 예술 | eBay", "artifact": "p015_www_ebay_com_b_Collectibles_Art_bn_7000259855", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "34", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "관심 목록 확장"}, {"n": "40", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "내 eBay 확장"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "장바구니 확장"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "79", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "Antiques", "u": "https://www.ebay.com/b/Antiques/20081/bn_1851017"}]}, {"path": "/b/Sports-Memorabilia-Fan-Shop-Sports-Cards/{id}/bn_1857919", "title": "스포츠 기념품, 팬 샵 및 스포츠 카드 | eBay", "artifact": "p018_www_ebay_com_b_Sports_Memorabilia_Fan_Shop_Sports_Cards__id__bn_185791", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "34", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "관심 목록 확장"}, {"n": "40", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "내 eBay 확장"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "장바구니 확장"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "79", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "402", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}]}, {"path": "/b/Art/550/bn_1853728", "title": "Art | eBay", "artifact": "p019_www_ebay_com_b_Art_550_bn_1853728", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "34", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "관심 목록 확장"}, {"n": "40", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "내 eBay 확장"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "79", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "306", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}, {"n": "107", "c": "link", "p": "detail_link", "e": 1, "t": "수집품 및 예술", "u": "https://www.ebay.com/b/Collectibles-Art/bn_7000259855"}]}, {"path": "/", "title": "Electronics, Cars, Fashion, Collectibles & More | eBay", "artifact": "p001_www_ebay_com_", "cands": [{"n": "9", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "4", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "92", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 전자 제품"}, {"n": "96", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: eBay 모터스"}, {"n": "100", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 패션"}, {"n": "104", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 수집품 및 아트"}, {"n": "108", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 스포츠"}, {"n": "112", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 건강 및 미용"}, {"n": "116", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 산업용 장비"}, {"n": "120", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 홈과 정원"}, {"n": "127", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Expand: 판매"}, {"n": "67", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "70", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/globaldeals", "title": "Daily Deals on eBay | Best deals and Free Shipping", "artifact": "p002_www_ebay_com_globaldeals", "cands": [{"n": "10", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "105", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Expand More"}, {"n": "34", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "관심 목록 확장"}, {"n": "40", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "내 eBay 확장"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "장바구니 확장"}, {"n": "89", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Expand 추천"}, {"n": "93", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Expand Tech"}, {"n": "68", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "73", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "77", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/mye/buyagain", "title": "Buy again | My eBay | eBay", "artifact": "p011_www_ebay_com_mye_buyagain", "cands": [{"n": "9", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://signin.ebay.com/ws/eBayISAPI.dll"}, {"n": "4", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기본 콘텐츠로 건너뛰기"}, {"n": "33", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "관심 목록 확장"}, {"n": "39", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "내 eBay 확장"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "장바구니 확장"}, {"n": "67", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "70", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "72", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "74", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "78", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "어드밴스드", "u": "https://www.ebay.com/sch/ebayadvsearch"}, {"n": "36", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "내 eBay"}, {"n": "15", "c": "link", "p": "support_entry", "e": 1, "t": "도움말 및 문의하기", "u": "https://www.ebay.com/help/home"}]}]}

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
Generate a QA suite for site 'ebay' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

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
{"site": {"name": "연합뉴스", "rootHost": "www.yna.co.kr", "analyzedPageCount": 17, "briefedPageCount": 17}, "pageGroups": [{"group": "misc", "count": 10, "examples": ["/local-election2026/index", "/nk/index", "/safe/index"]}, {"group": "responsibility", "count": 6, "examples": ["/policy/complaint", "/policy/rights", "/policy/news-jebo/index"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home", "responsibility"], "representativePaths": ["/local-election2026/index", "/", "/policy/complaint"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "responsibility"], "representativePaths": ["/local-election2026/index", "/policy/complaint", "/nk/index"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["responsibility", "misc"], "representativePaths": ["/policy/complaint", "/board/reader/list", "/policy/rights"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["responsibility", "misc"], "representativePaths": ["/policy/complaint", "/board/reader/list", "/policy/rights"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["responsibility", "misc"], "representativePaths": ["/policy/rights", "/safe/index", "/policy/news-jebo/index"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/nk/index", "/", "/safe/index"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/local-election2026/index", "/", "/nk/index"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/safe/index", "/board/reader/list", "/board/jebo/index"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/board/reader/list", "/board/rights/list"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/board/reader/list", "/board/reader/read"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "deferredDynamicPatterns": ["tabs-and-accordions", "carousels", "dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["footer-navigation", "tabs-and-accordions", "search", "carousels", "dropdowns"]}, "assertionVocabulary": ["dropdown_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["global-navigation", "detail-entry", "support-entry", "pagination", "external-links"], "e2e": ["detail-entry"], "deferredDynamic": ["tabs-and-accordions", "carousels", "dropdowns"], "authSensitive": [], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["footer-navigation", "tabs-and-accordions", "search", "carousels", "dropdowns"]}}

[ANALYSIS-SUMMARY]
{"host": "www.yna.co.kr", "n_total_pages": 17, "n_kept_pages": 15, "pages": [{"path": "/nk/overview/index", "title": "개관 | 북한포털 | 연합뉴스", "artifact": "p037_www_yna_co_kr_nk_overview_index", "cands": [{"n": "695", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "뉴스레터"}, {"n": "40", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "74", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "202", "c": "link", "p": "global_nav", "e": 1, "t": "많이 본 뉴스", "u": "https://www.yna.co.kr/theme/mostviewed/nk"}, {"n": "255", "c": "link", "p": "global_nav", "e": 1, "t": "핫뉴스", "u": "https://www.yna.co.kr/theme/hotnews-history"}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "북한 알아보기", "u": "https://www.yna.co.kr/nk/overview/index"}, {"n": "324", "c": "link", "p": "detail_link", "e": 1, "t": "최신뉴스", "u": "https://www.yna.co.kr/news"}, {"n": "326", "c": "link", "p": "detail_link", "e": 1, "t": "정치", "u": "https://www.yna.co.kr/politics/index"}, {"n": "329", "c": "link", "p": "detail_link", "e": 1, "t": "정치전체", "u": "https://www.yna.co.kr/politics/all"}, {"n": "331", "c": "link", "p": "detail_link", "e": 1, "t": "청와대/총리실", "u": "https://www.yna.co.kr/politics/president"}, {"n": "333", "c": "link", "p": "detail_link", "e": 1, "t": "국회/정당", "u": "https://www.yna.co.kr/politics/national-assembly"}, {"n": "335", "c": "link", "p": "detail_link", "e": 1, "t": "외교", "u": "https://www.yna.co.kr/politics/diplomacy"}, {"n": "337", "c": "link", "p": "detail_link", "e": 1, "t": "국방", "u": "https://www.yna.co.kr/politics/defense"}]}, {"path": "/nk/index", "title": "북한포털", "artifact": "p006_www_yna_co_kr_nk_index", "cands": [{"n": "290", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개관", "u": "https://www.yna.co.kr/nk/overview/index"}, {"n": "291", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자연", "u": "https://www.yna.co.kr/nk/overview/nature"}, {"n": "292", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "경제", "u": "https://www.yna.co.kr/nk/overview/industry"}, {"n": "293", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사회", "u": "https://www.yna.co.kr/nk/overview/society"}, {"n": "344", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "논문", "u": "https://www.yna.co.kr/nk/conference/index"}, {"n": "345", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "연구보고서", "u": "https://www.yna.co.kr/nk/conference/index"}, {"n": "346", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "행사알림", "u": "https://www.yna.co.kr/nk/conference/index"}, {"n": "863", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "뉴스레터"}, {"n": "40", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "71", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "74", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "75", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "312", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "315", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "316", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/", "title": "연합뉴스", "artifact": "p001_www_yna_co_kr_", "cands": [{"n": "38", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "380", "c": "link", "p": "global_nav", "e": 1, "t": "핫뉴스", "u": "https://www.yna.co.kr/theme/hotnews-history"}, {"n": "688", "c": "link", "p": "global_nav", "e": 1, "t": "포토", "u": "https://www.yna.co.kr/photo/major"}, {"n": "727", "c": "link", "p": "global_nav", "e": 1, "t": "화보", "u": "https://www.yna.co.kr/gallery/index"}, {"n": "769", "c": "link", "p": "global_nav", "e": 1, "t": "영상", "u": "https://www.yna.co.kr/video/all"}, {"n": "814", "c": "link", "p": "global_nav", "e": 1, "t": "브랜드뉴스", "u": "https://www.yna.co.kr/brand-news/index"}, {"n": "870", "c": "link", "p": "global_nav", "e": 1, "t": "연예", "u": "https://www.yna.co.kr/entertainment/index"}, {"n": "910", "c": "link", "p": "global_nav", "e": 1, "t": "스포츠", "u": "https://www.yna.co.kr/sports/index"}, {"n": "1044", "c": "link", "p": "global_nav", "e": 1, "t": "오피니언", "u": "https://www.yna.co.kr/opinion/index"}, {"n": "1087", "c": "link", "p": "global_nav", "e": 1, "t": "이슈", "u": "https://www.yna.co.kr/issue/index"}, {"n": "1140", "c": "link", "p": "global_nav", "e": 1, "t": "많이 본 뉴스", "u": "https://www.yna.co.kr/theme/mostviewed/index"}, {"n": "1188", "c": "link", "p": "global_nav", "e": 1, "t": "오래 머문 뉴스", "u": "https://www.yna.co.kr/theme/long-stay-news/index"}, {"n": "1236", "c": "link", "p": "global_nav", "e": 1, "t": "공감 많은 뉴스", "u": "https://www.yna.co.kr/theme/empathic/index"}, {"n": "1284", "c": "link", "p": "global_nav", "e": 1, "t": "특파원 르포", "u": "https://www.yna.co.kr/international/repo"}, {"n": "1299", "c": "link", "p": "global_nav", "e": 1, "t": "탐사 기획", "u": "https://www.yna.co.kr/report/issue-in"}]}, {"path": "/board/reader/list", "title": "독자게시판 | 게시판 | 연합뉴스", "artifact": "p025_www_yna_co_kr_board_reader_list", "cands": [{"n": "172", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "173", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "174", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "175", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "176", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "177", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "178", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "8"}, {"n": "179", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "9"}, {"n": "180", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "10"}, {"n": "208", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "210", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "212", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "214", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "216", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "218", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}]}, {"path": "/board/rights/list", "title": "회차별 회의내용 | 수용자권익위원회 | 게시판 | 연합뉴스", "artifact": "p038_www_yna_co_kr_board_rights_list", "cands": [{"n": "151", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "152", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "153", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "154", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "155", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "156", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "157", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "8"}, {"n": "158", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "9"}, {"n": "159", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "10"}, {"n": "187", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "189", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "191", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "193", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "195", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "197", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}]}, {"path": "/safe/index", "title": "재난포털", "artifact": "p020_www_yna_co_kr_safe_index", "cands": [{"n": "60", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "281", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이동"}, {"n": "283", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "관심 지역 설정"}, {"n": "425", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "수"}, {"n": "428", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "목"}, {"n": "431", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "금"}, {"n": "434", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "토"}, {"n": "437", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "일"}, {"n": "440", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "월"}, {"n": "443", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "화"}, {"n": "707", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지도"}, {"n": "708", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "스카이뷰"}, {"n": "40", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "149", "c": "link", "p": "global_nav", "e": 1, "t": "영상", "u": "https://www.yna.co.kr/safe/video"}, {"n": "721", "c": "link", "p": "global_nav", "e": 1, "t": "기후위기현장을 가다", "u": "https://www.yna.co.kr/safe/special"}]}, {"path": "/local-election2026/index", "title": "제9회 지방선거", "artifact": "p003_www_yna_co_kr_local_election2026_index", "cands": [{"n": "63", "c": "link", "p": "global_nav", "e": 1, "t": "#지선 카운트다운", "u": "https://www.yna.co.kr/local-election2026/special/special01"}, {"n": "65", "c": "link", "p": "global_nav", "e": 1, "t": "#교육감 직선제 20년", "u": "https://www.yna.co.kr/local-election2026/special/special02"}, {"n": "120", "c": "link", "p": "global_nav", "e": 1, "t": "최신뉴스", "u": "https://www.yna.co.kr/local-election2026/news"}, {"n": "234", "c": "link", "p": "global_nav", "e": 1, "t": "인터뷰", "u": "https://www.yna.co.kr/local-election2026/interviews"}, {"n": "307", "c": "link", "p": "global_nav", "e": 1, "t": "선거톡톡", "u": "https://www.yna.co.kr/local-election2026/talk"}, {"n": "269", "c": "link", "p": "detail_link", "e": 1, "t": "지선 카운트다운", "u": "https://www.yna.co.kr/local-election2026/special/special01"}, {"n": "274", "c": "link", "p": "detail_link", "e": 1, "t": "교육감 직선제 20년", "u": "https://www.yna.co.kr/local-election2026/special/special02"}, {"n": "373", "c": "link", "p": "detail_link", "e": 1, "t": "화보", "u": "https://www.yna.co.kr/local-election2026/gallery"}, {"n": "456", "c": "link", "p": "detail_link", "e": 1, "t": "숫자로 보는 이전선거", "u": "https://www.yna.co.kr/local-election2026/past-elections"}, {"n": "50", "c": "link", "p": "section_nav", "e": 1, "t": "홈", "u": "https://www.yna.co.kr/local-election2026/index"}, {"n": "52", "c": "link", "p": "section_nav", "e": 1, "t": "최신뉴스", "u": "https://www.yna.co.kr/local-election2026/news"}, {"n": "54", "c": "link", "p": "section_nav", "e": 1, "t": "여론조사", "u": "https://www.yna.co.kr/local-election2026/poll"}, {"n": "56", "c": "link", "p": "section_nav", "e": 1, "t": "궁금해! 지방선거", "u": "https://www.yna.co.kr/local-election2026/faq"}, {"n": "58", "c": "link", "p": "section_nav", "e": 1, "t": "숫자로 보는 이전선거", "u": "https://www.yna.co.kr/local-election2026/past-elections"}, {"n": "270", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/board/jebo/index", "title": "연합뉴스 제보", "artifact": "p019_www_yna_co_kr_board_jebo_index", "cands": [{"n": "163", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "파일추가"}, {"n": "220", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "222", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "224", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "226", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "228", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "230", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "232", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "234", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "238", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "240", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "236", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "115", "c": "form", "p": "form_submit", "i": "high"}, {"n": "62", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "141", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/board/reader/read", "title": "글조회 | 독자게시판 | 게시판 | 연합뉴스", "artifact": "p040_www_yna_co_kr_board_reader_read", "cands": [{"n": "82", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "84", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "86", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "88", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "94", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "98", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "38", "c": "link", "p": "external_link", "e": 1, "t": "연합뉴스TV 시청자 게시판", "u": "https://www.yonhapnewstv.co.kr/viewer/board"}, {"n": "77", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/policy/news-jebo/index", "title": "이 달의 제보 | 연합뉴스", "artifact": "p027_www_yna_co_kr_policy_news_jebo_index", "cands": [{"n": "298", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "300", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "302", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "304", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "306", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "308", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "310", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "312", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "316", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "318", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "314", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "55", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "293", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/policy/copyright", "title": "저작권규약 | 연합뉴스", "artifact": "p022_www_yna_co_kr_policy_copyright", "cands": [{"n": "77", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "79", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "81", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "85", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "87", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "95", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "97", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "93", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "72", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "7", "c": "checkbox", "p": "toggle_state", "i": "medium"}]}, {"path": "/policy/rights", "title": "수용자권익위원회 | 연합뉴스", "artifact": "p023_www_yna_co_kr_policy_rights", "cands": [{"n": "146", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "148", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "152", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "154", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "156", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "158", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "160", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "164", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "166", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "162", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "141", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "7", "c": "checkbox", "p": "toggle_state", "i": "medium"}]}, {"path": "/policy/complaint", "title": "고충처리 | 연합뉴스", "artifact": "p024_www_yna_co_kr_policy_complaint", "cands": [{"n": "169", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "171", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "173", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "177", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "179", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "181", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "183", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "187", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "189", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "185", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "164", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "7", "c": "checkbox", "p": "toggle_state", "i": "medium"}]}, {"path": "/policy/ethics", "title": "윤리헌장 | 연합뉴스", "artifact": "p026_www_yna_co_kr_policy_ethics", "cands": [{"n": "487", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "489", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "491", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "493", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "495", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "497", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "499", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "501", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "505", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "507", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "503", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "482", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "7", "c": "checkbox", "p": "toggle_state", "i": "medium"}]}, {"path": "/policy/persons", "title": "인물정보 등록 | 연합뉴스", "artifact": "p028_www_yna_co_kr_policy_persons", "cands": [{"n": "109", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "https://www.yna.co.kr/aboutus/company/index"}, {"n": "111", "c": "link", "p": "detail_link", "e": 1, "t": "윤리헌장", "u": "https://www.yna.co.kr/policy/ethics"}, {"n": "113", "c": "link", "p": "detail_link", "e": 1, "t": "저작권규약", "u": "https://www.yna.co.kr/policy/copyright"}, {"n": "115", "c": "link", "p": "detail_link", "e": 1, "t": "수용자권익위원회", "u": "https://www.yna.co.kr/board/rights/list"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "고충처리", "u": "https://www.yna.co.kr/policy/complaint"}, {"n": "119", "c": "link", "p": "detail_link", "e": 1, "t": "독자게시판", "u": "https://www.yna.co.kr/board/reader/list"}, {"n": "121", "c": "link", "p": "detail_link", "e": 1, "t": "제보", "u": "https://www.yna.co.kr/board/jebo/index"}, {"n": "123", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "https://www.yna.co.kr/press-release/index"}, {"n": "127", "c": "link", "p": "detail_link", "e": 1, "t": "RSS", "u": "https://www.yna.co.kr/rss/index"}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "https://www.yna.co.kr/sitemap/index"}, {"n": "125", "c": "link", "p": "support_entry", "e": 1, "t": "서비스 문의", "u": "https://www.yna.co.kr/board/notice/list"}, {"n": "104", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "6", "c": "login", "p": "auth_entry", "i": "high", "u": "https://join.yna.co.kr/ko/login"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "7", "c": "checkbox", "p": "toggle_state", "i": "medium"}]}]}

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
Generate a QA suite for site 'yna' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

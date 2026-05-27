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
{"site": {"name": "카카오뱅크", "rootHost": "www.kakaobank.com", "analyzedPageCount": 35, "briefedPageCount": 35}, "pageGroups": [{"group": "misc", "count": 26, "examples": ["/view/report/overview", "/view/report/disclosure/management", "/view/report/financial/statement"]}, {"group": "about", "count": 5, "examples": ["/view/about/ethics/codeOfEthics", "/view/about/brand/resource", "/view/about/contacts"]}, {"group": "service", "count": 2, "examples": ["/view/service", "/view/corp/policy/service"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "responsibility", "count": 1, "examples": ["/view/esg"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "about", "service", "home"], "representativePaths": ["/view/report/overview", "/view/about/ethics/codeOfEthics", "/view/service"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "about", "home", "responsibility"], "representativePaths": ["/view/report/overview", "/view/about/ethics/codeOfEthics", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "about"], "representativePaths": ["/view/report/disclosure/management", "/view/about/ethics/codeOfEthics", "/view/report/financial/statement"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/view/report/disclosure/management", "/view/report/financial/statement", "/view/report/notice"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["service", "about", "home", "responsibility"], "representativePaths": ["/view/service", "/view/about/corp/history", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["service", "misc"], "representativePaths": ["/view/service", "/view/report/financial/credit"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/products/mini"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "deferredDynamicPatterns": ["carousels", "tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "carousels"]}, "assertionVocabulary": ["page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["global-navigation", "external-links", "detail-entry", "tabs-and-accordions", "expand-more"], "e2e": ["detail-entry"], "deferredDynamic": ["carousels", "tabs-and-accordions"], "authSensitive": [], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "carousels"]}}

[ANALYSIS-SUMMARY]
{"host": "www.kakaobank.com", "n_total_pages": 35, "n_kept_pages": 15, "pages": [{"path": "/view/report/schedule/events", "title": "IR행사 | 카카오뱅크", "artifact": "p016_www_kakaobank_com_view_report_schedule_events", "cands": [{"n": "182", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "183", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "184", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3"}, {"n": "185", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4"}, {"n": "186", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "5"}, {"n": "99", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "101", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "102", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "IR행사", "u": "/view/report/schedule/events"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "HSBC 해외 NDR", "u": "/view/report/schedule/events/info"}, {"n": "121", "c": "link", "p": "detail_link", "e": 1, "t": "2026 카카오뱅크 Analyst Day", "u": "/view/report/schedule/events/info"}]}, {"path": "/view/report/public", "title": "공고 | 카카오뱅크", "artifact": "p018_www_kakaobank_com_view_report_public", "cands": [{"n": "182", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "183", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "92", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "94", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "95", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "결산배당 기준일 공고", "u": "/view/report/public/info"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "결산배당 기준일 공고", "u": "/view/report/public/info"}, {"n": "120", "c": "link", "p": "detail_link", "e": 1, "t": "외부감사인 선임 공고 [FY2025(제10기) ~ FY2027(제12기)", "u": "/view/report/public/info"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "외부감사인 선임 공고 [FY2022(제7기) ~ FY2024(제9기) 사", "u": "/view/report/public/info"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "신주발행 공고", "u": "/view/report/public/info"}, {"n": "144", "c": "link", "p": "detail_link", "e": 1, "t": "전자증권제도 도입관련 주주 공지 (2021.04.15 게시글 이관)", "u": "/view/report/public/info"}]}, {"path": "/view/report/disclosure/management", "title": "경영공시 | 카카오뱅크", "artifact": "p012_www_kakaobank_com_view_report_disclosure_management", "cands": [{"n": "187", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3"}, {"n": "190", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4"}, {"n": "191", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "5"}, {"n": "192", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "6"}, {"n": "103", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "105", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "106", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "경영공시", "u": "/view/report/disclosure/management"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "바젤공시", "u": "/view/report/disclosure/basel"}]}, {"path": "/view/report/disclosure/basel", "title": "바젤공시 | 카카오뱅크", "artifact": "p025_www_kakaobank_com_view_report_disclosure_basel", "cands": [{"n": "187", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3"}, {"n": "103", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "105", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "106", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "경영공시", "u": "/view/report/disclosure/management"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "바젤공시", "u": "/view/report/disclosure/basel"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "지배구조공시", "u": "/view/report/disclosure/governance"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "기타공시", "u": "/view/report/disclosure/etc"}, {"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "공시규정", "u": "/view/report/disclosure/regulation"}]}, {"path": "/view/report/archive/stockInfo", "title": "주가정보 | 카카오뱅크", "artifact": "p028_www_kakaobank_com_view_report_archive_stockInfo", "cands": [{"n": "323", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "324", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "325", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3"}, {"n": "326", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4"}, {"n": "327", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "5"}, {"n": "330", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "28"}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "실적발표", "u": "/view/report/archive/earnings"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "주가정보", "u": "/view/report/archive/stockInfo"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "배당현황", "u": "/view/report/archive/dividend"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "기업가치제고계획", "u": "/view/report/archive/valueUp"}, {"n": "356", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}]}, {"path": "/view/report/archive/earnings", "title": "실적발표 | 카카오뱅크", "artifact": "p015_www_kakaobank_com_view_report_archive_earnings", "cands": [{"n": "255", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "256", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "98", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "100", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "101", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "실적발표", "u": "/view/report/archive/earnings"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "주가정보", "u": "/view/report/archive/stockInfo"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "배당현황", "u": "/view/report/archive/dividend"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "기업가치제고계획", "u": "/view/report/archive/valueUp"}, {"n": "280", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "97", "c": "form", "p": "form_submit", "i": "high"}]}, {"path": "/view/service", "title": "서비스 | 카카오뱅크", "artifact": "p009_www_kakaobank_com_view_service", "cands": [{"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "226", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "통장"}, {"n": "232", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "저축"}, {"n": "238", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "대출"}, {"n": "244", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "투자"}, {"n": "250", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "외환"}, {"n": "256", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "카드"}, {"n": "262", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "사업자"}, {"n": "268", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "mini"}, {"n": "295", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "132", "c": "button", "p": "carousel_prev", "i": "high"}, {"n": "134", "c": "button", "p": "carousel_next", "i": "high"}]}, {"path": "/view/report/financial/statement", "title": "재무제표 | 카카오뱅크", "artifact": "p014_www_kakaobank_com_view_report_financial_statement", "cands": [{"n": "165", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "98", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "100", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "101", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "재무제표", "u": "/view/report/financial/statement"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "감사보고서", "u": "/view/report/financial/audit"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "영업보고서", "u": "/view/report/financial/operation"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "신용등급", "u": "/view/report/financial/credit"}, {"n": "189", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "97", "c": "form", "p": "form_submit", "i": "high"}, {"n": "254", "c": "button", "p": "scroll_to_top", "i": "high"}]}, {"path": "/view/report/financial/audit", "title": "감사보고서 | 카카오뱅크", "artifact": "p027_www_kakaobank_com_view_report_financial_audit", "cands": [{"n": "166", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1"}, {"n": "99", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "101", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "102", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "재무제표", "u": "/view/report/financial/statement"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "감사보고서", "u": "/view/report/financial/audit"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "영업보고서", "u": "/view/report/financial/operation"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "신용등급", "u": "/view/report/financial/credit"}, {"n": "190", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "98", "c": "form", "p": "form_submit", "i": "high"}, {"n": "255", "c": "button", "p": "scroll_to_top", "i": "high"}]}, {"path": "/view/report/notice", "title": "IR공지 | 카카오뱅크", "artifact": "p017_www_kakaobank_com_view_report_notice", "cands": [{"n": "92", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "94", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "95", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "97", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "124", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "91", "c": "form", "p": "form_submit", "i": "high"}, {"n": "189", "c": "button", "p": "scroll_to_top", "i": "high"}, {"n": "71", "c": "nav", "p": "external_link", "i": "medium", "u": "https://recruit.kakaobank.com/"}, {"n": "10", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/view/report/manage/board", "title": "이사회 | 카카오뱅크", "artifact": "p013_www_kakaobank_com_view_report_manage_board", "cands": [{"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "이사회", "u": "/view/report/manage/board"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "이사회 구성 가이드라인", "u": "/view/report/manage/guideline"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "주주사소개", "u": "/view/report/manage/stockHolder"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "주주총회", "u": "/view/report/manage/meeting"}, {"n": "507", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "572", "c": "button", "p": "scroll_to_top", "i": "high"}, {"n": "71", "c": "nav", "p": "external_link", "i": "medium", "u": "https://recruit.kakaobank.com/"}, {"n": "10", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "68", "c": "nav", "p": "global_nav", "i": "medium", "u": "/Help/Guide/Faq"}]}, {"path": "/view/report/financial/credit", "title": "신용등급 | 카카오뱅크", "artifact": "p024_www_kakaobank_com_view_report_financial_credit", "cands": [{"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "재무제표", "u": "/view/report/financial/statement"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "감사보고서", "u": "/view/report/financial/audit"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "영업보고서", "u": "/view/report/financial/operation"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "신용등급", "u": "/view/report/financial/credit"}, {"n": "175", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "240", "c": "button", "p": "scroll_to_top", "i": "high"}, {"n": "71", "c": "nav", "p": "external_link", "i": "medium", "u": "https://recruit.kakaobank.com/"}, {"n": "10", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "68", "c": "nav", "p": "global_nav", "i": "medium", "u": "/Help/Guide/Faq"}]}, {"path": "/view/report/manage/guideline", "title": "이사회 구성 가이드라인 | 카카오뱅크", "artifact": "p026_www_kakaobank_com_view_report_manage_guideline", "cands": [{"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "이사회", "u": "/view/report/manage/board"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "이사회 구성 가이드라인", "u": "/view/report/manage/guideline"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "주주사소개", "u": "/view/report/manage/stockHolder"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "주주총회", "u": "/view/report/manage/meeting"}, {"n": "155", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "220", "c": "button", "p": "scroll_to_top", "i": "high"}, {"n": "71", "c": "nav", "p": "external_link", "i": "medium", "u": "https://recruit.kakaobank.com/"}, {"n": "10", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "68", "c": "nav", "p": "global_nav", "i": "medium", "u": "/Help/Guide/Faq"}]}, {"path": "/view/about/ethics/codeOfEthics", "title": "윤리강령 | 카카오뱅크", "artifact": "p004_www_kakaobank_com_view_about_ethics_codeOfEthics", "cands": [{"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "윤리강령", "u": "/view/about/ethics/codeOfEthics"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "임직원 행동기준", "u": "/view/about/ethics/codeOfConduct"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "준법제보", "u": "/view/about/ethics/complianceReporting"}, {"n": "210", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "275", "c": "button", "p": "scroll_to_top", "i": "high"}, {"n": "71", "c": "nav", "p": "external_link", "i": "medium", "u": "https://recruit.kakaobank.com/"}, {"n": "10", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "68", "c": "nav", "p": "global_nav", "i": "medium", "u": "/Help/Guide/Faq"}]}, {"path": "/view/about/ethics/codeOfConduct", "title": "임직원 행동기준 | 카카오뱅크", "artifact": "p021_www_kakaobank_com_view_about_ethics_codeOfConduct", "cands": [{"n": "13", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "소개", "u": "/view/about/corp/history"}, {"n": "37", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "서비스", "u": "/view/service"}, {"n": "39", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "ESG", "u": "/view/esg"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "투자정보", "u": "/view/report/overview"}, {"n": "89", "c": "link", "p": "section_nav", "e": 1, "t": "윤리강령", "u": "/view/about/ethics/codeOfEthics"}, {"n": "90", "c": "link", "p": "section_nav", "e": 1, "t": "임직원 행동기준", "u": "/view/about/ethics/codeOfConduct"}, {"n": "91", "c": "link", "p": "section_nav", "e": 1, "t": "준법제보", "u": "/view/about/ethics/complianceReporting"}, {"n": "227", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오뱅크 인증서", "u": "https://auth.kakaobank.com/"}, {"n": "292", "c": "button", "p": "scroll_to_top", "i": "high"}, {"n": "71", "c": "nav", "p": "external_link", "i": "medium", "u": "https://recruit.kakaobank.com/"}, {"n": "10", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "14", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "68", "c": "nav", "p": "global_nav", "i": "medium", "u": "/Help/Guide/Faq"}, {"n": "88", "c": "nav", "p": "global_nav", "i": "medium"}]}]}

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
Generate a QA suite for site 'kakaobank' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

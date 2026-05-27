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
  "mix": "form_fill_heavy",
  "persona": "senior_qa",
  "perturb": "none",
  "scenario_target_count": 120
}

[SITE-SUMMARY]
{"site": {"name": "국민건강보험", "rootHost": "www.nhis.or.kr", "analyzedPageCount": 102, "briefedPageCount": 102}, "pageGroups": [{"group": "misc", "count": 101, "examples": ["/japanese/index.do", "/chinese/index.do", "/nbinfo/index.do"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/japanese/index.do", "/", "/chinese/index.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/japanese/index.do", "/chinese/index.do", "/nbinfo/index.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/japanese/index.do", "/", "/nbinfo/index.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/nhis/minwon/initCtrbCalcView.do", "/", "/nhis/index.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/nbinfo/index.do", "/", "/nhis/index.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/nhis/minwon/initCtrbCalcView.do", "/", "/nhis/index.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/nhis/minwon/initCtrbCalcView.do", "/nbinfo/htmc_guide.do", "/nbinfo/htmc_notice.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/nhis/minwon/initCtrbCalcView.do", "/nhis/etc/personalLoginPage.do", "/nhis/minwon/minwonServiceBoard.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "scroll-controls", "type": "utility", "subtype": "utility_scroll_control", "description": "Floating scroll-to-top utility buttons.", "representativePageGroups": ["misc"], "representativePaths": ["/nbinfo/htmc_guide.do", "/nbinfo/htmc_notice.do", "/nbinfo/wbhfaa06200m34.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["scroll_navigation"], "assertionHints": ["scroll_position_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/nbinfo/htmc_notice.do", "/nbinfo/wbhfaa06200m28.do", "/nbinfo/wbhfaa06200m30.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/nbinfo/index.do", "/", "/nhis/minwon/initCtrbCalcView.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/nbinfo/htmc_notice.do", "/nbinfo/wbhfaa06200m30.do", "/nbinfo/wbhfaa06200m49.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "downloads", "type": "navigation", "subtype": "download_link", "description": "Direct file downloads (pdf/zip/hwp/etc.).", "representativePageGroups": ["misc"], "representativePaths": ["/english/wbheaa02700m01.do", "/chinese/wbheca02300m01.do", "/japanese/wbheba02300m01.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["download_started"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/nbinfo/index.do", "/htmc/index.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["modals", "tabs-and-accordions", "carousels", "dropdowns"], "externalNavigationPatternCount": 0, "lowConfidencePatterns": ["search", "primary-cta", "carousels", "dropdowns"]}, "assertionVocabulary": ["auth_redirected", "download_started", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "scroll_position_changed", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "detail-entry", "modals", "tabs-and-accordions", "footer-navigation"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["modals", "tabs-and-accordions", "carousels", "dropdowns"], "authSensitive": ["auth-entry"], "externalNavigation": [], "contentDiscovery": ["detail-entry", "downloads", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "primary-cta", "carousels", "dropdowns"]}}

[ANALYSIS-SUMMARY]
{"host": "www.nhis.or.kr", "n_total_pages": 102, "n_kept_pages": 15, "pages": [{"path": "/nbinfo/wbhfaa06200m50.do", "title": "현명한 선택 < 진료비 정보 | 비급여 정보 포털", "artifact": "p094_www_nhis_or_kr_nbinfo_wbhfaa06200m50_do", "cands": [{"n": "148", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "66", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한방사선종양학회"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한내분비외과학회"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한핵의학회"}, {"n": "69", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한정형외과학회"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한성형외과학회"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한비만학회"}, {"n": "72", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한노인병학회"}, {"n": "73", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한혈관외과학회"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한통증학회"}, {"n": "75", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한중환자의학회"}, {"n": "76", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한응급의학회"}, {"n": "77", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한신경과학회"}, {"n": "78", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한고혈압학회"}, {"n": "79", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "대한간학회"}]}, {"path": "/nbinfo/wbhfaa06200m28.do", "title": "항목별 가격 정보 목록 | 비급여 정보 포털", "artifact": "p085_www_nhis_or_kr_nbinfo_wbhfaa06200m28_do", "cands": [{"n": "192", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "194", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "205", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "207", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "218", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "220", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "231", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "233", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "244", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "246", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "257", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "259", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "270", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "272", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "담기"}, {"n": "283", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}]}, {"path": "/nbinfo/wbhfaa06200m48.do", "title": "진료비 정보(입원) 목록 | 비급여 정보 포털", "artifact": "p092_www_nhis_or_kr_nbinfo_wbhfaa06200m48_do", "cands": [{"n": "167", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "178", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "200", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "211", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "222", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "233", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "244", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "255", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "266", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "304", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "59", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "67", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "69", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/nbinfo/wbhfaa06200m31.do", "title": "안전성ㆍ효과성 정보 목록 | 비급여 정보 포털", "artifact": "p087_www_nhis_or_kr_nbinfo_wbhfaa06200m31_do", "cands": [{"n": "340", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "201", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "209", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "217", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "225", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "233", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "241", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "249", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "257", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "265", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "273", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "309", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "314", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/nbinfo/wbhfaa06200m29.do", "title": "질환별 건강 정보 목록 | 비급여 정보 포털", "artifact": "p088_www_nhis_or_kr_nbinfo_wbhfaa06200m29_do", "cands": [{"n": "322", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "181", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "197", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "205", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "213", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "221", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "229", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "237", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "245", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "253", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "291", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "296", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/nbinfo/wbhfaa06200m40.do", "title": "사이트맵 < 게시판 | 비급여 정보 포털", "artifact": "p098_www_nhis_or_kr_nbinfo_wbhfaa06200m40_do", "cands": [{"n": "194", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "163", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "168", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "34", "c": "link", "p": "detail_link", "e": 1, "t": "게시판", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "홈페이지 이용 안내", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "자주 묻는 질문", "u": "/nbinfo/wbhfaa06200m37.do"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "자료실", "u": "/nbinfo/wbhfaa06200m39.do"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "/nbinfo/wbhfaa06200m40.do"}, {"n": "49", "c": "link", "p": "detail_link", "e": 1, "t": "게시판", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "51", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "/nbinfo/wbhfaa06200m40.do"}, {"n": "70", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이용 가이드", "u": "/nbinfo/htmc_guide.do"}, {"n": "73", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이해하기", "u": "/nbinfo/htmc_under.do"}, {"n": "76", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 소식", "u": "/nbinfo/htmc_notice.do"}, {"n": "84", "c": "link", "p": "detail_link", "e": 1, "t": "항목별 가격 정보", "u": "/nbinfo/wbhfaa06200m28.do"}]}, {"path": "/nhis/minwon/initCtrbCalcView.do", "title": "모의계산 < 민원서비스 | 국민건강보험", "artifact": "p009_www_nhis_or_kr_nhis_minwon_initCtrbCalcView_do", "cands": [{"n": "51", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "53", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/nhis/etc/personalLoginPage.do"}, {"n": "109", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/minwon/retrieveDctrpsCalcu.do"}, {"n": "118", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/minwon/retrieveFirmAdptPsblYn.do"}, {"n": "127", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/minwon/retrieveFrnrEnterScdDtCfr.do"}, {"n": "136", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/minwon/retrieveLocalCalcView.do"}, {"n": "145", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/minwon/initArarAmtCalcView.do"}, {"n": "154", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/minwon/retrievePibuChwidukPsblYn.do"}, {"n": "163", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/policy/retrieveMediSupportGuide.do"}, {"n": "183", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/policy/retrieveDljbWorkerQlfJgmnt.do"}, {"n": "192", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "계산하기", "u": "/nhis/policy/retrieveStp2FtbfOslfChkList.do"}, {"n": "208", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "확인"}, {"n": "33", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "지원"}, {"n": "36", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "소리"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "화면크기"}]}, {"path": "/nbinfo/wbhfaa06200m30.do", "title": "수술별 진료 정보 목록 | 비급여 정보 포털", "artifact": "p086_www_nhis_or_kr_nbinfo_wbhfaa06200m30_do", "cands": [{"n": "232", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "100", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "108", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "124", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "132", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "140", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "148", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "156", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "164", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "172", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세"}, {"n": "201", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "206", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/nhis/minwon/minwonServiceBoard.do", "title": "민원서비스 목록 | 국민건강보험 (조회순)", "artifact": "p008_www_nhis_or_kr_nhis_minwon_minwonServiceBoard_do", "cands": [{"n": "51", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "53", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/nhis/etc/personalLoginPage.do"}, {"n": "174", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "최신순"}, {"n": "175", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "조회순"}, {"n": "186", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "발급하기", "u": "/nhis/minwon/jpAea00401.do"}, {"n": "198", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "신고하기", "u": "/nhis/minwon/pibuTotalMenu.do"}, {"n": "211", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "발급하기", "u": "/nhis/minwon/jpAea00301.do"}, {"n": "224", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "발급하기", "u": "/nhis/minwon/jpAea00101.do"}, {"n": "237", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "발급하기", "u": "/nhis/minwon/jpAea00501.do"}, {"n": "249", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "조회하기", "u": "/nhis/minwon/retrieveZnCtrbBugwaDescList.do"}, {"n": "261", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "신청하기", "u": "/nhis/minwon/retrieveHwangub.do"}, {"n": "274", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "납부하기", "u": "/nhis/minwon/jpAba00100.do"}, {"n": "286", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "신청하기", "u": "/nhis/minwon/jpAdc00102.do"}, {"n": "299", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "신청하기", "u": "/nhis/minwon/retrieveHwangub.do"}, {"n": "311", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "조회하기", "u": "/nhis/minwon/retrieveIndiYetaList.do"}]}, {"path": "/nhis/minwon/wbhapa01000m01.do", "title": "재난적의료비 지원사업 | 국민건강보험", "artifact": "p101_www_nhis_or_kr_nhis_minwon_wbhapa01000m01_do", "cands": [{"n": "51", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "53", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/nhis/etc/personalLoginPage.do"}, {"n": "293", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "목록으로"}, {"n": "294", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모의계산하기", "u": "/nhis/policy/retrieveMediSupportGuide.do"}, {"n": "309", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "확인"}, {"n": "33", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "지원"}, {"n": "36", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "소리"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "화면크기"}, {"n": "42", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Language"}, {"n": "24", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "팝업 닫기"}, {"n": "322", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "분야별 업무사이트"}, {"n": "324", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "58", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "민원서비스"}, {"n": "60", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "건강모아"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "정책·제도"}]}, {"path": "/nbinfo/wbhfaa06200m49.do", "title": "자가 건강관리 동영상 목록 | 비급여 정보 포털", "artifact": "p093_www_nhis_or_kr_nbinfo_wbhfaa06200m49_do", "cands": [{"n": "201", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "170", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "175", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "63", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "142", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "143", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "144", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "145", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "146", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "34", "c": "link", "p": "detail_link", "e": 1, "t": "진료비 정보", "u": "/nbinfo/wbhfaa06200m47.do"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "진료비 정보 바로알기", "u": "/nbinfo/wbhfaa06200m47.do"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "진료비 정보(입원)", "u": "/nbinfo/wbhfaa06200m48.do"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "자가 건강관리 동영상", "u": "/nbinfo/wbhfaa06200m49.do"}]}, {"path": "/nbinfo/htmc_guide.do", "title": "비급여 이용 가이드 < 비급여 바로 알기 | 비급여 정보 포털", "artifact": "p082_www_nhis_or_kr_nbinfo_htmc_guide_do", "cands": [{"n": "138", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "107", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "112", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "59", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "34", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 바로 알기", "u": "/nbinfo/htmc_guide.do"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이용 가이드", "u": "/nbinfo/htmc_guide.do"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이해하기", "u": "/nbinfo/htmc_under.do"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 소식", "u": "/nbinfo/htmc_notice.do"}, {"n": "47", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 바로 알기", "u": "/nbinfo/htmc_guide.do"}, {"n": "49", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이용 가이드", "u": "/nbinfo/htmc_guide.do"}, {"n": "64", "c": "link", "p": "detail_link", "e": 1, "t": "항목별 가격 정보 바로가기 >", "u": "http://www.nhis.or.kr/nbinfo/wbhfaa06200m28.do"}, {"n": "67", "c": "link", "p": "detail_link", "e": 1, "t": "수술별 진료 정보 바로가기 >", "u": "http://www.nhis.or.kr/nbinfo/wbhfaa06200m30.do"}, {"n": "70", "c": "link", "p": "detail_link", "e": 1, "t": "안전성ㆍ효과성 정보 바로가기 >", "u": "http://www.nhis.or.kr/nbinfo/wbhfaa06200m31.do"}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "국민건강보험 건강모아 바로가기 >", "u": "https://www.nhis.or.kr/nhis/healthin/retrieveDiseVltGnlSymp."}]}, {"path": "/nbinfo/wbhfaa06200m39.do", "title": "자료실 목록 | 비급여 정보 포털", "artifact": "p097_www_nhis_or_kr_nbinfo_wbhfaa06200m39_do", "cands": [{"n": "227", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "196", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "201", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "63", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "171", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "172", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "34", "c": "link", "p": "detail_link", "e": 1, "t": "게시판", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "홈페이지 이용 안내", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "자주 묻는 질문", "u": "/nbinfo/wbhfaa06200m37.do"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "자료실", "u": "/nbinfo/wbhfaa06200m39.do"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "/nbinfo/wbhfaa06200m40.do"}, {"n": "49", "c": "link", "p": "detail_link", "e": 1, "t": "게시판", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "51", "c": "link", "p": "detail_link", "e": 1, "t": "자료실", "u": "/nbinfo/wbhfaa06200m39.do"}]}, {"path": "/nbinfo/wbhfaa06200m37.do", "title": "자주 묻는 질문(FAQ) 목록 | 비급여 정보 포털", "artifact": "p096_www_nhis_or_kr_nbinfo_wbhfaa06200m37_do", "cands": [{"n": "132", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "101", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "106", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "76", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "77", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "34", "c": "link", "p": "detail_link", "e": 1, "t": "게시판", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "홈페이지 이용 안내", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "자주 묻는 질문", "u": "/nbinfo/wbhfaa06200m37.do"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "자료실", "u": "/nbinfo/wbhfaa06200m39.do"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "사이트맵", "u": "/nbinfo/wbhfaa06200m40.do"}, {"n": "49", "c": "link", "p": "detail_link", "e": 1, "t": "게시판", "u": "/nbinfo/htmc_site_guide.do"}, {"n": "51", "c": "link", "p": "detail_link", "e": 1, "t": "자주 묻는 질문", "u": "/nbinfo/wbhfaa06200m37.do"}, {"n": "14", "c": "link", "p": "section_nav", "e": 1, "t": "비급여 바로 알기", "u": "/nbinfo/htmc_guide.do"}]}, {"path": "/nbinfo/htmc_notice.do", "title": "비급여 소식 목록 | 비급여 정보 포털", "artifact": "p084_www_nhis_or_kr_nbinfo_htmc_notice_do", "cands": [{"n": "165", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "맨위로 ↑"}, {"n": "134", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "입력"}, {"n": "139", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트 +"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "59", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "61", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "110", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "34", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 바로 알기", "u": "/nbinfo/htmc_guide.do"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이용 가이드", "u": "/nbinfo/htmc_guide.do"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 이해하기", "u": "/nbinfo/htmc_under.do"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 소식", "u": "/nbinfo/htmc_notice.do"}, {"n": "47", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 바로 알기", "u": "/nbinfo/htmc_guide.do"}, {"n": "49", "c": "link", "p": "detail_link", "e": 1, "t": "비급여 소식", "u": "/nbinfo/htmc_notice.do"}, {"n": "14", "c": "link", "p": "section_nav", "e": 1, "t": "비급여 바로 알기", "u": "/nbinfo/htmc_guide.do"}, {"n": "16", "c": "link", "p": "section_nav", "e": 1, "t": "알고 받는 비급여", "u": "/nbinfo/wbhfaa06200m28.do"}]}]}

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
Generate a QA suite for site 'nhis' with augmentation: mix=form_fill_heavy, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

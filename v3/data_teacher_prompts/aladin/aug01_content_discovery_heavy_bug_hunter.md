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
{"site": {"name": "알라딘", "rootHost": "www.aladin.co.kr", "analyzedPageCount": 68, "briefedPageCount": 68}, "pageGroups": [{"group": "misc", "count": 67, "examples": ["/events/wevent.aspx", "/shop/wbrowse.aspx", "/home/wbookmain.aspx"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/events/wevent.aspx", "/", "/shop/wbrowse.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/shop/wbrowse.aspx", "/", "/home/wbookmain.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/events/wevent.aspx", "/shop/wbrowse.aspx", "/events/wevent_main.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/aladdin/wclassbook_intro.aspx", "/banner/wadbanner_redirect.aspx", "/events/wevent_usedshop.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/shop/common/wnew.aspx", "/shop/book/wHotSale.aspx", "/shop/common/wbest.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/shop/wbrowse.aspx", "/m/mgoods.aspx", "/account/waccount_makenew.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/usedstore/wstoremain.aspx", "/banner/wadbanner_redirect.aspx", "/events/wevent_usedshop.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/events/wevent.aspx", "/", "/home/wbookmain.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/events/wevent.aspx", "/m/BookFund/Main.aspx", "/mybookshop/main.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "scroll-controls", "type": "utility", "subtype": "utility_scroll_control", "description": "Floating scroll-to-top utility buttons.", "representativePageGroups": ["misc"], "representativePaths": ["/usedstore/wshoppinglist.aspx", "/usedstore/wStoreHelp.aspx", "/usedstore/wStoreHelp2.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["scroll_navigation"], "assertionHints": ["scroll_position_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc"], "representativePaths": ["/shop/common/wnew.aspx", "/shop/common/wbest.aspx", "/m/mgoods.aspx"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/home/wonlymain.aspx", "/home/webookmain.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/mybookshop/main.aspx", "/supplier/wmain.aspx"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns", "carousels", "tabs-and-accordions", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "dropdowns", "carousels", "tabs-and-accordions", "modals"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "scroll_position_changed", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry", "global-navigation"], "regression": ["detail-entry", "support-entry", "pagination", "external-links", "expand-more"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["dropdowns", "carousels", "tabs-and-accordions", "modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "dropdowns", "carousels", "tabs-and-accordions", "modals"]}}

[ANALYSIS-SUMMARY]
{"host": "www.aladin.co.kr", "n_total_pages": 68, "n_kept_pages": 15, "pages": [{"path": "/m/BookFund/Main.aspx", "title": "북펀드 :알라딘", "artifact": "p010_www_aladin_co_kr_m_BookFund_Main_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "1360", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "+ 더보기"}, {"n": "1125", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1141", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1157", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1173", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1205", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1221", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1237", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1253", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1269", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1285", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}, {"n": "1301", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "책보기", "u": "https://www.aladin.co.kr/shop/wproduct.aspx"}]}, {"path": "/events/wevent_main_foreign.aspx", "title": "이벤트 : 알라딘", "artifact": "p015_www_aladin_co_kr_events_wevent_main_foreign_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "62", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "일본어입력기"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "외국도서"}, {"n": "64", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "HOME", "u": "https://www.aladin.co.kr/home/welcome.aspx"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "국내도서", "u": "https://www.aladin.co.kr/home/wbookmain.aspx"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "전자책", "u": "https://www.aladin.co.kr/home/webookmain.aspx"}, {"n": "23", "c": "link", "p": "detail_link", "e": 1, "t": "외국도서", "u": "https://www.aladin.co.kr/home/wforeignmain.aspx"}, {"n": "25", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘굿즈", "u": "https://www.aladin.co.kr/home/wonlymain.aspx"}, {"n": "27", "c": "link", "p": "detail_link", "e": 1, "t": "온라인중고", "u": "https://www.aladin.co.kr/home/wusedshopmain.aspx"}, {"n": "29", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "우주점", "u": "https://www.aladin.co.kr/usedstore/wonline.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "음반", "u": "https://www.aladin.co.kr/home/wmusicmain.aspx"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "블루레이", "u": "https://www.aladin.co.kr/home/wdvdmain.aspx"}]}, {"path": "/events/wevent_main.aspx", "title": "이벤트 : 알라딘", "artifact": "p009_www_aladin_co_kr_events_wevent_main_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "국내도서"}, {"n": "62", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "HOME", "u": "https://www.aladin.co.kr/home/welcome.aspx"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "국내도서", "u": "https://www.aladin.co.kr/home/wbookmain.aspx"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "전자책", "u": "https://www.aladin.co.kr/home/webookmain.aspx"}, {"n": "23", "c": "link", "p": "detail_link", "e": 1, "t": "외국도서", "u": "https://www.aladin.co.kr/home/wforeignmain.aspx"}, {"n": "25", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘굿즈", "u": "https://www.aladin.co.kr/home/wonlymain.aspx"}, {"n": "27", "c": "link", "p": "detail_link", "e": 1, "t": "온라인중고", "u": "https://www.aladin.co.kr/home/wusedshopmain.aspx"}, {"n": "29", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "우주점", "u": "https://www.aladin.co.kr/usedstore/wonline.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "음반", "u": "https://www.aladin.co.kr/home/wmusicmain.aspx"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "블루레이", "u": "https://www.aladin.co.kr/home/wdvdmain.aspx"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "커피", "u": "https://www.aladin.co.kr/home/wcoffeemain.aspx"}]}, {"path": "/aladdin/waladdin.aspx", "title": "회사소개 : 알라딘", "artifact": "p024_www_aladin_co_kr_aladdin_waladdin_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "국내도서"}, {"n": "62", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "HOME", "u": "https://www.aladin.co.kr/home/welcome.aspx"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "국내도서", "u": "https://www.aladin.co.kr/home/wbookmain.aspx"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "전자책", "u": "https://www.aladin.co.kr/home/webookmain.aspx"}, {"n": "23", "c": "link", "p": "detail_link", "e": 1, "t": "외국도서", "u": "https://www.aladin.co.kr/home/wforeignmain.aspx"}, {"n": "25", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘굿즈", "u": "https://www.aladin.co.kr/home/wonlymain.aspx"}, {"n": "27", "c": "link", "p": "detail_link", "e": 1, "t": "온라인중고", "u": "https://www.aladin.co.kr/home/wusedshopmain.aspx"}, {"n": "29", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "우주점", "u": "https://www.aladin.co.kr/usedstore/wonline.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "음반", "u": "https://www.aladin.co.kr/home/wmusicmain.aspx"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "블루레이", "u": "https://www.aladin.co.kr/home/wdvdmain.aspx"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "커피", "u": "https://www.aladin.co.kr/home/wcoffeemain.aspx"}]}, {"path": "/events/wevent_usedshop.aspx", "title": "알라딘", "artifact": "p040_www_aladin_co_kr_events_wevent_usedshop_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "온라인 중고"}, {"n": "62", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "HOME", "u": "https://www.aladin.co.kr/home/welcome.aspx"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "국내도서", "u": "https://www.aladin.co.kr/home/wbookmain.aspx"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "전자책", "u": "https://www.aladin.co.kr/home/webookmain.aspx"}, {"n": "23", "c": "link", "p": "detail_link", "e": 1, "t": "외국도서", "u": "https://www.aladin.co.kr/home/wforeignmain.aspx"}, {"n": "25", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘굿즈", "u": "https://www.aladin.co.kr/home/wonlymain.aspx"}, {"n": "27", "c": "link", "p": "detail_link", "e": 1, "t": "온라인중고", "u": "https://www.aladin.co.kr/home/wusedshopmain.aspx"}, {"n": "29", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "우주점", "u": "https://www.aladin.co.kr/usedstore/wonline.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "음반", "u": "https://www.aladin.co.kr/home/wmusicmain.aspx"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "블루레이", "u": "https://www.aladin.co.kr/home/wdvdmain.aspx"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "커피", "u": "https://www.aladin.co.kr/home/wcoffeemain.aspx"}]}, {"path": "/shop/UsedShop/wuseditemall.aspx", "title": "[알라딘]미제레레", "artifact": "p067_www_aladin_co_kr_shop_UsedShop_wuseditemall_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "온라인 중고"}, {"n": "62", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "HOME", "u": "https://www.aladin.co.kr/home/welcome.aspx"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "국내도서", "u": "https://www.aladin.co.kr/home/wbookmain.aspx"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "전자책", "u": "https://www.aladin.co.kr/home/webookmain.aspx"}, {"n": "23", "c": "link", "p": "detail_link", "e": 1, "t": "외국도서", "u": "https://www.aladin.co.kr/home/wforeignmain.aspx"}, {"n": "25", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘굿즈", "u": "https://www.aladin.co.kr/home/wonlymain.aspx"}, {"n": "27", "c": "link", "p": "detail_link", "e": 1, "t": "온라인중고", "u": "https://www.aladin.co.kr/home/wusedshopmain.aspx"}, {"n": "29", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "우주점", "u": "https://www.aladin.co.kr/usedstore/wonline.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "음반", "u": "https://www.aladin.co.kr/home/wmusicmain.aspx"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "블루레이", "u": "https://www.aladin.co.kr/home/wdvdmain.aspx"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "커피", "u": "https://www.aladin.co.kr/home/wcoffeemain.aspx"}]}, {"path": "/usedstore/wstoremain.aspx", "title": "중고매장 가로수길점 : 알라딘", "artifact": "p035_www_aladin_co_kr_usedstore_wstoremain_aspx", "cands": [{"n": "14", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "58", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "매장 전경", "u": "https://blog.aladin.co.kr/offservice/9516926"}, {"n": "56", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "약도 보기", "u": "https://www.aladin.co.kr/usedstore/wStoreHelp.aspx"}, {"n": "27", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "7", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "9", "c": "link", "p": "detail_link", "e": 1, "t": "온라인 알라딘", "u": "https://www.aladin.co.kr/home/start.aspx"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "쇼핑목록", "u": "http://www.aladin.co.kr/usedstore/wshoppinglist.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "매장 소개 / 위치", "u": "https://www.aladin.co.kr/usedstore/wStoreHelp.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "매장 안내도", "u": "https://www.aladin.co.kr/usedstore/wStoreHelp2.aspx"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘 굿즈", "u": "https://www.aladin.co.kr/usedstore/AladinOnly.aspx"}, {"n": "39", "c": "link", "p": "detail_link", "e": 1, "t": "새상품 음반", "u": "https://www.aladin.co.kr/usedstore/AladinOnly.aspx"}, {"n": "41", "c": "link", "p": "detail_link", "e": 1, "t": "분야별보기", "u": "https://www.aladin.co.kr/usedstore/wbrowse.aspx"}, {"n": "73", "c": "link", "p": "detail_link", "e": 1, "t": "지도보기", "u": "https://www.aladin.co.kr/usedstore/wStoreHelp.aspx"}, {"n": "81", "c": "link", "p": "detail_link", "e": 1, "t": "고객이 방금 팔고간 책", "u": "https://www.aladin.co.kr/UsedStore/wNewUsedBook.aspx"}, {"n": "124", "c": "link", "p": "detail_link", "e": 1, "t": "싸게 파는 책", "u": "https://www.aladin.co.kr/UsedStore/wFlatPriceBook.aspx"}]}, {"path": "/usedstore/wStoreHelp.aspx", "title": "알라딘: 가로수길점", "artifact": "p054_www_aladin_co_kr_usedstore_wStoreHelp_aspx", "cands": [{"n": "14", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "42", "c": "button", "p": "scroll_to_top", "i": "high", "e": 1, "t": "위로가기"}, {"n": "27", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "7", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "9", "c": "link", "p": "detail_link", "e": 1, "t": "온라인 알라딘", "u": "https://www.aladin.co.kr/home/start.aspx"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "쇼핑목록", "u": "http://www.aladin.co.kr/usedstore/wshoppinglist.aspx"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "매장 소개 / 위치", "u": "/usedstore/wStoreHelp.aspx"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "매장 안내도", "u": "/usedstore/wStoreHelp2.aspx"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "알라딘 굿즈", "u": "/usedstore/AladinOnly.aspx"}, {"n": "39", "c": "link", "p": "detail_link", "e": 1, "t": "새상품 음반", "u": "/usedstore/AladinOnly.aspx"}, {"n": "41", "c": "link", "p": "detail_link", "e": 1, "t": "분야별보기", "u": "/usedstore/wbrowse.aspx"}, {"n": "169", "c": "link", "p": "detail_link", "e": 1, "t": "매장소식", "u": "/events/wevent.aspx"}, {"n": "174", "c": "link", "p": "detail_link", "e": 1, "t": "매장 첫 구매 시 5%적립", "u": "/events/wevent.aspx"}, {"n": "185", "c": "link", "p": "detail_link", "e": 1, "t": "매장의 위치/주소/전화번호를 알고 싶어요.", "u": "/usedstore/wStoreHelp.aspx"}, {"n": "187", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장의 재고 유무/가격/외관상태등 확인 가능한가요?", "u": "/cs_center/wcs_faq_detail.aspx"}]}, {"path": "/usedstore/AladinOnly.aspx", "title": "알라딘", "artifact": "p056_www_aladin_co_kr_usedstore_AladinOnly_aspx", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "101", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "103", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "105", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "107", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "109", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "111", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "113", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "115", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "8"}, {"n": "117", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "9"}, {"n": "119", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "10"}, {"n": "1355", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1357", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1359", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}]}, {"path": "/usedstore/wbrowse.aspx", "title": "알라딘", "artifact": "p057_www_aladin_co_kr_usedstore_wbrowse_aspx", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "293", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "295", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "297", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "299", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "301", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "303", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "305", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "307", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "8"}, {"n": "309", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "9"}, {"n": "311", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "10"}, {"n": "1663", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1665", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1667", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}]}, {"path": "/UsedStore/wNewUsedBook.aspx", "title": "[알라딘] \"좋은 책을 고르는 방법, 알라딘\"", "artifact": "p058_www_aladin_co_kr_UsedStore_wNewUsedBook_aspx", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "173", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "175", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "177", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "179", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "181", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "183", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "185", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "1590", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1592", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1594", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "1596", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "1598", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "1600", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}]}, {"path": "/UsedStore/wFlatPriceBook.aspx", "title": "[알라딘] 싸게 파는 책", "artifact": "p060_www_aladin_co_kr_UsedStore_wFlatPriceBook_aspx", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "168", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "170", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "172", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "174", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "176", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "1624", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1626", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1628", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "1630", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "1632", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "8", "c": "link", "p": "detail_link", "e": 1, "t": "중고매장", "u": "https://www.aladin.co.kr/usedstore/wgate.aspx"}, {"n": "10", "c": "link", "p": "detail_link", "e": 1, "t": "온라인 알라딘", "u": "https://www.aladin.co.kr/home/start.aspx"}, {"n": "13", "c": "link", "p": "detail_link", "e": 1, "t": "쇼핑목록", "u": "http://www.aladin.co.kr/usedstore/wshoppinglist.aspx"}]}, {"path": "/UsedStore/AladinOnly.aspx", "title": "알라딘", "artifact": "p061_www_aladin_co_kr_UsedStore_AladinOnly_aspx", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "101", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "103", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "105", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "107", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "109", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "111", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "113", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "7"}, {"n": "115", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "8"}, {"n": "117", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "9"}, {"n": "119", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "10"}, {"n": "1355", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1357", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1359", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}]}, {"path": "/shop/wEbookSerial.aspx", "title": "알라딘: 연재 eBook", "artifact": "p013_www_aladin_co_kr_shop_wEbookSerial_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "293", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "전체선택"}, {"n": "295", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "297", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보관함 담기"}, {"n": "299", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마이리스트 담기"}, {"n": "1779", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "전체선택"}, {"n": "1781", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "1783", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보관함 담기"}, {"n": "1785", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마이리스트 담기"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "eBook"}, {"n": "62", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "266", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "268", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "270", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}]}, {"path": "/shop/common/wseriesitem.aspx", "title": ": 알라딘", "artifact": "p068_www_aladin_co_kr_shop_common_wseriesitem_aspx", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.aladin.co.kr/account/waccount_makenew.aspx"}, {"n": "340", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "전체선택"}, {"n": "342", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "344", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보관함 담기"}, {"n": "346", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마이리스트 담기"}, {"n": "349", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "전체선택"}, {"n": "351", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장바구니 담기"}, {"n": "353", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보관함 담기"}, {"n": "355", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마이리스트 담기"}, {"n": "58", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "국내도서"}, {"n": "62", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "12", "c": "link", "p": "detail_link", "e": 1, "t": "HOME", "u": "https://www.aladin.co.kr/home/welcome.aspx"}, {"n": "14", "c": "link", "p": "detail_link", "e": 1, "t": "국내도서", "u": "https://www.aladin.co.kr/home/wbookmain.aspx"}, {"n": "16", "c": "link", "p": "detail_link", "e": 1, "t": "전자책", "u": "https://www.aladin.co.kr/home/webookmain.aspx"}]}]}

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
Generate a QA suite for site 'aladin' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

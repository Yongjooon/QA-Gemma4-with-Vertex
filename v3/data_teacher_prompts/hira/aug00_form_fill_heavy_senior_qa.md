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
{"site": {"name": "건강보험심사평가원", "rootHost": "www.hira.or.kr", "analyzedPageCount": 22, "briefedPageCount": 22}, "pageGroups": [{"group": "misc", "count": 21, "examples": ["/main.do", "/dummy.do", "/bbsDummy.do"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main.do", "/", "/dummy.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main.do", "/", "/dummy.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/bbsDummy.do", "/eng/main.do", "/re/certificate/userGbn.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/bbsDummy.do", "/re/certificate/userGbn.do", "/ra/spclMgtAdmInfm/spclMgtAdmInfm.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/eng/main.do", "/ra/spclMgtAdmInfm/spclMgtAdmInfm.do", "/ra/dtlCndHospSrch/dtlCndHospSrch.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/bbsDummy.do", "/re/certificate/userGbn.do", "/ra/autoInsurance/autoInsurance.do"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main.do", "/", "/npay/index.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main.do", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/eng/main.do", "/co/searchEn.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "downloads", "type": "navigation", "subtype": "download_link", "description": "Direct file downloads (pdf/zip/hwp/etc.).", "representativePageGroups": ["misc"], "representativePaths": ["/dummy.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["download_started"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/npay/index.do"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/ra/trend/study/getReportList.do"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns", "modals", "tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "tabs-and-accordions", "primary-cta"]}, "assertionVocabulary": ["auth_redirected", "download_started", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry"], "regression": ["detail-entry", "footer-navigation", "dropdowns", "external-links", "modals"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["dropdowns", "modals", "tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "downloads"], "reviewFirst": [], "needsBriefRecheck": ["search", "tabs-and-accordions", "primary-cta"]}}

[ANALYSIS-SUMMARY]
{"host": "www.hira.or.kr", "n_total_pages": 22, "n_kept_pages": 15, "pages": [{"path": "/dummy.do", "title": "개인정보 처리방침 < 고객지원 < 건강보험심사평가원", "artifact": "p005_www_hira_or_kr_dummy_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "323", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/private3_1_202512.pdf"}, {"n": "326", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/private3_2_202512.pdf"}, {"n": "348", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드"}, {"n": "351", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation5_202512.pdf"}, {"n": "432", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/private5_202512.pdf"}, {"n": "454", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/private3_202512.pdf"}, {"n": "502", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation2_202512.pdf"}, {"n": "557", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation1_202605.xlsx"}, {"n": "680", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation9_202509.pdf"}, {"n": "754", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation_cookie_202506.pdf"}, {"n": "894", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation_open_202406.pdf"}, {"n": "901", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation3_202509.pdf"}, {"n": "911", "c": "button", "p": "download_link", "i": "high", "e": 1, "t": "다운로드", "u": "/cms/customer/05/privateinformation6_202509.pdf"}]}, {"path": "/ra/eval/getDiagEvlView.do", "title": "병원평가안내 < 병원평가 < 의료평가정보 < 의료정보 < 건강보험심사평가원", "artifact": "p007_www_hira_or_kr_ra_eval_getDiagEvlView_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "120", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세보기"}, {"n": "121", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "평가보고서"}, {"n": "127", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세보기"}, {"n": "128", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "평가보고서"}, {"n": "134", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세보기"}, {"n": "135", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "평가보고서"}, {"n": "137", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "기타 평가안내문"}, {"n": "143", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세보기"}, {"n": "144", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "평가보고서"}, {"n": "157", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상세보기"}]}, {"path": "/ra/trend/study/getReportList.do", "title": "연구보고서 < 연구 · 통계 < 의료정보 < 건강보험심사평가원", "artifact": "p012_www_hira_or_kr_ra_trend_study_getReportList_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "267", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "100", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "101", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "106", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "107", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "226", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "228", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "230", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "232", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}]}, {"path": "/ra/medi/form.do", "title": "의약품 안전사용 서비스 (DUR) 국민 체험관 < 의약품정보 < 의료정보 < 건강보험심사평가원", "artifact": "p011_www_hira_or_kr_ra_medi_form_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "238", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "106", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이용안내 Tip"}, {"n": "107", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "웹툰으로 이해하는 제도", "u": "/bbsDummy.do"}, {"n": "163", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "결과보기"}, {"n": "211", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "224", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "225", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "114", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "121", "c": "search", "p": "search_submit", "i": "high", "e": 1}]}, {"path": "/rb/npay/index.do", "title": "진료비 확인 < 조회·신청 < 건강보험심사평가원", "artifact": "p017_www_hira_or_kr_rb_npay_index_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "311", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "169", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "292", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "297", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "298", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "내가 먹는 약! 한눈에", "u": "/rb/dur/form.do"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "비급여진료비정보", "u": "/npay/index.do"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "서비스 안내", "u": "/rb/npay/index.do"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "사례로 보는 진료비 확인 서비스", "u": "/bbsDummy.do"}]}, {"path": "/rb/calc/form.do", "title": "약국비용 계산기 < 조회·신청 < 건강보험심사평가원", "artifact": "p020_www_hira_or_kr_rb_calc_form_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "309", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "167", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "추가"}, {"n": "221", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "222", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "계산하기"}, {"n": "282", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "295", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "296", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "88", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "197", "c": "search", "p": "search_input", "i": "high", "e": 1}]}, {"path": "/ra/dtlCndHospSrch/dtlCndHospSrch.do", "title": "세부조건별 의료기관 찾기 < 의료정보 < 건강보험심사평가원", "artifact": "p010_www_hira_or_kr_ra_dtlCndHospSrch_dtlCndHospSrch_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "186", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "98", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "HIRA건강지도 바로가기", "u": "/ra/hosp/getHealthMap.do"}, {"n": "99", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이용안내"}, {"n": "141", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "142", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "검색"}, {"n": "161", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "172", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "173", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "병원 · 약국찾기", "u": "/ra/hosp/getHealthMap.do"}]}, {"path": "/rb/dmt/npayinfo/dmtNpayInfoList.do", "title": "디지털의료기술 비급여정보 < 조회·신청 < 건강보험심사평가원", "artifact": "p018_www_hira_or_kr_rb_dmt_npayinfo_dmtNpayInfoList_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "179", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "134", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "135", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "검색"}, {"n": "154", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "165", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "166", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "내가 먹는 약! 한눈에", "u": "/rb/dur/form.do"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "비급여진료비정보", "u": "/npay/index.do"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "디지털의료기술 비급여정보", "u": "/rb/dmt/npayinfo/dmtNpayInfoList.do"}]}, {"path": "/re/certificate/userGbn.do", "title": "공동인증서 등록 < 인증센터 < 고객지원 < 건강보험심사평가원", "artifact": "p004_www_hira_or_kr_re_certificate_userGbn_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "174", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "147", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "160", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "161", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "55", "c": "link", "p": "detail_link", "e": 1, "t": "공동인증서 등록", "u": "/re/certificate/userGbn.do"}, {"n": "61", "c": "link", "p": "detail_link", "e": 1, "t": "웹 접근성 안내", "u": "/dummy.do"}, {"n": "63", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "/dummy.do"}, {"n": "67", "c": "link", "p": "detail_link", "e": 1, "t": "고정형·이동형 영상정보처리기기 운영·관리 방침", "u": "/dummy.do"}, {"n": "69", "c": "link", "p": "detail_link", "e": 1, "t": "설치 프로그램", "u": "/dummy.do"}]}, {"path": "/ra/autoInsurance/autoInsurance.do", "title": "자동차보험 진료(청구)기관 찾기 < 의료정보 < 건강보험심사평가원", "artifact": "p014_www_hira_or_kr_ra_autoInsurance_autoInsurance_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "185", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "140", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "141", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "검색"}, {"n": "160", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "171", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "172", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "병원 · 약국찾기", "u": "/ra/hosp/getHealthMap.do"}, {"n": "57", "c": "link", "p": "detail_link", "e": 1, "t": "특수운영기관 정보", "u": "/ra/spclMgtAdmInfm/spclMgtAdmInfm.do"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "세부조건별 의료기관 찾기", "u": "/ra/dtlCndHospSrch/dtlCndHospSrch.do"}]}, {"path": "/rb/dur/form.do", "title": "내가 먹는 약! 한눈에 < 조회·신청 < 건강보험심사평가원", "artifact": "p015_www_hira_or_kr_rb_dur_form_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "163", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "‘내가 먹는 약! 한눈에’ 조회하기"}, {"n": "136", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "150", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "내가 먹는 약! 한눈에", "u": "/rb/dur/form.do"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "비급여진료비정보", "u": "/npay/index.do"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "디지털의료기술 비급여정보", "u": "/rb/dmt/npayinfo/dmtNpayInfoList.do"}, {"n": "61", "c": "link", "p": "detail_link", "e": 1, "t": "내 진료정보 열람", "u": "/dummy.do"}]}, {"path": "/rb/cvapl/form.do", "title": "자기근무이력 < 조회·신청 < 건강보험심사평가원", "artifact": "p019_www_hira_or_kr_rb_cvapl_form_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "157", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "113", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자기근무 이력조회"}, {"n": "132", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "144", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "내가 먹는 약! 한눈에", "u": "/rb/dur/form.do"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "비급여진료비정보", "u": "/npay/index.do"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "디지털의료기술 비급여정보", "u": "/rb/dmt/npayinfo/dmtNpayInfoList.do"}, {"n": "61", "c": "link", "p": "detail_link", "e": 1, "t": "내 진료정보 열람", "u": "/dummy.do"}]}, {"path": "/ra/stcIlnsInfm/seasonslnsInfm.do", "title": "성별 < 통계로 보는 질병정보 < 건강정보 < 의료정보 < 건강보험심사평가원", "artifact": "p013_www_hira_or_kr_ra_stcIlnsInfm_seasonslnsInfm_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "190", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "163", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "176", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "177", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "병원 · 약국찾기", "u": "/ra/hosp/getHealthMap.do"}, {"n": "57", "c": "link", "p": "detail_link", "e": 1, "t": "특수운영기관 정보", "u": "/ra/spclMgtAdmInfm/spclMgtAdmInfm.do"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "세부조건별 의료기관 찾기", "u": "/ra/dtlCndHospSrch/dtlCndHospSrch.do"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "HIRA 전자자료", "u": "/ra/ebook/list.do"}, {"n": "70", "c": "link", "p": "detail_link", "e": 1, "t": "통계로 보는 질병정보", "u": "/ra/stcIlnsInfm/seasonslnsInfm.do"}]}, {"path": "/ra/spclMgtAdmInfm/spclMgtAdmInfm.do", "title": "특수운영기관 정보 < 의료정보 < 건강보험심사평가원", "artifact": "p009_www_hira_or_kr_ra_spclMgtAdmInfm_spclMgtAdmInfm_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "195", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "150", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "151", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "검색"}, {"n": "170", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "181", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "182", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "병원 · 약국찾기", "u": "/ra/hosp/getHealthMap.do"}, {"n": "57", "c": "link", "p": "detail_link", "e": 1, "t": "특수운영기관 정보", "u": "/ra/spclMgtAdmInfm/spclMgtAdmInfm.do"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "세부조건별 의료기관 찾기", "u": "/ra/dtlCndHospSrch/dtlCndHospSrch.do"}]}, {"path": "/bbsDummy.do", "title": "상세보기 < 공지사항 < HIRA 소식 < 기관소식 < 건강보험심사평가원", "artifact": "p003_www_hira_or_kr_bbsDummy_do", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "251", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "찾아오시는 길", "u": "/dummy.do"}, {"n": "15", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인증센터", "u": "/re/certificate/userGbn.do"}, {"n": "17", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인정보 처리방침", "u": "/dummy.do"}, {"n": "20", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Language"}, {"n": "224", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의견등록"}, {"n": "237", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "주요연계업무 사이트"}, {"n": "238", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "관련 사이트"}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "통합검색"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "공지사항", "u": "/bbsDummy.do"}, {"n": "61", "c": "link", "p": "detail_link", "e": 1, "t": "보도자료", "u": "/bbsDummy.do"}, {"n": "63", "c": "link", "p": "detail_link", "e": 1, "t": "심평정보통", "u": "/bbsDummy.do"}, {"n": "68", "c": "link", "p": "detail_link", "e": 1, "t": "HIRA 홍보관", "u": "/bbsDummy.do"}, {"n": "70", "c": "link", "p": "detail_link", "e": 1, "t": "배너존", "u": "/re/news/getPopUpZoneList.do"}]}]}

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
Generate a QA suite for site 'hira' with augmentation: mix=form_fill_heavy, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

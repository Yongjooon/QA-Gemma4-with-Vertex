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
{"site": {"name": "삼성카드", "rootHost": "www.samsungcard.com", "analyzedPageCount": 71, "briefedPageCount": 71}, "pageGroups": [{"group": "misc", "count": 56, "examples": ["/personal/customer-service/guide/UHPPCC0381M0.jsp", "/sme/main/USMECO0101M0.jsp", "/personal/login/UHPPCO0301M0.jsp"]}, {"group": "ir", "count": 9, "examples": ["/company/IR/announce/product/UHPPCI0141M0.jsp", "/company/IR/announce/informaiton/UHPPCI0138M0.jsp", "/company/IR/financial-information/balance-sheet/UHPPCI0132M0.jsp"]}, {"group": "responsibility", "count": 5, "examples": ["/company/ESG/principles/UHPPCI0301M0.jsp", "/company/ESG/Strategy/UHPPCI0302M0.jsp", "/company/ESG/Environmental/UHPPCI0303M0.jsp"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "ir", "responsibility"], "representativePaths": ["/personal/customer-service/guide/UHPPCC0381M0.jsp", "/company/IR/announce/product/UHPPCI0141M0.jsp", "/company/ESG/principles/UHPPCI0301M0.jsp"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/sme/main/USMECO0101M0.jsp", "/", "/personal/login/UHPPCO0301M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/personal/customer-service/guide/UHPPCC0381M0.jsp", "/", "/sme/main/USMECO0101M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/sme/main/USMECO0101M0.jsp", "/corporation/main/UHPCCO0101M0.jsp", "/merchant/main/UHPMCO0101M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home", "ir", "responsibility"], "representativePaths": ["/personal/customer-service/guide/UHPPCC0381M0.jsp", "/", "/company/IR/announce/product/UHPPCI0141M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/corporation/main/UHPCCO0101M0.jsp", "/merchant/main/UHPMCO0101M0.jsp", "/corporation/card/all/UHPCCA0103M0.jsp"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc", "ir", "responsibility"], "representativePaths": ["/personal/customer-service/guide/UHPPCC0381M0.jsp", "/company/IR/announce/product/UHPPCI0141M0.jsp", "/company/ESG/principles/UHPPCI0301M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/sme/main/USMECO0101M0.jsp", "/sme/cargo-transportation/USMECO0203M0.jsp", "/sme/card/biz-card/UHPPCA0204M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/personal/services/rglr-stlm/UHPPPS2001M0.jsp", "/sme/cargo-transportation/USMECO0203M0.jsp", "/personal/card/cardfinder/UHPPCA0102M0.jsp"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/sme/main/USMECO0101M0.jsp", "/sme/cargo-transportation/USMECO0203M0.jsp", "/sme/card/biz-card/UHPPCA0204M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["ir"], "representativePaths": ["/company/IR/announce/product/UHPPCI0141M0.jsp", "/company/IR/announce/informaiton/UHPPCI0138M0.jsp", "/company/IR/announce/informaiton/UHPPCI0139M0.jsp"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/personal/card/cardfinder/UHPPCA0102M0.jsp", "/home/card/cardinfo/PGHPPCCCardCardinfoDetails001"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/personal/certification/registration/UHPPCC0301M0.jsp"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["carousels", "tabs-and-accordions", "dropdowns", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["carousels", "search", "modals"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry", "global-navigation"], "regression": ["tabs-and-accordions", "dropdowns", "global-navigation", "footer-navigation", "detail-entry"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["carousels", "tabs-and-accordions", "dropdowns", "modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["carousels", "search", "modals"]}}

[ANALYSIS-SUMMARY]
{"host": "www.samsungcard.com", "n_total_pages": 71, "n_kept_pages": 15, "pages": [{"path": "/sme/cargo-transportation/USMECO0203M0.jsp", "title": "화물운송료 전자고지 결제 서비스", "artifact": "p018_www_samsungcard_com_sme_cargo_transportation_USMECO0203M0_jsp", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0110M0.jsp"}, {"n": "117", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "화물운송료 결제 전용카드 신청"}, {"n": "154", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "패밀리사이트"}, {"n": "15", "c": "link", "p": "detail_link", "e": 1, "t": "개인", "u": "/personal/main/UHPPCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "detail_link", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "19", "c": "link", "p": "detail_link", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "21", "c": "link", "p": "detail_link", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "BIZ카드", "u": "/sme/card/biz-card/UHPPCA0204M0.jsp"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "사업자 서비스", "u": "/sme/benefits/USMEBE0102M0.jsp"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "세무신고 자료", "u": "/personal/card/activity/UHPPRP0801M0.jsp"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "사업 운영자금 지원", "u": "/sme/card/limit/UHPPMM0801M0.jsp"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "/company/main/UHPPCI0198M0.jsp"}, {"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "전자민원접수", "u": "/personal/customer-service/claim/UHPPCC0215M0.jsp"}, {"n": "144", "c": "link", "p": "detail_link", "e": 1, "t": "고객권리안내", "u": "/personal/customer-service/customer-rights/notice/UHPPCC0332"}]}, {"path": "/sme/main/USMECO0101M0.jsp", "title": "PC 개인사업자 > 메인(로그인 전)", "artifact": "p003_www_samsungcard_com_sme_main_USMECO0101M0_jsp", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0110M0.jsp"}, {"n": "216", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "패밀리사이트"}, {"n": "15", "c": "link", "p": "detail_link", "e": 1, "t": "개인", "u": "/personal/main/UHPPCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "detail_link", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "19", "c": "link", "p": "detail_link", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "21", "c": "link", "p": "detail_link", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "BIZ카드", "u": "/sme/card/biz-card/UHPPCA0204M0.jsp"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "사업자 서비스", "u": "/sme/benefits/USMEBE0102M0.jsp"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "세무신고 자료", "u": "/personal/card/activity/UHPPRP0801M0.jsp"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "사업 운영자금 지원", "u": "/sme/card/limit/UHPPMM0801M0.jsp"}, {"n": "199", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "/company/main/UHPPCI0198M0.jsp"}, {"n": "201", "c": "link", "p": "detail_link", "e": 1, "t": "전자민원접수", "u": "/personal/customer-service/claim/UHPPCC0215M0.jsp"}, {"n": "206", "c": "link", "p": "detail_link", "e": 1, "t": "고객권리안내", "u": "/personal/customer-service/customer-rights/notice/UHPPCC0332"}, {"n": "208", "c": "link", "p": "detail_link", "e": 1, "t": "금융사기피해예방", "u": "/personal/customer-service/provention/accident/UHPPCC0354M0."}]}, {"path": "/sme/card/biz-card/UHPPCA0204M0.jsp", "title": "BIZ카드 > BIZ 카드 안내·신청", "artifact": "p014_www_samsungcard_com_sme_card_biz_card_UHPPCA0204M0_jsp", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0110M0.jsp"}, {"n": "116", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "패밀리사이트"}, {"n": "15", "c": "link", "p": "detail_link", "e": 1, "t": "개인", "u": "/personal/main/UHPPCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "detail_link", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "19", "c": "link", "p": "detail_link", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "21", "c": "link", "p": "detail_link", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "BIZ카드", "u": "/sme/card/biz-card/UHPPCA0204M0.jsp"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "사업자 서비스", "u": "/sme/benefits/USMEBE0102M0.jsp"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "세무신고 자료", "u": "/personal/card/activity/UHPPRP0801M0.jsp"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "사업 운영자금 지원", "u": "/sme/card/limit/UHPPMM0801M0.jsp"}, {"n": "99", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "/company/main/UHPPCI0198M0.jsp"}, {"n": "101", "c": "link", "p": "detail_link", "e": 1, "t": "전자민원접수", "u": "/personal/customer-service/claim/UHPPCC0215M0.jsp"}, {"n": "106", "c": "link", "p": "detail_link", "e": 1, "t": "고객권리안내", "u": "/personal/customer-service/customer-rights/notice/UHPPCC0332"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "금융사기피해예방", "u": "/personal/customer-service/provention/accident/UHPPCC0354M0."}]}, {"path": "/sme/benefits/USMEBE0102M0.jsp", "title": "사업자 서비스 > 사업지원 서비스", "artifact": "p016_www_samsungcard_com_sme_benefits_USMEBE0102M0_jsp", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0110M0.jsp"}, {"n": "99", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "패밀리사이트"}, {"n": "15", "c": "link", "p": "detail_link", "e": 1, "t": "개인", "u": "/personal/main/UHPPCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "detail_link", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "19", "c": "link", "p": "detail_link", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "21", "c": "link", "p": "detail_link", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "BIZ카드", "u": "/sme/card/biz-card/UHPPCA0204M0.jsp"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "사업자 서비스", "u": "/sme/benefits/USMEBE0102M0.jsp"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "세무신고 자료", "u": "/personal/card/activity/UHPPRP0801M0.jsp"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "사업 운영자금 지원", "u": "/sme/card/limit/UHPPMM0801M0.jsp"}, {"n": "82", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "/company/main/UHPPCI0198M0.jsp"}, {"n": "84", "c": "link", "p": "detail_link", "e": 1, "t": "전자민원접수", "u": "/personal/customer-service/claim/UHPPCC0215M0.jsp"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "고객권리안내", "u": "/personal/customer-service/customer-rights/notice/UHPPCC0332"}, {"n": "91", "c": "link", "p": "detail_link", "e": 1, "t": "금융사기피해예방", "u": "/personal/customer-service/provention/accident/UHPPCC0354M0."}]}, {"path": "/sme/benefits/USMEBE0103M0.jsp", "title": "사업자 서비스 > 세무지원 서비스", "artifact": "p017_www_samsungcard_com_sme_benefits_USMEBE0103M0_jsp", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0110M0.jsp"}, {"n": "105", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "패밀리사이트"}, {"n": "15", "c": "link", "p": "detail_link", "e": 1, "t": "개인", "u": "/personal/main/UHPPCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "detail_link", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "19", "c": "link", "p": "detail_link", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "21", "c": "link", "p": "detail_link", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "31", "c": "link", "p": "detail_link", "e": 1, "t": "BIZ카드", "u": "/sme/card/biz-card/UHPPCA0204M0.jsp"}, {"n": "33", "c": "link", "p": "detail_link", "e": 1, "t": "사업자 서비스", "u": "/sme/benefits/USMEBE0102M0.jsp"}, {"n": "35", "c": "link", "p": "detail_link", "e": 1, "t": "세무신고 자료", "u": "/personal/card/activity/UHPPRP0801M0.jsp"}, {"n": "37", "c": "link", "p": "detail_link", "e": 1, "t": "사업 운영자금 지원", "u": "/sme/card/limit/UHPPMM0801M0.jsp"}, {"n": "88", "c": "link", "p": "detail_link", "e": 1, "t": "회사소개", "u": "/company/main/UHPPCI0198M0.jsp"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "전자민원접수", "u": "/personal/customer-service/claim/UHPPCC0215M0.jsp"}, {"n": "95", "c": "link", "p": "detail_link", "e": 1, "t": "고객권리안내", "u": "/personal/customer-service/customer-rights/notice/UHPPCC0332"}, {"n": "97", "c": "link", "p": "detail_link", "e": 1, "t": "금융사기피해예방", "u": "/personal/customer-service/provention/accident/UHPPCC0354M0."}]}, {"path": "/home/card/cardinfo/PGHPPCCCardCardinfoDetails001", "title": "카드상세_카드안내_삼성카드", "artifact": "p071_www_samsungcard_com_home_card_cardinfo_PGHPPCCCardCardinfoDetails001", "cands": [{"n": "72", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 보기"}, {"n": "82", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 보기"}, {"n": "92", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 보기"}, {"n": "30", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "기프트 서비스"}, {"n": "32", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "빅포인트 적립"}, {"n": "34", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사업필수경비 할인"}, {"n": "36", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "BIZ SERVICE"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "공항 라운지 서비스(The Lounge)"}, {"n": "40", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "SPECIAL PLATE"}, {"n": "42", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마스터 월드 서비스"}, {"n": "44", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "호텔·공항 발렛파킹 서비스"}, {"n": "46", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Dine with Mastercard"}, {"n": "187", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사업자정보확인"}, {"n": "199", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "통신중개판매상품 이메일"}, {"n": "238", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "챗봇 실행하기"}]}, {"path": "/", "title": "삼성카드", "artifact": "p001_www_samsungcard_com_", "cands": [{"n": "22", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "96", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "99", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0210M0.jsp"}, {"n": "84", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "모니모페이"}, {"n": "88", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "금융인증서"}, {"n": "90", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "공동인증서"}, {"n": "120", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "개인카드"}, {"n": "122", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "법인카드"}, {"n": "11", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "13", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "15", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "19", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "33", "c": "link", "p": "global_nav", "e": 1, "t": "혜택", "u": "/personal/main/UHPPCO0404M4.jsp"}]}, {"path": "/personal/main/UHPPCO0101M0.jsp", "title": "삼성카드", "artifact": "p002_www_samsungcard_com_personal_main_UHPPCO0101M0_jsp", "cands": [{"n": "22", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "96", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "99", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/personal/registration/UHPPMM0210M0.jsp"}, {"n": "84", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "모니모페이"}, {"n": "88", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "금융인증서"}, {"n": "90", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "공동인증서"}, {"n": "120", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "개인카드"}, {"n": "122", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "법인카드"}, {"n": "11", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "13", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "15", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "19", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "33", "c": "link", "p": "global_nav", "e": 1, "t": "혜택", "u": "/personal/main/UHPPCO0404M4.jsp"}]}, {"path": "/personal/services/rglr-stlm/UHPPPS2001M0.jsp", "title": "정기결제 | 삼성카드", "artifact": "p011_www_samsungcard_com_personal_services_rglr_stlm_UHPPPS2001M0_jsp", "cands": [{"n": "22", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "204", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "패밀리사이트"}, {"n": "109", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "카드이동서비스 바로가기"}, {"n": "108", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "정기결제 둘러보기"}, {"n": "123", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "아파트 관리비"}, {"n": "125", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "디지털콘텐츠/멤버십"}, {"n": "127", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "간편결제"}, {"n": "11", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "13", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "15", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "19", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "107", "c": "button", "p": "auth_entry", "i": "high", "t": "생활요금 한번에 가입하기"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high"}]}, {"path": "/personal/card/cardfinder/UHPPCA0102M0.jsp", "title": "카드상세_카드안내_삼성카드", "artifact": "p023_www_samsungcard_com_personal_card_cardfinder_UHPPCA0102M0_jsp", "cands": [{"n": "65", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 보기"}, {"n": "75", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 보기"}, {"n": "85", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 보기"}, {"n": "31", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "전가맹점 할인"}, {"n": "33", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "할인점·주유·온라인쇼핑몰 할인"}, {"n": "35", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4대보험·전기·인터넷·손해보험 할인"}, {"n": "37", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4대보험 할인"}, {"n": "39", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "BIZ 우대서비스"}, {"n": "177", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사업자정보확인"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "통신중개판매상품 이메일"}, {"n": "228", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "챗봇 실행하기"}, {"n": "229", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "챗봇 24시간 동안 닫기"}, {"n": "93", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "부가서비스 변경 가능 사유"}, {"n": "148", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오톡"}, {"n": "123", "c": "button", "p": "primary_cta", "i": "high"}]}, {"path": "/personal/main/UHPPCO0404M4.jsp", "title": "삼성카드", "artifact": "p010_www_samsungcard_com_personal_main_UHPPCO0404M4_jsp", "cands": [{"n": "20", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "22", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "140", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "패밀리사이트"}, {"n": "9", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "11", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "13", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "15", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "17", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "31", "c": "link", "p": "global_nav", "e": 1, "t": "혜택", "u": "/personal/main/UHPPCO0404M4.jsp"}, {"n": "37", "c": "link", "p": "global_nav", "e": 1, "t": "정기결제", "u": "/personal/services/rglr-stlm/UHPPPS2001M0.jsp"}, {"n": "29", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "41", "c": "button", "p": "global_nav", "i": "high"}, {"n": "44", "c": "button", "p": "global_nav", "i": "high"}, {"n": "204", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "206", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/personal/certification/registration/UHPPCC0301M0.jsp", "title": "공인인증 등록/삭제 - 삼성카드", "artifact": "p026_www_samsungcard_com_personal_certification_registration_UHPPCC0301M0_j", "cands": [{"n": "22", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "140", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "패밀리사이트"}, {"n": "11", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "13", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "15", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "17", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "19", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "252", "c": "link", "p": "detail_link", "e": 1, "t": "변경하기", "u": "/personal/certification/security-program/UHPPCC0321M1.jsp"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high"}, {"n": "34", "c": "button", "p": "global_nav", "i": "high"}, {"n": "48", "c": "form", "p": "form_submit", "i": "high"}, {"n": "209", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "60", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/home/finance/primeloan/PGHPPCCFinancePrimeloanInfoPrimeloan001", "title": "신용대출 안내_금융_삼성카드", "artifact": "p022_www_samsungcard_com_home_finance_primeloan_PGHPPCCFinancePrimeloanInfo", "cands": [{"n": "149", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사업자정보확인"}, {"n": "161", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "통신중개판매상품 이메일"}, {"n": "200", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "챗봇 실행하기"}, {"n": "201", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "챗봇 24시간 동안 닫기"}, {"n": "51", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "휴대폰 인증을 통한 소액 신청 이용안내"}, {"n": "54", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "간편인증을 통한 소득조회 및 이용안내"}, {"n": "57", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "금리인하요구권 안내"}, {"n": "60", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "대출계약철회 안내"}, {"n": "65", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "꼭 확인하세요!"}, {"n": "120", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오톡"}, {"n": "97", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "42", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "195", "c": "button", "p": "carousel_prev", "i": "high"}, {"n": "197", "c": "button", "p": "carousel_next", "i": "high"}, {"n": "48", "c": "tab", "p": "accordion_toggle", "i": "medium"}]}, {"path": "/personal/login/UHPPCO0301M0.jsp", "title": "보안프로그램 안내 - 삼성카드", "artifact": "p008_www_samsungcard_com_personal_login_UHPPCO0301M0_jsp", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "179", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "패밀리사이트"}, {"n": "14", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "18", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "20", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "22", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "34", "c": "button", "p": "global_nav", "i": "high"}, {"n": "37", "c": "button", "p": "global_nav", "i": "high"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "92", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "101", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "243", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "245", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/home/finance/index/PGHPPCCFinanceIndexViewLoanHistory001", "title": "보안프로그램 안내 - 삼성카드", "artifact": "p012_www_samsungcard_com_home_finance_index_PGHPPCCFinanceIndexViewLoanHist", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/personal/login/UHPPCO0301M0.jsp"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "//www.samsungcard.com/personal/registration/UHPPMM0210M0.jsp"}, {"n": "179", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "패밀리사이트"}, {"n": "14", "c": "link", "p": "global_nav", "e": 1, "t": "개인사업자", "u": "/sme/main/USMECO0101M0.jsp"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "법인", "u": "/corporation/main/UHPCCO0101M0.jsp"}, {"n": "18", "c": "link", "p": "global_nav", "e": 1, "t": "가맹점", "u": "/merchant/main/UHPMCO0101M0.jsp"}, {"n": "20", "c": "link", "p": "global_nav", "e": 1, "t": "금융소비자보호", "u": "/personal/customer-service/guide/UHPPCC0381M0.jsp"}, {"n": "22", "c": "link", "p": "global_nav", "e": 1, "t": "상품공시실", "u": "/company/IR/announce/product/UHPPCI0141M0.jsp"}, {"n": "34", "c": "button", "p": "global_nav", "i": "high"}, {"n": "37", "c": "button", "p": "global_nav", "i": "high"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "92", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "101", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "243", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "245", "c": "button", "p": "secondary_cta", "i": "high"}]}]}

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
Generate a QA suite for site 'samsungcard' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

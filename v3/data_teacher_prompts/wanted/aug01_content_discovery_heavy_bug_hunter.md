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
{"site": {"name": "원티드 - 일하는 사람들의 모든 가능성", "rootHost": "www.wanted.co.kr", "analyzedPageCount": 158, "briefedPageCount": 158}, "pageGroups": [{"group": "misc", "count": 157, "examples": ["/events", "/wdlist", "/salary"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/events", "/", "/wdlist"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/events/series_139", "/events/2026_salary_report", "/events/article_260407"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/gigs/experts", "/events/series_139", "/events/con-workrecipe-bolttech"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc"], "representativePaths": ["/gigs/experts", "/privacy", "/company/{id}"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/events", "/wdlist", "/tags/ai-tags"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/privacy", "/gigs", "/gigs/premium"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/privacy", "/gigs/projects/add", "/gigs/projects"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/salary", "/gigs/projects/add", "/gigs/experts/add"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/events/wanted_laas_welcome", "/events/wanted_ats_welcome", "/events/wanted_saas_welcome"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/gigs/projects", "/gigs/premium"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/gigs/premium"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/career_connect"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["modals", "dropdowns", "carousels"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["modals", "primary-cta", "search", "carousels", "footer-navigation"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "slide_index_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "detail-entry", "external-links", "dropdowns", "support-entry"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["modals", "dropdowns", "carousels"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["modals", "primary-cta", "search", "carousels", "footer-navigation"]}}

[ANALYSIS-SUMMARY]
{"host": "www.wanted.co.kr", "n_total_pages": 158, "n_kept_pages": 15, "pages": [{"path": "/company/4315", "title": "위버스컴퍼니(WEVERSE COMPANY) 기업정보 - 채용 20건, 평균연봉 6,032만원, 인원 432명", "artifact": "p038_www_wanted_co_kr_company_4315", "cands": [{"n": "475", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "502", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "524", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "106", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "응답률 평균 이상"}, {"n": "176", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "복지포인트"}, {"n": "177", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자기계발지원"}, {"n": "178", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보너스"}, {"n": "179", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장비지원"}, {"n": "180", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "식대지원"}, {"n": "181", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "182", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "어린이돌봄"}, {"n": "183", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의료비지원"}, {"n": "184", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "무제한연차"}, {"n": "185", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "휴가비"}, {"n": "186", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "주차지원"}]}, {"path": "/privacy", "title": "NEW! 개인정보 처리방침 (2026.04.14 본) – 원티드 고객센터", "artifact": "p015_www_wanted_co_kr_privacy", "cands": [{"n": "117", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "1178", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "다른 문의 등록하기 >", "u": "https://help.wanted.co.kr/hc/ko/requests/new"}, {"n": "39", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "40", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "17", "c": "link", "p": "external_link", "e": 1, "t": "개인회원 AI봇", "u": "http://wntd.co/laas/73531e2f"}, {"n": "20", "c": "link", "p": "external_link", "e": 1, "t": "기업회원 AI봇", "u": "http://wntd.co/laas/5fd5442b"}, {"n": "23", "c": "link", "p": "external_link", "e": 1, "t": "문의하기", "u": "https://help.wanted.co.kr/hc/ko/requests/new"}, {"n": "26", "c": "link", "p": "external_link", "e": 1, "t": "건의사항", "u": "https://forms.gle/BzChcYRHveGG5cVC7"}, {"n": "33", "c": "link", "p": "external_link", "e": 1, "t": "원티드 고객센터", "u": "https://help.wanted.co.kr/hc/ko"}, {"n": "35", "c": "link", "p": "external_link", "e": 1, "t": "개인정보처리방침", "u": "https://help.wanted.co.kr/hc/ko/categories/360002653771-%EA%"}, {"n": "37", "c": "link", "p": "external_link", "e": 1, "t": "개인정보 처리방침", "u": "https://help.wanted.co.kr/hc/ko/sections/360007214531-%EA%B0"}, {"n": "670", "c": "link", "p": "external_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.ncloud.com/policy/infou/infou"}, {"n": "675", "c": "link", "p": "external_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.nicepay.co.kr/cs/terms/private.do"}, {"n": "680", "c": "link", "p": "external_link", "e": 1, "t": "개인정보처리방침", "u": "https://privacy.portone.io/"}, {"n": "685", "c": "link", "p": "external_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.koryo.co.kr/2020/ko/policy/policy.php"}]}, {"path": "/company/88", "title": "센드버드코리아 기업정보 - 채용 2건, 평균연봉 6,032만원, 인원 127명, 업력 14년, 서울 강남구 ", "artifact": "p095_www_wanted_co_kr_company_88", "cands": [{"n": "439", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "466", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "488", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "106", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "응답률 평균 이상"}, {"n": "146", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "커피·스낵바"}, {"n": "147", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "복지포인트"}, {"n": "148", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "149", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "단체보험"}, {"n": "150", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "연봉상위2~5%"}, {"n": "151", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "51~300명"}, {"n": "152", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "일·가정 양립"}, {"n": "153", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "스톡옵션"}, {"n": "154", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "설립10년이상"}, {"n": "155", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장비지원"}, {"n": "156", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "누적투자100억이상"}]}, {"path": "/company/5290", "title": "크라우드웍스 기업정보 - 채용 10건, 평균연봉 4,525만원, 인원 119명, 업력 9년, 서울 강남구 |", "artifact": "p036_www_wanted_co_kr_company_5290", "cands": [{"n": "469", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "496", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "518", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "174", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "유망산업"}, {"n": "175", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장비지원"}, {"n": "176", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "커피·스낵바"}, {"n": "177", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "연봉상위11~20%"}, {"n": "178", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "51~300명"}, {"n": "179", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "설립4~9년"}, {"n": "180", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자유로운휴가"}, {"n": "181", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "편의시설"}, {"n": "182", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "의료비지원"}, {"n": "183", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "184", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인원 급성장"}, {"n": "185", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보너스"}]}, {"path": "/gigs/projects", "title": "프로젝트 찾기 | 원티드긱스", "artifact": "p032_www_wanted_co_kr_gigs_projects", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "74", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "611", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "613", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "615", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "147", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [서울역] 멤버십 서비스 운영 PM  - 운영, 이벤트 기획", "u": "/gigs/projects/14091"}, {"n": "195", "c": "link", "p": "detail_link", "e": 1, "t": "[원격/상주] [광진구] 초기 매출을 만드는 B2B SaaS 서비스 기획", "u": "/gigs/projects/14088"}, {"n": "220", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [창원/거제] LLM기반 Agent 시스템 구축  - JavaS", "u": "/gigs/projects/14084"}, {"n": "242", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [여의도] 미래에셋증권 IVR (콜센터 음성 시스템) 프로젝트 ", "u": "/gigs/projects/14082"}, {"n": "265", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [강남역/12개월] RPA솔루션 및 RPA 기반 서비스 개발 및", "u": "/gigs/projects/14081"}, {"n": "286", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [신사][IOS] 화상상담 플랫폼 운영 및 신규 구축 - Swi", "u": "/gigs/projects/14080"}, {"n": "309", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [신사][안드로이드] 화상상담 플랫폼 운영 및 신규 구축 - K", "u": "/gigs/projects/14079"}, {"n": "332", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [신사][백엔드] 화상상담 플랫폼 운영 및 신규 구축 - Jav", "u": "/gigs/projects/14078"}, {"n": "356", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [신사][프론트] 화상상담 플랫폼 운영 및 신규 구축 - Rea", "u": "/gigs/projects/14077"}, {"n": "380", "c": "link", "p": "detail_link", "e": 1, "t": "[상주] [시청] OO카드 앱 구축 (디자이너) - Sketch", "u": "/gigs/projects/14075"}]}, {"path": "/company/179", "title": "버킷플레이스(오늘의집) 기업정보 - 채용 6건, 평균연봉 6,032만원, 인원 734명, 업력 12년, 서울", "artifact": "p119_www_wanted_co_kr_company_179", "cands": [{"n": "543", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "570", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "592", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "248", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "편의시설"}, {"n": "249", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "250", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보너스"}, {"n": "251", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "식대지원"}, {"n": "252", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "단체보험"}, {"n": "253", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "301~1,000명"}, {"n": "254", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "스톡옵션"}, {"n": "255", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "설립10년이상"}, {"n": "256", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "어린이돌봄"}, {"n": "257", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "연봉상위2~5%"}, {"n": "258", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인원성장"}, {"n": "259", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이커머스산업"}]}, {"path": "/company/99", "title": "버즈빌(buzzvil) 기업정보 - 채용 12건, 평균연봉 5,745만원, 인원 113명, 업력 13년, 서", "artifact": "p182_www_wanted_co_kr_company_99", "cands": [{"n": "545", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "572", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "594", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "106", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "응답률 평균 이상"}, {"n": "249", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "편의시설"}, {"n": "250", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자기계발지원"}, {"n": "251", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "252", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "식대지원"}, {"n": "253", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사내동호회"}, {"n": "254", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "커피·스낵바"}, {"n": "255", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "51~300명"}, {"n": "256", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "설립10년이상"}, {"n": "257", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "원티드 픽"}, {"n": "258", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "장비지원"}, {"n": "259", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "연봉상위6~10%"}]}, {"path": "/company/137", "title": "여기어때컴퍼니 기업정보 - 채용 13건, 평균연봉 6,032만원, 인원 618명, 업력 11년, 서울 강남구", "artifact": "p186_www_wanted_co_kr_company_137", "cands": [{"n": "555", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "582", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "604", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "115", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "응답률 평균 이상"}, {"n": "258", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사내동호회"}, {"n": "259", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "휴가비"}, {"n": "260", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "식대지원"}, {"n": "261", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "커피·스낵바"}, {"n": "262", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "263", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "편의시설"}, {"n": "264", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "수평적조직"}, {"n": "265", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "301~1,000명"}, {"n": "266", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "설립4~9년"}, {"n": "267", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "스톡옵션"}, {"n": "268", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "육아휴직"}]}, {"path": "/company/{id}", "title": "모티프드라이브 기업정보 - 채용 7건, 평균연봉 5,594만원, 인원 9명, 업력 2년, 서울 강남구 | 원", "artifact": "p011_www_wanted_co_kr_company__id_", "cands": [{"n": "461", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "488", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "510", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "173", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "스톡옵션"}, {"n": "174", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "건강검진지원"}, {"n": "175", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "커피·스낵바"}, {"n": "176", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "적극 채용 중"}, {"n": "177", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "자기계발지원"}, {"n": "178", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "식대지원"}, {"n": "179", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "AI 선도 기업"}, {"n": "241", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "금감원"}, {"n": "244", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "국민연금"}, {"n": "294", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "국민연금"}, {"n": "496", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "고용보험"}, {"n": "499", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "국민연금"}]}, {"path": "/events/series_0331", "title": "Editor page | 정은혜 | 원티드", "artifact": "p159_www_wanted_co_kr_events_series_0331", "cands": [{"n": "91", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "더 많은 아티클 보기"}, {"n": "112", "c": "link", "p": "detail_link", "e": 1, "t": "AI시대, 비즈니스 크리에이티브가 중요해져", "u": "https://www.wanted.co.kr/events/article_241025"}, {"n": "113", "c": "link", "p": "detail_link", "e": 1, "t": "인사는 끊임없이 균형을 찾는 과정", "u": "https://www.wanted.co.kr/events/article_240605"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "대기업 조직개발 담당자가 깨달은 성장방정식", "u": "https://www.wanted.co.kr/events/article_240527"}, {"n": "115", "c": "link", "p": "detail_link", "e": 1, "t": "스타트업에서 HR 팀장으로 일한다는 건!", "u": "https://www.wanted.co.kr/events/article_240522"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "퇴사 후 나는 내 시간의 진정한 주인이 되었다", "u": "https://www.wanted.co.kr/events/article_240520"}, {"n": "118", "c": "link", "p": "detail_link", "e": 1, "t": "마케팅 잘하려면? 일단 일을 잘해야 합니다", "u": "https://www.wanted.co.kr/events/article_23_12_05"}, {"n": "120", "c": "link", "p": "detail_link", "e": 1, "t": "고객의 성장이 곧 우리의 성장", "u": "https://www.wanted.co.kr/events/ARTICLE_23_11_15"}, {"n": "122", "c": "link", "p": "detail_link", "e": 1, "t": "오늘도 우리는 HRBP로 일합니다", "u": "https://www.wanted.co.kr/events/article_23_11_01"}, {"n": "123", "c": "link", "p": "detail_link", "e": 1, "t": "LG전자 개발자에서 메타 TPM으로", "u": "https://www.wanted.co.kr/events/article_23_10_10"}, {"n": "124", "c": "link", "p": "detail_link", "e": 1, "t": "맹그로브가 만들어 가는 느슨한 연결", "u": "https://www.wanted.co.kr/events/article_23_08_17"}, {"n": "125", "c": "link", "p": "detail_link", "e": 1, "t": "리더로 성장하는 PO가 그리는 커리어 맵", "u": "https://www.wanted.co.kr/events/article_23_06_16"}, {"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "PO, 실패를 두려워하지 말아야 해", "u": "https://www.wanted.co.kr/events/article_23_06_14"}, {"n": "72", "c": "login", "p": "auth_entry", "i": "high", "t": "회원가입/로그인"}, {"n": "129", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/company-list", "title": "", "artifact": "p040_www_wanted_co_kr_company_list", "cands": [{"n": "125", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "<이전"}, {"n": "127", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "1"}, {"n": "128", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "2"}, {"n": "129", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "3"}, {"n": "130", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "4"}, {"n": "131", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "5"}, {"n": "132", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "6"}, {"n": "133", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "7"}, {"n": "134", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "8"}, {"n": "135", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "9"}, {"n": "136", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "10"}, {"n": "137", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "다음>"}, {"n": "72", "c": "login", "p": "auth_entry", "i": "high", "t": "회원가입/로그인"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/gigs/premium", "title": "검증된 프리랜서 찾고 있다면 | 원티드긱스 우수 프리랜서관", "artifact": "p031_www_wanted_co_kr_gigs_premium", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "95", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "958", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "960", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "962", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "964", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "966", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "974", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "56"}, {"n": "526", "c": "link", "p": "external_link", "e": 1, "t": "https://dong-yeop.vercel.app", "u": "https://dong-yeop.vercel.app"}, {"n": "527", "c": "link", "p": "external_link", "e": 1, "t": "https://github.com/im-dulli", "u": "https://github.com/im-dulli"}, {"n": "147", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인해주세요 :)"}, {"n": "189", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인해주세요 :)"}, {"n": "232", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인해주세요 :)"}, {"n": "275", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인해주세요 :)"}, {"n": "319", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인해주세요 :)"}]}, {"path": "/company/data-sources", "title": "원티드 - 일하는 사람들의 모든 가능성", "artifact": "p039_www_wanted_co_kr_company_data_sources", "cands": [{"n": "234", "c": "link", "p": "external_link", "e": 1, "t": "“공공데이터의 제공 및 이용활성화에 관한 법률”", "u": "https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EA%B3%B5%EA%B3%B5%"}, {"n": "236", "c": "link", "p": "external_link", "e": 1, "t": "“전자상거래 등에서의 소비자보호에 관한 법률”", "u": "https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EC%A0%84%EC%9E%90%"}, {"n": "238", "c": "link", "p": "external_link", "e": 1, "t": "“자본시장과 금융투자업에 관한 법률”", "u": "https://www.law.go.kr/%EB%B2%95%EB%A0%B9/%EC%9E%90%EB%B3%B8%"}, {"n": "239", "c": "link", "p": "external_link", "e": 1, "t": "”증권의 발행 및 공시 등에 관한 규정”", "u": "https://www.law.go.kr/%ED%96%89%EC%A0%95%EA%B7%9C%EC%B9%99/%"}, {"n": "262", "c": "link", "p": "external_link", "e": 1, "t": "구글폼", "u": "https://forms.gle/n6BN2DKd8JDesn8E6"}, {"n": "274", "c": "link", "p": "external_link", "e": 1, "t": "비즈센터", "u": "https://biz.wanted.co.kr/information"}, {"n": "275", "c": "link", "p": "external_link", "e": 1, "t": "구글폼", "u": "https://forms.gle/n6BN2DKd8JDesn8E6"}, {"n": "72", "c": "login", "p": "auth_entry", "i": "high", "t": "회원가입/로그인"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high"}, {"n": "5", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/events/recajp_report", "title": "Recruiting Carnival JAPAN 현장 리포트 | 원티드", "artifact": "p062_www_wanted_co_kr_events_recajp_report", "cands": [{"n": "98", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "참가신청"}, {"n": "81", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1. 일본 취업의 높은 장벽과 포기할 수 없는 꿈"}, {"n": "82", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2. 우리가 \"현장 대면\"에 고집하는 이유"}, {"n": "83", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3. 실제 성과 : 5명이 일본행 티켓을 획득"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4. LAPRAS가 제공하는 맞춤형 밀착 지원"}, {"n": "85", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "5. 다음은 3/16 개최! 당신의 도전을 기다리고 있습니다!"}, {"n": "72", "c": "login", "p": "auth_entry", "i": "high", "t": "회원가입/로그인"}, {"n": "167", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "172", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "108", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "111", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "237", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/events/CAREER_EXCHANGEIII_REPORT", "title": "[현장 리포트] 원티드가 ‘글로벌 커리어 컨퍼런스’를 연 진짜 이유 | 원티드", "artifact": "p021_www_wanted_co_kr_events_CAREER_EXCHANGEIII_REPORT", "cands": [{"n": "97", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "글로벌 멤버십 신청"}, {"n": "81", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1. 채용 시장의 지각 변동: 이제 핵심은 ‘Bilingual’"}, {"n": "82", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2. 글로벌 커리어, 대체 어디서부터 어떻게 준비해야 할까?"}, {"n": "83", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3. 원티드가 준비한 강연·네트워킹·채용 3종 세트"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "4. 원티드의 넥스트 스텝: 압도적 No.1 바이링구얼 플랫폼으로의 성장"}, {"n": "72", "c": "login", "p": "auth_entry", "i": "high", "t": "회원가입/로그인"}, {"n": "168", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "173", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "107", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "110", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "239", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "244", "c": "button", "p": "secondary_cta", "i": "high"}]}]}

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
Generate a QA suite for site 'wanted' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

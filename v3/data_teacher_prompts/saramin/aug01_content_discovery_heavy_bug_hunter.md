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
{"site": {"name": "나에게 딱 맞는 커리어만 매치, 사람인! | 취업, 채용, 커리어 매칭 플랫폼", "rootHost": "www.saramin.co.kr", "analyzedPageCount": 37, "briefedPageCount": 37}, "pageGroups": [{"group": "misc", "count": 28, "examples": ["/zf_user/promotion/young-senior", "/zf_user", "/zf_user/jobs/list/job-category"]}, {"group": "support", "count": 7, "examples": ["/zf_user/helpdesk/idpw-find", "/zf_user/help/terms-of-service", "/zf_user/help/terms-of-service/location-based"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "service", "count": 1, "examples": ["/zf_user/service/bulk-sale/intro"]}], "functionalPatterns": [{"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "support", "home", "service"], "representativePaths": ["/zf_user/promotion/young-senior", "/zf_user/helpdesk/idpw-find", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "support", "service", "home"], "representativePaths": ["/zf_user/promotion/young-senior", "/zf_user/helpdesk/idpw-find", "/zf_user/service/bulk-sale/intro"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/zf_user/promotion/young-senior", "/zf_user/helpdesk/idpw-find", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "support", "service"], "representativePaths": ["/zf_user/promotion/young-senior", "/zf_user/helpdesk/idpw-find", "/zf_user/service/bulk-sale/intro"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "support", "service"], "representativePaths": ["/zf_user/promotion/young-senior", "/zf_user/helpdesk/idpw-find", "/zf_user/service/bulk-sale/intro"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/zf_user", "/", "/zf_user/help/privacy"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/zf_user", "/zf_user/help", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "service", "home"], "representativePaths": ["/zf_user", "/zf_user/service/bulk-sale/intro", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/zf_user/salaries/1000/starting-list", "/zf_user/help/terms-of-service", "/zf_user/help/terms-of-service/location-based"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/zf_user/member/ai-cover-letter", "/zf_user/member/my-siat/promotion", "/zf_user/member/ai-interview"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/zf_user/jobs/public/home"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions", "dropdowns", "carousels"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "carousels"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry", "global-navigation"], "regression": ["global-navigation", "support-entry", "external-links", "tabs-and-accordions", "dropdowns"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["tabs-and-accordions", "dropdowns", "carousels"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "carousels"]}}

[ANALYSIS-SUMMARY]
{"host": "www.saramin.co.kr", "n_total_pages": 37, "n_kept_pages": 15, "pages": [{"path": "/zf_user/jobs/list/job-category", "title": "직업별 채용정보 - 사람인", "artifact": "p008_www_saramin_co_kr_zf_user_jobs_list_job_category", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "102", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "경력 선택"}, {"n": "104", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "학력 선택"}, {"n": "130", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "기획·전략"}, {"n": "131", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마케팅·홍보·조사"}, {"n": "132", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "회계·세무·재무"}, {"n": "133", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인사·노무·HRD"}, {"n": "134", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "총무·법무·사무"}, {"n": "135", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT개발·데이터"}, {"n": "136", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "디자인"}, {"n": "137", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "영업·판매·무역"}, {"n": "138", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "고객상담·TM"}, {"n": "139", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구매·자재·물류"}]}, {"path": "/zf_user/jobs/hot100", "title": "전체 신입 채용정보 | 인기공고 HOT100 - 사람인", "artifact": "p010_www_saramin_co_kr_zf_user_jobs_hot100", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "113", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "직업전체"}, {"n": "114", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "기획·전략"}, {"n": "115", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마케팅·홍보·조사"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "회계·세무·재무"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인사·노무·HRD"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "총무·법무·사무"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT개발·데이터"}, {"n": "120", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "디자인"}, {"n": "121", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "영업·판매·무역"}, {"n": "122", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "고객상담·TM"}, {"n": "123", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구매·자재·물류"}, {"n": "124", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상품기획·MD"}]}, {"path": "/zf_user/service/bulk-sale/intro", "title": "사람인", "artifact": "p026_www_saramin_co_kr_zf_user_service_bulk_sale_intro", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "53", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "도입 문의하기", "u": "https://billing.saramin.co.kr/products/inquiry"}, {"n": "54", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "FAQ 바로가기", "u": "https://cyber-scarf-8fd.notion.site/FAQ-2c01d7eb9f2d80c8a2dd"}, {"n": "136", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "도입 문의하기", "u": "https://billing.saramin.co.kr/products/inquiry"}, {"n": "137", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "FAQ 바로가기", "u": "https://cyber-scarf-8fd.notion.site/FAQ-2c01d7eb9f2d80c8a2dd"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "14", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "판매"}, {"n": "16", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "광고"}]}, {"path": "/zf_user/memcom/talent-pool/main/search", "title": "인재풀 - 사람인", "artifact": "p005_www_saramin_co_kr_zf_user_memcom_talent_pool_main_search", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "14", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "판매"}, {"n": "16", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "광고"}, {"n": "162", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "164", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "150", "c": "link", "p": "section_nav", "e": 1, "t": "회사소개", "u": "//www.saraminhr.co.kr/"}, {"n": "154", "c": "link", "p": "section_nav", "e": 1, "t": "회원약관", "u": "/zf_user/help/terms-of-service"}]}, {"path": "/zf_user/memcom/talent-pool/main/tutorial", "title": "인재풀 - 사람인", "artifact": "p022_www_saramin_co_kr_zf_user_memcom_talent_pool_main_tutorial", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "14", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "판매"}, {"n": "16", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "광고"}, {"n": "162", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "164", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "150", "c": "link", "p": "section_nav", "e": 1, "t": "회사소개", "u": "//www.saraminhr.co.kr/"}, {"n": "154", "c": "link", "p": "section_nav", "e": 1, "t": "회원약관", "u": "/zf_user/help/terms-of-service"}]}, {"path": "/zf_user/memcom/talent-pool/main/candidate-manage", "title": "인재풀 - 사람인", "artifact": "p023_www_saramin_co_kr_zf_user_memcom_talent_pool_main_candidate_manage", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "14", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "판매"}, {"n": "16", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "광고"}, {"n": "164", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "166", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "152", "c": "link", "p": "section_nav", "e": 1, "t": "회사소개", "u": "//www.saraminhr.co.kr/"}, {"n": "156", "c": "link", "p": "section_nav", "e": 1, "t": "회원약관", "u": "/zf_user/help/terms-of-service"}]}, {"path": "/zf_user/salaries/1000/starting-list", "title": "사람인 대졸초임 대기업 초봉이 무료! - 사람인", "artifact": "p019_www_saramin_co_kr_zf_user_salaries_1000_starting_list", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "875", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "연봉정보 FAQ", "u": "/zf_user/salaries/total-salary/faq"}, {"n": "876", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "연봉정보 수정 및 문의"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "만원 ~"}, {"n": "191", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "~ 억 이상"}, {"n": "866", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "다음", "u": "/zf_user/salaries/1000/starting-list"}, {"n": "5", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "204", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색하기"}, {"n": "75", "c": "link", "p": "detail_link", "e": 1, "t": "전체", "u": "/zf_user/salaries/total-salary/list"}, {"n": "77", "c": "link", "p": "detail_link", "e": 1, "t": "기업형태별", "u": "/zf_user/salaries/company/enterprise-list"}, {"n": "79", "c": "link", "p": "detail_link", "e": 1, "t": "산업(업종)별", "u": "/zf_user/salaries/industry/service-list"}, {"n": "81", "c": "link", "p": "detail_link", "e": 1, "t": "대졸초임", "u": "/zf_user/salaries/1000/starting-list"}, {"n": "85", "c": "link", "p": "detail_link", "e": 1, "t": "1000대기업", "u": "/zf_user/salaries/1000/starting-list"}]}, {"path": "/zf_user/member/ai-cover-letter", "title": "AI 자소서 코칭 - 사람인", "artifact": "p035_www_saramin_co_kr_zf_user_member_ai_cover_letter", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "304", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "AI 자소서 코칭받기", "u": "https://cover-letter.saramin.co.kr"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "225", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "문장다듬기"}, {"n": "227", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "글자수 늘리기/줄이기"}, {"n": "229", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "소제목 만들기"}, {"n": "231", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "외국어 번역"}, {"n": "233", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "맞춤법 검사"}, {"n": "235", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "표절 유사도 검사"}, {"n": "255", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구매하기", "u": "/zf_user/store/product"}, {"n": "264", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구매하기", "u": "/zf_user/store/product"}, {"n": "272", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구매하기", "u": "/zf_user/store/product"}, {"n": "353", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구매하기", "u": "/zf_user/store/product"}, {"n": "376", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "사업자정보확인"}]}, {"path": "/zf_user/store/product", "title": "[사람인 공식] 취업준비 필수 인적성 검사 | 서류 작성 코칭 | 사람인스토어 - 사람인", "artifact": "p033_www_saramin_co_kr_zf_user_store_product", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "108", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "516개 리뷰"}, {"n": "161", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "문의하기"}, {"n": "167", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "상품정보"}, {"n": "169", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "판매자 정보"}, {"n": "171", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "리뷰(516)"}, {"n": "173", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "FAQ"}, {"n": "232", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "문의하기"}, {"n": "255", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "리뷰작성"}, {"n": "318", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "별점순"}, {"n": "320", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "최신순"}, {"n": "599", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "2"}, {"n": "600", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "3"}]}, {"path": "/zf_user/messenger", "title": "사람인", "artifact": "p024_www_saramin_co_kr_zf_user_messenger", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "66", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "70", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "120", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "122", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "6", "c": "link", "p": "external_link", "e": 1, "t": "비즈니스 홈", "u": "https://business.saramin.co.kr"}, {"n": "23", "c": "link", "p": "external_link", "e": 1, "t": "홈", "u": "https://hiring.saramin.co.kr"}]}, {"path": "/zf_user/memcom/video-interview", "title": "사람인", "artifact": "p025_www_saramin_co_kr_zf_user_memcom_video_interview", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "66", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "70", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "120", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "122", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "6", "c": "link", "p": "external_link", "e": 1, "t": "비즈니스 홈", "u": "https://business.saramin.co.kr"}, {"n": "23", "c": "link", "p": "external_link", "e": 1, "t": "홈", "u": "https://hiring.saramin.co.kr"}]}, {"path": "/zf_user/memcom/sms/sms-service-history-detail", "title": "사람인", "artifact": "p027_www_saramin_co_kr_zf_user_memcom_sms_sms_service_history_detail", "cands": [{"n": "42", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.saramin.co.kr/zf_user/auth"}, {"n": "44", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.saramin.co.kr/zf_user/member/registration/join"}, {"n": "66", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "70", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "25", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고"}, {"n": "28", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "인재풀"}, {"n": "31", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "후보자"}, {"n": "39", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "공고등록"}, {"n": "8", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 사이트"}, {"n": "10", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 지원도구"}, {"n": "12", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "채용 상담"}, {"n": "120", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "122", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "6", "c": "link", "p": "external_link", "e": 1, "t": "비즈니스 홈", "u": "https://business.saramin.co.kr"}, {"n": "23", "c": "link", "p": "external_link", "e": 1, "t": "홈", "u": "https://hiring.saramin.co.kr"}]}, {"path": "/zf_user/jobs/public/list", "title": "실시간 공고 - 사람인", "artifact": "p017_www_saramin_co_kr_zf_user_jobs_public_list", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "5", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "157", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "나의 검색 / 메일관리"}, {"n": "569", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "합격률 높은 공고"}, {"n": "571", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "취업축하금"}, {"n": "573", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "증권시장"}, {"n": "826", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "취업축하금"}, {"n": "830", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "장기근속자"}, {"n": "834", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "점심지원"}, {"n": "838", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "스타트업"}, {"n": "842", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "워라밸"}, {"n": "850", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "육아휴직"}, {"n": "854", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "패밀리데이"}]}, {"path": "/zf_user/help/privacy", "title": "사람인 고객센터 | 개인 정보 처리방침 - 사람인", "artifact": "p029_www_saramin_co_kr_zf_user_help_privacy", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "1438", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "이전 개인정보 처리방침 보기", "u": "/zf_user/help/privacy"}, {"n": "5", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "229", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "개인회원이 이력서 작성 시 추가 작성한 항목"}, {"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보 처리방침", "u": "/zf_user/help/privacy"}, {"n": "945", "c": "link", "p": "detail_link", "e": 1, "t": "[사람인]", "u": "https://www.saramin.co.kr/zf_user/persons/apply-status-list"}, {"n": "962", "c": "link", "p": "detail_link", "e": 1, "t": "입사지원기업", "u": "https://www.saramin.co.kr/zf_user/persons/apply-status-list"}, {"n": "975", "c": "link", "p": "detail_link", "e": 1, "t": "메시지 서비스 사용 회원", "u": "https://www.saramin.co.kr/zf_user/messenger"}, {"n": "1483", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "1485", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "946", "c": "link", "p": "external_link", "e": 1, "t": "[점핏]", "u": "https://jumpit.saramin.co.kr/applications-status/applied"}, {"n": "947", "c": "link", "p": "external_link", "e": 1, "t": "[코메이트]", "u": "https://komate.saramin.co.kr/person/applyStatus"}, {"n": "948", "c": "link", "p": "external_link", "e": 1, "t": "[원더풀시니어]", "u": "https://senior.saramin.co.kr/my/history/recruitment"}]}, {"path": "/zf_user/help/terms-of-service", "title": "사람인 고객센터 | 사람인 회원약관 - 사람인", "artifact": "p028_www_saramin_co_kr_zf_user_help_terms_of_service", "cands": [{"n": "16", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/zf_user/auth"}, {"n": "17", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "/zf_user/member/registration/join"}, {"n": "19", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "기업서비스"}, {"n": "94", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "기업회원 약관보기", "u": "/zf_user/help/terms-of-service/company"}, {"n": "406", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개인회원약관 개정이력 보기", "u": "/zf_user/help/terms-of-service/person-archives"}, {"n": "5", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "97", "c": "link", "p": "detail_link", "e": 1, "t": "개인회원 약관", "u": "/zf_user/help/terms-of-service/person"}, {"n": "99", "c": "link", "p": "detail_link", "e": 1, "t": "위치기반서비스 이용약관", "u": "/zf_user/help/terms-of-service/location-based"}, {"n": "101", "c": "link", "p": "detail_link", "e": 1, "t": "SMS발송서비스 이용약관", "u": "/zf_user/help/terms-of-service/send-sms"}, {"n": "451", "c": "link", "p": "support_entry", "e": 1, "t": "제휴문의", "u": "/zf_user/help/inquery/partnership-inquiry-write"}, {"n": "453", "c": "link", "p": "support_entry", "e": 1, "t": "고객센터", "u": "http://www.saramin.co.kr/zf_user/help"}, {"n": "439", "c": "link", "p": "section_nav", "e": 1, "t": "회사소개", "u": "//www.saraminhr.co.kr/"}, {"n": "443", "c": "link", "p": "section_nav", "e": 1, "t": "회원약관", "u": "/zf_user/help/terms-of-service"}, {"n": "445", "c": "link", "p": "section_nav", "e": 1, "t": "개인정보처리방침", "u": "/zf_user/help/privacy"}, {"n": "447", "c": "link", "p": "section_nav", "e": 1, "t": "위치기반서비스이용약관", "u": "/zf_user/help/terms-of-service/location-based"}]}]}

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
Generate a QA suite for site 'saramin' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

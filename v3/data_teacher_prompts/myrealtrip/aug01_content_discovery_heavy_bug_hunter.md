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
{"site": {"name": "진짜 나다운 여행 - 마이리얼트립", "rootHost": "www.myrealtrip.com", "analyzedPageCount": 88, "briefedPageCount": 88}, "pageGroups": [{"group": "misc", "count": 85, "examples": ["/main/unionstay", "/announcement", "/pkc"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "detail", "count": 1, "examples": ["/pkc/detail/{id}"]}, {"group": "about", "count": 1, "examples": ["/about/instantbooking"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home", "detail", "about"], "representativePaths": ["/main/unionstay", "/", "/pkc/detail/{id}"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home", "detail", "about"], "representativePaths": ["/main/unionstay", "/", "/pkc/detail/{id}"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc", "home", "about"], "representativePaths": ["/main/unionstay", "/", "/about/instantbooking"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "about"], "representativePaths": ["/announcement", "/about/instantbooking", "/best_price"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "detail", "about"], "representativePaths": ["/main/unionstay", "/pkc/detail/{id}", "/about/instantbooking"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "detail"], "representativePaths": ["/rentacar/products", "/pkc/detail/{id}", "/themes/842/offers"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/search", "/offers/{id}", "/experiences"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "about"], "representativePaths": ["/pkc", "/about/instantbooking", "/offers"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/contents/138"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/rentacar", "/rentacar/products"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/contents/153"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["detail"], "representativePaths": ["/pkc/detail/{id}"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "deferredDynamicPatterns": ["modals", "tabs-and-accordions", "carousels", "dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "footer-navigation", "modals", "primary-cta", "carousels", "dropdowns"]}, "assertionVocabulary": ["dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["global-navigation", "tabs-and-accordions", "expand-more", "external-links", "detail-entry"], "e2e": [], "deferredDynamic": ["modals", "tabs-and-accordions", "carousels", "dropdowns"], "authSensitive": [], "externalNavigation": ["external-links"], "contentDiscovery": ["expand-more", "detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["search", "footer-navigation", "modals", "primary-cta", "carousels"]}}

[ANALYSIS-SUMMARY]
{"host": "www.myrealtrip.com", "n_total_pages": 88, "n_kept_pages": 15, "pages": [{"path": "/main/experiences", "title": "마이리얼트립 투어·티켓", "artifact": "p005_www_myrealtrip_com_main_experiences", "cands": [{"n": "239", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "상하이"}, {"n": "240", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "홍콩"}, {"n": "241", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "마카오"}, {"n": "242", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "대만"}, {"n": "243", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "싱가포르"}, {"n": "244", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "베이징"}, {"n": "245", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "칭다오"}, {"n": "418", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "오사카"}, {"n": "419", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "도쿄"}, {"n": "420", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "후쿠오카"}, {"n": "421", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "삿포로"}, {"n": "422", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "오키나와"}, {"n": "423", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "나고야"}, {"n": "605", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "방콕"}, {"n": "606", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "세부"}]}, {"path": "/offers", "title": "", "artifact": "p066_www_myrealtrip_com_offers", "cands": [{"n": "75", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "96", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "111", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "126", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "141", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "154", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "171", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "186", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "197", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "전체보기"}, {"n": "308", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "추천순"}, {"n": "310", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "판매량순"}, {"n": "312", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "낮은 가격순"}, {"n": "314", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "높은 가격순"}, {"n": "316", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "평점 높은 순"}, {"n": "318", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "신상품순"}]}, {"path": "/cities", "title": "제주도 추천여행 - 가이드 투어, 입장권, 교통패스, 액티비티, 호텔 예약 - 마이리얼트립", "artifact": "p069_www_myrealtrip_com_cities", "cands": [{"n": "196", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "애월"}, {"n": "198", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "제주시"}, {"n": "200", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "함덕/구좌"}, {"n": "202", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "성산/우도"}, {"n": "204", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "표선"}, {"n": "206", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "서귀포"}, {"n": "208", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "중문"}, {"n": "210", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "한림/협재"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "326", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "328", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "330", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "67", "c": "button", "p": "global_nav", "i": "high"}, {"n": "354", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/rentacar/products", "title": "진짜 나다운 여행 - 마이리얼트립", "artifact": "p068_www_myrealtrip_com_rentacar_products", "cands": [{"n": "94", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "135", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "초기화"}, {"n": "141", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "보험 고르는 법"}, {"n": "282", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "인기순"}, {"n": "283", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "낮은 가격순"}, {"n": "284", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "높은 가격순"}, {"n": "263", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "좌석수"}, {"n": "269", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "브랜드"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "641", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인렌트카"}, {"n": "1100", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "1102", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "1104", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "1128", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/contents/142", "title": "제주 여행, 이런 게 있었어? - 마이리얼트립", "artifact": "p074_www_myrealtrip_com_contents_142", "cands": [{"n": "129", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/109978"}, {"n": "179", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/111292"}, {"n": "229", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/111262"}, {"n": "279", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/110143"}, {"n": "331", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/110141"}, {"n": "378", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/110153"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "440", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "442", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "444", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "468", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "406", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "477", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}]}, {"path": "/themes/842/offers", "title": "아이랑 제주 👶 - 마이리얼트립", "artifact": "p086_www_myrealtrip_com_themes_842_offers", "cands": [{"n": "86", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "추천순"}, {"n": "72", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "제주 동쪽"}, {"n": "76", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "제주 서쪽"}, {"n": "80", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "제주 남쪽"}, {"n": "84", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "제주 북쪽"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "1355", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "1357", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "1359", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "1292", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1296", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1299", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1302", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1305", "c": "button", "p": "primary_cta", "i": "high"}]}, {"path": "/contents/115", "title": "아이와 함께 직접 다녀온 제주 가볼만한곳 솔직 후기👶🏻 - 마이리얼트립", "artifact": "p078_www_myrealtrip_com_contents_115", "cands": [{"n": "161", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/102980"}, {"n": "299", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/103258"}, {"n": "325", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/103294"}, {"n": "351", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/103432"}, {"n": "444", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/85030"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "516", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "518", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "520", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "544", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "482", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "553", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "3", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/contents/136", "title": "우리만 쓰는 강원도 풀빌라 펜션 Top5! - 마이리얼트립", "artifact": "p085_www_myrealtrip_com_contents_136", "cands": [{"n": "199", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/87854"}, {"n": "326", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/88936"}, {"n": "453", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/88845"}, {"n": "583", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/88844"}, {"n": "706", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/86236"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "762", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "764", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "766", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "790", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "728", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "799", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "3", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/pkc", "title": "패키지 여행 - 마이리얼트립", "artifact": "p004_www_myrealtrip_com_pkc", "cands": [{"n": "148", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "일본 철도여행 상품 더보기"}, {"n": "191", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "섬 여행 더보기"}, {"n": "278", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "태국 출발임박 상품 더보기"}, {"n": "341", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "태국 출발가능 상품 더보기"}, {"n": "19", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "21", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "417", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "419", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "421", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "82", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "85", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "88", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "91", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "94", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "97", "c": "button", "p": "primary_cta", "i": "high"}]}, {"path": "/offers/{id}", "title": "부산 시티패스 - [부산] 랜드마크 패키지 이용권 - 마이리얼트립", "artifact": "p030_www_myrealtrip_com_offers__id_", "cands": [{"n": "65", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "예약하기"}, {"n": "67", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "이용 안내"}, {"n": "68", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "환불 안내"}, {"n": "69", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "후기"}, {"n": "66", "c": "button", "p": "carousel_next", "i": "high", "t": "상품 소개"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "618", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "620", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "622", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "509", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "85", "c": "button", "p": "global_nav", "i": "high"}, {"n": "646", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "149", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "152", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/", "title": "진짜 나다운 여행 - 마이리얼트립", "artifact": "p001_www_myrealtrip_com_", "cands": [{"n": "1275", "c": "link", "p": "external_link", "e": 1, "t": "마이리얼트립 페이스북 페이지", "u": "https://www.facebook.com/myRealTrip"}, {"n": "1283", "c": "link", "p": "external_link", "e": 1, "t": "마이리얼트립 인스타그램", "u": "https://www.instagram.com/myrealtrip"}, {"n": "1291", "c": "link", "p": "external_link", "e": 1, "t": "마이리얼트립 네이버 블로그", "u": "https://blog.naver.com/myrealtrip"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "20", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "1341", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "1343", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "1345", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "1307", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "1370", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "1390", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "7", "c": "button", "p": "section_nav", "i": "high"}, {"n": "61", "c": "button", "p": "section_nav", "i": "high"}, {"n": "70", "c": "button", "p": "section_nav", "i": "high"}, {"n": "73", "c": "button", "p": "section_nav", "i": "high"}]}, {"path": "/contents/141", "title": "가성비 최고! 5만원 대 제주 펜션 모음 - 마이리얼트립", "artifact": "p072_www_myrealtrip_com_contents_141", "cands": [{"n": "202", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/96588"}, {"n": "306", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/89275"}, {"n": "423", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.myrealtrip.com/offers/93681"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "502", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "504", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "506", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "530", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "468", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "539", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "3", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "19", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "20", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/contents/153", "title": "'프로귀찮러'들을 위한 제주 여행 TIP - 마이리얼트립", "artifact": "p073_www_myrealtrip_com_contents_153", "cands": [{"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "짐 배송 서비스 더 알아보러 가기", "u": "https://www.myrealtrip.com/offers"}, {"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "제주 여행 용품 대여 더 알아보기", "u": "https://www.myrealtrip.com/offers"}, {"n": "156", "c": "link", "p": "detail_link", "e": 1, "t": "오메기떡 공항 수령 서비스 더 알아보기", "u": "https://www.myrealtrip.com/offers/111450"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "212", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "214", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "216", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "240", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "178", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "249", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "3", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "19", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "20", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/pkc/detail/{id}", "title": "[북해도크루즈, 속초] 5박6일 #오타루#하코다테#남진공연#무제한음료 - 마이리얼트립", "artifact": "p031_www_myrealtrip_com_pkc_detail__id_", "cands": [{"n": "253", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "복사하기"}, {"n": "555", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "롯데관광개발(주) 서울지점 고객센터"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "20", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "110", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "112", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "114", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "314", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "319", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "566", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "569", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "581", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "584", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "596", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "599", "c": "button", "p": "primary_cta", "i": "high"}]}, {"path": "/themes/2355", "title": "마이리얼트립이 엄선한 유럽 투어👍 - 마이리얼트립", "artifact": "p083_www_myrealtrip_com_themes_2355", "cands": [{"n": "78", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "추천순"}, {"n": "76", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "피렌체"}, {"n": "16", "c": "login", "p": "auth_entry", "i": "high", "t": "파트너 로그인"}, {"n": "18", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 및 회원가입"}, {"n": "1356", "c": "login", "p": "auth_entry", "i": "high", "t": "이용 약관", "u": "https://auth.myrealtrip.com/terms/policyAgreement"}, {"n": "1358", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보 처리방침", "u": "https://auth.myrealtrip.com/terms/common/privacy"}, {"n": "1360", "c": "login", "p": "auth_entry", "i": "high", "t": "취소 및 환불 정책", "u": "https://auth.myrealtrip.com/terms/common/cancel"}, {"n": "1299", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1303", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1306", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1308", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1384", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "1322", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "1393", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}]}]}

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
Generate a QA suite for site 'myrealtrip' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

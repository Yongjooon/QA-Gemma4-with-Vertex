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
  "mix": "balanced",
  "persona": "senior_qa",
  "perturb": "none",
  "scenario_target_count": 120
}

[SITE-SUMMARY]
{"site": {"name": "Facebook", "rootHost": "www.facebook.com", "analyzedPageCount": 198, "briefedPageCount": 198}, "pageGroups": [{"group": "misc", "count": 176, "examples": ["/watch", "/privacy/center", "/policies"]}, {"group": "support", "count": 12, "examples": ["/help/{id}", "/help", "/business/help/{id}"]}, {"group": "about", "count": 6, "examples": ["/about/basics", "/ads/about", "/about/privacy/korea"]}, {"group": "responsibility", "count": 2, "examples": ["/privacy/policy", "/privacy/policy/version/{id}"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "press", "count": 1, "examples": ["/business/news/ai-and-creators-product-discovery"]}], "functionalPatterns": [{"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "support", "about", "responsibility"], "representativePaths": ["/watch", "/help/{id}", "/ads/about"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "support", "about", "home"], "representativePaths": ["/reg", "/help/{id}", "/ads/about"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "support", "press"], "representativePaths": ["/policies", "/business/help/{id}", "/business/news/ai-and-creators-product-discovery"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "support", "about", "responsibility"], "representativePaths": ["/watch", "/help/{id}", "/about/basics"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/watch", "/", "/pages/create"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "support", "press", "about"], "representativePaths": ["/pages/create", "/help/{id}", "/business/news/ai-and-creators-product-discovery"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "support", "about", "home"], "representativePaths": ["/reg", "/business/help/{id}", "/ads/about"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/pages/create", "/help/{id}", "/reg"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/watch", "/watch/topic", "/watch/live"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/watch", "/help/{id}", "/watch/topic"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["support", "misc"], "representativePaths": ["/help/{id}", "/{id}/videos/{id}", "/help/{id}/list"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "downloads", "type": "navigation", "subtype": "download_link", "description": "Direct file downloads (pdf/zip/hwp/etc.).", "representativePageGroups": ["misc"], "representativePaths": ["/payments_terms/privacy", "/payments_terms/licenses"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["content_discovery"], "assertionHints": ["download_started"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["responsibility"], "representativePaths": ["/privacy/policy/version/{id}"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns", "tabs-and-accordions", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["primary-cta", "dropdowns", "footer-navigation", "search", "tabs-and-accordions", "downloads", "modals"]}, "assertionVocabulary": ["auth_redirected", "download_started", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["detail-entry", "external-links", "expand-more", "global-navigation", "support-entry"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["dropdowns", "tabs-and-accordions", "modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more", "downloads"], "reviewFirst": [], "needsBriefRecheck": ["primary-cta", "dropdowns", "footer-navigation", "search", "tabs-and-accordions"]}}

[ANALYSIS-SUMMARY]
{"host": "www.facebook.com", "n_total_pages": 198, "n_kept_pages": 15, "pages": [{"path": "/payments_terms/licenses", "title": "Facebook", "artifact": "p164_www_facebook_com_payments_terms_licenses", "cands": [{"n": "31", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "33", "c": "button", "p": "auth_entry", "i": "high", "e": 1, "t": "가입하기", "u": "/reg/"}, {"n": "34", "c": "button", "p": "auth_entry", "i": "high", "e": 1, "t": "가입하기", "u": "/r.php"}, {"n": "342", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/login/"}, {"n": "54", "c": "link", "p": "download_link", "e": 1, "t": "Alabama", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468427251_"}, {"n": "59", "c": "link", "p": "download_link", "e": 1, "t": "Alaska", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "64", "c": "link", "p": "download_link", "e": 1, "t": "Arizona", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "69", "c": "link", "p": "download_link", "e": 1, "t": "Arkansas", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "74", "c": "link", "p": "download_link", "e": 1, "t": "California", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "79", "c": "link", "p": "download_link", "e": 1, "t": "Colorado", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468445423_"}, {"n": "84", "c": "link", "p": "download_link", "e": 1, "t": "Connecticut", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "89", "c": "link", "p": "download_link", "e": 1, "t": "Delaware", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "94", "c": "link", "p": "download_link", "e": 1, "t": "District of Columbia", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468503707_"}, {"n": "99", "c": "link", "p": "download_link", "e": 1, "t": "Florida", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468426235_"}, {"n": "104", "c": "link", "p": "download_link", "e": 1, "t": "Georgia", "u": "https://scontent-ssn1-1.xx.fbcdn.net/v/t39.8562-6/468617066_"}]}, {"path": "/payments_terms", "title": "Facebook", "artifact": "p054_www_facebook_com_payments_terms", "cands": [{"n": "31", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "33", "c": "button", "p": "auth_entry", "i": "high", "e": 1, "t": "가입하기", "u": "/reg/"}, {"n": "34", "c": "button", "p": "auth_entry", "i": "high", "e": 1, "t": "가입하기", "u": "/r.php"}, {"n": "372", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/login/"}, {"n": "30", "c": "link", "p": "detail_link", "e": 1, "t": "계정을 잊으셨나요?", "u": "https://www.facebook.com/recover/initiate"}, {"n": "49", "c": "link", "p": "detail_link", "e": 1, "t": "서비스 약관", "u": "https://www.facebook.com/legal/terms"}, {"n": "55", "c": "link", "p": "detail_link", "e": 1, "t": "https://www.facebook.com/about/privacy", "u": "https://www.facebook.com/about/privacy"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/payments_terms/privacy"}, {"n": "57", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/payments_terms/EU_privacy"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "약관 및 정책", "u": "https://www.facebook.com/help/147103245075576"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "약관 및 정책", "u": "https://www.facebook.com/help/147103245075576"}, {"n": "120", "c": "link", "p": "detail_link", "e": 1, "t": "약관 및 정책", "u": "https://www.facebook.com/help/147103245075576"}, {"n": "122", "c": "link", "p": "detail_link", "e": 1, "t": "약관 및 정책", "u": "https://www.facebook.com/help/147103245075576"}, {"n": "149", "c": "link", "p": "detail_link", "e": 1, "t": "www.facebook.com/giftcards/redeem", "u": "https://www.facebook.com/giftcards/redeem"}, {"n": "151", "c": "link", "p": "detail_link", "e": 1, "t": "www.facebook.com/giftcards/redeem", "u": "https://www.facebook.com/giftcards/redeem"}]}, {"path": "/legal/terms", "title": "Meta 서비스 약관", "artifact": "p048_www_facebook_com_legal_terms", "cands": [{"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy/"}, {"n": "130", "c": "link", "p": "detail_link", "e": 1, "t": "설정", "u": "https://www.facebook.com/settings"}, {"n": "192", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Companies", "u": "https://www.facebook.com/legal/meta-companies"}, {"n": "196", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy"}, {"n": "219", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy"}, {"n": "229", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Company 제품", "u": "https://www.facebook.com/legal/meta-company-products"}, {"n": "257", "c": "link", "p": "detail_link", "e": 1, "t": "여기", "u": "https://www.facebook.com/about/ads"}, {"n": "264", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy"}, {"n": "268", "c": "link", "p": "detail_link", "e": 1, "t": "더 알아보기.", "u": "https://www.facebook.com/about/ads"}, {"n": "330", "c": "link", "p": "detail_link", "e": 1, "t": "약관 및 정책", "u": "/terms/"}, {"n": "364", "c": "link", "p": "detail_link", "e": 1, "t": "지식재산권", "u": "https://www.facebook.com/help/intellectual_property"}, {"n": "368", "c": "link", "p": "detail_link", "e": 1, "t": "신고", "u": "https://www.facebook.com/help/181495968648557"}, {"n": "385", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Company 제품", "u": "https://www.facebook.com/legal/meta-company-products"}, {"n": "396", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보 보호", "u": "https://www.facebook.com/help/325807937506242"}, {"n": "400", "c": "link", "p": "detail_link", "e": 1, "t": "앱", "u": "https://www.facebook.com/help/1727608884153160"}]}, {"path": "/terms.php", "title": "Meta 서비스 약관", "artifact": "p182_www_facebook_com_terms_php", "cands": [{"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy/"}, {"n": "130", "c": "link", "p": "detail_link", "e": 1, "t": "설정", "u": "https://www.facebook.com/settings"}, {"n": "192", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Companies", "u": "https://www.facebook.com/legal/meta-companies"}, {"n": "196", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy"}, {"n": "219", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy"}, {"n": "229", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Company 제품", "u": "https://www.facebook.com/legal/meta-company-products"}, {"n": "257", "c": "link", "p": "detail_link", "e": 1, "t": "여기", "u": "https://www.facebook.com/about/ads"}, {"n": "264", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보처리방침", "u": "https://www.facebook.com/privacy/policy"}, {"n": "268", "c": "link", "p": "detail_link", "e": 1, "t": "더 알아보기.", "u": "https://www.facebook.com/about/ads"}, {"n": "330", "c": "link", "p": "detail_link", "e": 1, "t": "약관 및 정책", "u": "/terms/"}, {"n": "364", "c": "link", "p": "detail_link", "e": 1, "t": "지식재산권", "u": "https://www.facebook.com/help/intellectual_property"}, {"n": "368", "c": "link", "p": "detail_link", "e": 1, "t": "신고", "u": "https://www.facebook.com/help/181495968648557"}, {"n": "385", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Company 제품", "u": "https://www.facebook.com/legal/meta-company-products"}, {"n": "396", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보 보호", "u": "https://www.facebook.com/help/325807937506242"}, {"n": "400", "c": "link", "p": "detail_link", "e": 1, "t": "앱", "u": "https://www.facebook.com/help/1727608884153160"}]}, {"path": "/business/ads/ad-objectives/sales", "title": "광고 캠페인에서 판매 광고 목표 사용하기 | Meta for Business", "artifact": "p193_www_facebook_com_business_ads_ad_objectives_sales", "cands": [{"n": "407", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "70", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고 만들기", "u": "/adsmanager/"}, {"n": "78", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "전략 선택하기"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "127", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "필수 조건"}, {"n": "146", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "방법 알아보기", "u": "/business/m/install-meta-pixel"}, {"n": "148", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "전환"}, {"n": "154", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "/business/m/conversion-campaign"}, {"n": "198", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "카탈로그 판매"}, {"n": "205", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "/business/ads/advantage-plus-catalog-ads"}, {"n": "248", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "판매 캠페인을 최적화하세요."}, {"n": "254", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "/business/ads/performance-marketing"}, {"n": "330", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고 만들기", "u": "/adsmanager/"}, {"n": "377", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "166", "c": "link", "p": "detail_link", "e": 1, "t": "TAFT Clothing", "u": "/business/success/taft-clothing"}]}, {"path": "/business/ads-guide", "title": "Facebook 광고 가이드: 광고 형식 사양 및 권장 사항 | Facebook 광고 가이드", "artifact": "p184_www_facebook_com_business_ads_guide", "cands": [{"n": "218", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "61", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "/business/help/655859553779869"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "75", "c": "link", "p": "detail_link", "e": 1, "t": "정보", "u": "/business/ads-guide/update"}, {"n": "77", "c": "link", "p": "detail_link", "e": 1, "t": "이미지", "u": "/business/ads-guide/update/image"}, {"n": "79", "c": "link", "p": "detail_link", "e": 1, "t": "동영상", "u": "/business/ads-guide/update/video"}, {"n": "81", "c": "link", "p": "detail_link", "e": 1, "t": "슬라이드", "u": "/business/ads-guide/update/carousel"}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "컬렉션", "u": "/business/ads-guide/update/collection"}, {"n": "93", "c": "link", "p": "detail_link", "e": 1, "t": "마케팅 목표", "u": "/business/goals"}, {"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "광고 만들기", "u": "/business/mfb_login_redirect_logging"}, {"n": "113", "c": "link", "p": "detail_link", "e": 1, "t": "이미지 광고 사양 보기", "u": "/business/ads-guide/update/image"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "이미지 광고에 대해 더 알아보기", "u": "/business/ads/photo-ad-format"}, {"n": "124", "c": "link", "p": "detail_link", "e": 1, "t": "동영상 광고 사양 보기", "u": "/business/ads-guide/update/video"}, {"n": "125", "c": "link", "p": "detail_link", "e": 1, "t": "동영상 광고에 대해 더 알아보기", "u": "/business/ads/video-ad-format"}]}, {"path": "/business/ads-guide/update", "title": "Facebook 광고 가이드: 광고 형식 사양 및 권장 사항 | Facebook 광고 가이드", "artifact": "p197_www_facebook_com_business_ads_guide_update", "cands": [{"n": "218", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "61", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "/business/help/655859553779869"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "75", "c": "link", "p": "detail_link", "e": 1, "t": "정보", "u": "/business/ads-guide/update"}, {"n": "77", "c": "link", "p": "detail_link", "e": 1, "t": "이미지", "u": "/business/ads-guide/update/image"}, {"n": "79", "c": "link", "p": "detail_link", "e": 1, "t": "동영상", "u": "/business/ads-guide/update/video"}, {"n": "81", "c": "link", "p": "detail_link", "e": 1, "t": "슬라이드", "u": "/business/ads-guide/update/carousel"}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "컬렉션", "u": "/business/ads-guide/update/collection"}, {"n": "93", "c": "link", "p": "detail_link", "e": 1, "t": "마케팅 목표", "u": "/business/goals"}, {"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "광고 만들기", "u": "/business/mfb_login_redirect_logging"}, {"n": "113", "c": "link", "p": "detail_link", "e": 1, "t": "이미지 광고 사양 보기", "u": "/business/ads-guide/update/image"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "이미지 광고에 대해 더 알아보기", "u": "/business/ads/photo-ad-format"}, {"n": "124", "c": "link", "p": "detail_link", "e": 1, "t": "동영상 광고 사양 보기", "u": "/business/ads-guide/update/video"}, {"n": "125", "c": "link", "p": "detail_link", "e": 1, "t": "동영상 광고에 대해 더 알아보기", "u": "/business/ads/video-ad-format"}]}, {"path": "/legal/self_service_ads_terms", "title": "Facebook", "artifact": "p137_www_facebook_com_legal_self_service_ads_terms", "cands": [{"n": "34", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "203", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "179", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "한국어"}, {"n": "180", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "English (US)"}, {"n": "181", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Tiếng Việt"}, {"n": "182", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Bahasa Indonesia"}, {"n": "183", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "ภาษาไทย"}, {"n": "184", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Español"}, {"n": "185", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "中文(简体)"}, {"n": "186", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "日本語"}, {"n": "187", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Português (Brasil)"}, {"n": "188", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Français (France)"}, {"n": "189", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Deutsch"}, {"n": "37", "c": "link", "p": "global_nav", "e": 1, "t": "계정을 잊으셨나요?", "u": "https://www.facebook.com/recover/initiate"}, {"n": "55", "c": "link", "p": "detail_link", "e": 1, "t": "셀프 서비스 광고 인터페이스", "u": "https://www.facebook.com/help/195227921252400/"}]}, {"path": "/business/ads/meta-advantage/advantage-plus-shopping-ads", "title": "어드밴티지+ 쇼핑 캠페인: 자동화된 쇼핑 광고 | Meta for Business", "artifact": "p206_www_facebook_com_business_ads_meta_advantage_advantage_plus_shopping_a", "cands": [{"n": "454", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "67", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "개요"}, {"n": "79", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "캠페인 만들기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "189", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "시작하기"}, {"n": "319", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "설정 개선하기"}, {"n": "325", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "영감을 주는 스토리"}, {"n": "328", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "리소스"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "383", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "캠페인 만들기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "424", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "59", "c": "link", "p": "detail_link", "e": 1, "t": "Meta 어드밴티지+", "u": "/business/ads/meta-advantage-plus"}, {"n": "96", "c": "link", "p": "detail_link", "e": 1, "t": "알아보세요", "u": "/business/m/streamlined-advantage-plus-campaign-setup"}, {"n": "230", "c": "link", "p": "detail_link", "e": 1, "t": "광고 관리자", "u": "https://www.facebook.com/adsmanager/"}, {"n": "250", "c": "link", "p": "detail_link", "e": 1, "t": "방법을 알아보세요.", "u": "https://www.facebook.com/business/help/1438478636941047"}, {"n": "310", "c": "link", "p": "detail_link", "e": 1, "t": "방법을 알아보세요.", "u": "https://www.facebook.com/help/621956575422138"}]}, {"path": "/business/ads/review-policy-guidelines", "title": "Facebook 및 Instagram을 이용하는 비즈니스에 적용되는 광고 검토 정책 | Meta for Bu", "artifact": "p192_www_facebook_com_business_ads_review_policy_guidelines", "cands": [{"n": "486", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "73", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "더 알아보기"}, {"n": "77", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Meta 광고 검토"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "294", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "/business/help/975570072950669"}, {"n": "405", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고 만들기", "u": "/adsmanager/"}, {"n": "456", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "돌아가기: 광고 홈", "u": "/business/ads"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "다음 주제: 광고 측정", "u": "/business/ads/measurement"}, {"n": "110", "c": "link", "p": "detail_link", "e": 1, "t": "광고가 다시 검토될 수 있습니다", "u": "/business/help/133691315402558"}, {"n": "111", "c": "link", "p": "detail_link", "e": 1, "t": "재검토를 요청할 수 있습니다", "u": "/business/help/1210227555661027"}, {"n": "221", "c": "link", "p": "detail_link", "e": 1, "t": "비즈니스 지원 홈", "u": "/business-support-home/"}, {"n": "233", "c": "link", "p": "detail_link", "e": 1, "t": "광고 규정", "u": "/business-support-home/"}, {"n": "234", "c": "link", "p": "detail_link", "e": 1, "t": "광고 관리자에서 광고를 수정", "u": "/business/help/2169779963333459"}, {"n": "236", "c": "link", "p": "detail_link", "e": 1, "t": "광고 검토 시스템", "u": "/business/help/204798856225114"}]}, {"path": "/business/ads/ad-objectives/traffic", "title": "트래픽 광고 목표: 웹사이트 트래픽을 늘리고 새로운 방문자에게 도달하기 | Meta for Business", "artifact": "p195_www_facebook_com_business_ads_ad_objectives_traffic", "cands": [{"n": "335", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "53", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "개요"}, {"n": "62", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고 캠페인 만들기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "129", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "시작하기"}, {"n": "146", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모범 사례"}, {"n": "155", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "설정 개선"}, {"n": "164", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "리소스"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "계속 읽기"}, {"n": "145", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "가이드북 다운로드", "u": "/business/f/700522287932285"}, {"n": "173", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "모두 펼치기"}, {"n": "254", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "가이드북 다운로드", "u": "/business/f/700522287932285"}, {"n": "264", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고 캠페인 만들기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "305", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "212", "c": "link", "p": "detail_link", "e": 1, "t": "가이드북을 다운로드", "u": "/business/f/700522287932285"}]}, {"path": "/business/tools/ads-manager", "title": "Facebook 광고 관리자: Facebook 및 Instagram을 위한 광고 관리 | Meta for B", "artifact": "p196_www_facebook_com_business_tools_ads_manager", "cands": [{"n": "80", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "도움말"}, {"n": "110", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "App Store에서 광고 관리자 앱 받기", "u": "https://l.facebook.com/l.php"}, {"n": "114", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "Google Play에서 광고 관리자 앱 받기", "u": "https://l.facebook.com/l.php"}, {"n": "337", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "57", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "광고 관리자로 이동", "u": "/business/mfb_login_redirect_logging"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개요"}, {"n": "76", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "시작하기"}, {"n": "78", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "팁"}, {"n": "106", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고 관리자로 이동", "u": "/business/mfb_login_redirect_logging"}, {"n": "138", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "-0:15"}, {"n": "307", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "98", "c": "link", "p": "detail_link", "e": 1, "t": "Facebook, Instagram, Messenger, Audience", "u": "/business/goals/run-facebook-ad-campaigns"}, {"n": "99", "c": "link", "p": "detail_link", "e": 1, "t": "마케팅 목표", "u": "/business/goals"}, {"n": "304", "c": "link", "p": "detail_link", "e": 1, "t": "데이터 정책", "u": "/about/privacy"}]}, {"path": "/business/shops", "title": "Facebook Shops: 온라인 리테일 매장을 시작하고 어디서나 판매하세요 | Meta for Busin", "artifact": "p144_www_facebook_com_business_shops", "cands": [{"n": "81", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "도움말"}, {"n": "56", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "시작하기", "u": "https://business.facebook.com/commerce_manager/onboarding_la"}, {"n": "97", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "시작하기", "u": "https://business.facebook.com/commerce_manager/onboarding_la"}, {"n": "265", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "개요"}, {"n": "73", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사례 연구"}, {"n": "75", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "시작하기"}, {"n": "77", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "팁"}, {"n": "79", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "카탈로그 데이터"}, {"n": "235", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "172", "c": "link", "p": "detail_link", "e": 1, "t": "Facebook Shop", "u": "/business/help/354467022380518"}, {"n": "174", "c": "link", "p": "detail_link", "e": 1, "t": "Marketplace", "u": "/marketplace"}, {"n": "232", "c": "link", "p": "detail_link", "e": 1, "t": "데이터 정책", "u": "/about/privacy"}, {"n": "243", "c": "link", "p": "detail_link", "e": 1, "t": "© 2026 Meta", "u": "https://www.facebook.com/"}]}, {"path": "/business/ads/ad-objectives/leads", "title": "잠재 고객용 광고: 비즈니스의 잠재 고객 확보하기 | Meta for Business", "artifact": "p194_www_facebook_com_business_ads_ad_objectives_leads", "cands": [{"n": "391", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "57", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "가이드 다운로드", "u": "/business/f/813271794661647"}, {"n": "78", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "-0:04"}, {"n": "38", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "105", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "계속 읽기"}, {"n": "320", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고 만들기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "361", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "206", "c": "link", "p": "detail_link", "e": 1, "t": "SMS 암호를 통한 전화번호", "u": "/business/help/898260175547909"}, {"n": "207", "c": "link", "p": "detail_link", "e": 1, "t": "업무용 이메일", "u": "/business/help/10003852069627862"}, {"n": "208", "c": "link", "p": "detail_link", "e": 1, "t": "어드밴티지+ 잠재 고객 캠페인", "u": "/business/ads/meta-advantage-plus/leads"}, {"n": "218", "c": "link", "p": "detail_link", "e": 1, "t": "자사 데이터 통합", "u": "/business/help/571704773472628"}, {"n": "219", "c": "link", "p": "detail_link", "e": 1, "t": "잠재 고객 품질에 따라 캠페인을 최적화", "u": "/business/help/782657799338685"}, {"n": "230", "c": "link", "p": "detail_link", "e": 1, "t": "CRM을 연결", "u": "/business/help/151175832083886"}, {"n": "231", "c": "link", "p": "detail_link", "e": 1, "t": "육성", "u": "/business/help/650994050545508"}, {"n": "358", "c": "link", "p": "detail_link", "e": 1, "t": "데이터 정책", "u": "/about/privacy"}]}, {"path": "/business/help", "title": "Meta 비즈니스 지원 센터: 도움말, 지원 및 문제 해결 | Meta 비즈니스 지원 센터", "artifact": "p063_www_facebook_com_business_help", "cands": [{"n": "428", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "언어 더 보기"}, {"n": "42", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "지금 시작하기", "u": "https://www.facebook.com/business/mfb_login_redirect_logging"}, {"n": "135", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "광고 제한 사항 정보", "u": "/business/help/975570072950669"}, {"n": "138", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "비활성화되거나 제한된 계정 문제 해결하기", "u": "/business/help/422289316306981"}, {"n": "142", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Meta 비즈니스 지원 홈 정보", "u": "/business/help/254088759757736"}, {"n": "145", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "특정 도메인을 사용할 때 광고가 제한될 수 있는 이유", "u": "/business/help/733029810936140"}, {"n": "154", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Meta에서의 결제 실패 문제 해결하기", "u": "/business/help/268196136699959"}, {"n": "157", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "비즈니스 포트폴리오를 더욱 안전하게 보호하기 위한 모범 사례", "u": "/business/help/608572510632070"}, {"n": "161", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Facebook에서 피싱을 당한 경우 취할 수 있는 조치", "u": "/business/help/363867753011990"}, {"n": "398", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "구독"}, {"n": "53", "c": "link", "p": "detail_link", "e": 1, "t": "비즈니스 지원 센터", "u": "/business/help"}, {"n": "181", "c": "link", "p": "detail_link", "e": 1, "t": "Meta Business Suite에서 비즈니스 포트폴리오", "u": "/business/help/1710077379203657"}, {"n": "184", "c": "link", "p": "detail_link", "e": 1, "t": "광고 계정", "u": "/business/help/407323696966570"}, {"n": "187", "c": "link", "p": "detail_link", "e": 1, "t": "비즈니스용 Meta Verified", "u": "/business/help/308979828303560"}, {"n": "202", "c": "link", "p": "detail_link", "e": 1, "t": "Meta 광고 관리자에서 광고 캠페인을 만드는", "u": "/business/help/621956575422138"}]}]}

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
Generate a QA suite for site 'facebook' with augmentation: mix=balanced, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

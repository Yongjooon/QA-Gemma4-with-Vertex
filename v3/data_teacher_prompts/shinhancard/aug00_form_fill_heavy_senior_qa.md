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
{"site": {"name": "신한카드", "rootHost": "www.shinhancard.com", "analyzedPageCount": 27, "briefedPageCount": 27}, "pageGroups": [{"group": "misc", "count": 24, "examples": ["/pconts/html/main.html", "/pconts/html/finance/main/main.html", "/mob/MOBFM003N/MOBFM003C01.shc"]}, {"group": "support", "count": 2, "examples": ["/pconts/html/helpdesk/consumer/MOBFM635/MOBFM635R01.html", "/pconts/html/helpdesk/prdNotice/MOBFM12450/MOBFM12450R01.html"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/pconts/html/main.html", "/pconts/html/helpdesk/consumer/MOBFM635/MOBFM635R01.html", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/pconts/html/main.html", "/pconts/html/helpdesk/consumer/MOBFM635/MOBFM635R01.html", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/pconts/html/main.html", "/pconts/html/helpdesk/consumer/MOBFM635/MOBFM635R01.html", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/pconts/html/main.html", "/pconts/html/helpdesk/consumer/MOBFM635/MOBFM635R01.html", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/mob/MOBFM003N/MOBFM003C01.shc", "/pconts/html/helpdesk/consumer/MOBFM635/MOBFM635R01.html", "/mob/MOBFM006N/MOBFM006R01.shc"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/pconts/html/main.html", "/", "/mob/MOBFM003N/MOBFM003C01.shc"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/pconts/html/main.html", "/", "/pconts/html/life/main/main.html"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/pconts/html/main.html", "/", "/mob/MOBFM12101N/MOBFM12101R01.shc"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "support"], "representativePaths": ["/pconts/html/finance/main/main.html", "/pconts/html/helpdesk/prdNotice/MOBFM12450/MOBFM12450R01.html", "/mob/MOBFM02521N/MOBFM02521R01.shc"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions", "dropdowns", "carousels"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["dropdowns", "carousels", "search"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "tabs-and-accordions", "footer-navigation", "expand-more", "external-links"], "e2e": ["auth-entry"], "deferredDynamic": ["tabs-and-accordions", "dropdowns", "carousels"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["expand-more"], "reviewFirst": [], "needsBriefRecheck": ["dropdowns", "carousels", "search"]}}

[ANALYSIS-SUMMARY]
{"host": "www.shinhancard.com", "n_total_pages": 27, "n_kept_pages": 15, "pages": [{"path": "/pconts/html/bridge/MOBFM691R36.html", "title": "카드이용 SOS < 신한카드", "artifact": "p003_www_shinhancard_com_pconts_html_bridge_MOBFM691R36_html", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "125", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "128", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "131", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "134", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "137", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "140", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "153", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM02521N/MOBFM02521R01.shc", "title": "로그인 < 신한카드", "artifact": "p018_www_shinhancard_com_mob_MOBFM02521N_MOBFM02521R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "76", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "78", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "81", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "84", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "87", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "90", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "93", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "98", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "100", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "102", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "104", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "106", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/pconts/html/topsClub/main/main.html", "title": "TopsClub 서브메인 < Tops Club < 신한카드", "artifact": "p012_www_shinhancard_com_pconts_html_topsClub_main_main_html", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "160", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "162", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "165", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "168", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "171", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "174", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "177", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "182", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "184", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "186", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "188", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "190", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM003N/MOBFM003C01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p004_www_shinhancard_com_mob_MOBFM003N_MOBFM003C01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM006N/MOBFM006R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p007_www_shinhancard_com_mob_MOBFM006N_MOBFM006R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM016N/MOBFM016C01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p014_www_shinhancard_com_mob_MOBFM016N_MOBFM016C01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM043N/MOBFM043R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p015_www_shinhancard_com_mob_MOBFM043N_MOBFM043R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM046N/MOBFM046R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p016_www_shinhancard_com_mob_MOBFM046N_MOBFM046R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM051N/MOBFM051R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p017_www_shinhancard_com_mob_MOBFM051N_MOBFM051R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM031N/MOBFM031R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p019_www_shinhancard_com_mob_MOBFM031N_MOBFM031R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM017N/MOBFM017R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p020_www_shinhancard_com_mob_MOBFM017N_MOBFM017R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM022N/MOBFM022R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p021_www_shinhancard_com_mob_MOBFM022N_MOBFM022R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFW12001N/MOBFW12001R02.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p023_www_shinhancard_com_mob_MOBFW12001N_MOBFW12001R02_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM298N/MOBFM298R01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p024_www_shinhancard_com_mob_MOBFM298N_MOBFM298R01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}, {"path": "/mob/MOBFM001N/MOBFM001C01.shc", "title": "홈페이지 보안프로그램 < 신한카드", "artifact": "p027_www_shinhancard_com_mob_MOBFM001N_MOBFM001C01_shc", "cands": [{"n": "27", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입"}, {"n": "33", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "38", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "신한카드"}, {"n": "121", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7000"}, {"n": "123", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "( 82-2-3420-7000)"}, {"n": "126", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7200"}, {"n": "129", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1661-8599"}, {"n": "132", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1588-0303"}, {"n": "135", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1544-7100"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "1833-3135"}, {"n": "143", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "회사소개", "u": "/pconts/company/html/main.html"}, {"n": "145", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "지배구조", "u": "/mob/MOBFM12002N/MOBFM12002R01.shc"}, {"n": "147", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "투자정보", "u": "/mob/MOBFM12003N/MOBFM12003R01.shc"}, {"n": "149", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관", "u": "/pconts/html/helpdesk/terms/MOBFM170C01.html"}, {"n": "151", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "고객권리 안내문", "u": "/pconts/html/helpdesk/personProtect/MOBFM12480/MOBFM12480R01"}]}]}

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
Generate a QA suite for site 'shinhancard' with augmentation: mix=form_fill_heavy, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

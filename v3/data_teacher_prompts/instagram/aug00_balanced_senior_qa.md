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
{"site": {"name": "Instagram", "rootHost": "www.instagram.com", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 14, "examples": ["/accounts/emailsignup", "/accounts/password/reset", "/popular"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/popular", "/explore/locations", "/explore/locations/ID/indonesia"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc"], "representativePaths": ["/popular", "/explore/locations", "/explore/locations/ID/indonesia"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/accounts/emailsignup", "/popular"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/accounts/emailsignup"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/accounts/emailsignup"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/accounts/emailsignup"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["primary-cta", "dropdowns", "search"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry"], "regression": ["detail-entry", "external-links"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["dropdowns"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["primary-cta", "dropdowns", "search"]}}

[ANALYSIS-SUMMARY]
{"host": "www.instagram.com", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/explore/locations", "title": "위치 • Instagram", "artifact": "p006_www_instagram_com_explore_locations", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "36", "c": "link", "p": "detail_link", "e": 1, "t": "United States", "u": "/explore/locations/US/united-states/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "Brazil", "u": "/explore/locations/BR/brazil/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "India", "u": "/explore/locations/IN/india/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Indonesia", "u": "/explore/locations/ID/indonesia/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "United Kingdom", "u": "/explore/locations/GB/united-kingdom/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Thailand", "u": "/explore/locations/TH/thailand/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "Mexico", "u": "/explore/locations/MX/mexico/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Germany", "u": "/explore/locations/DE/germany/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "France", "u": "/explore/locations/FR/france/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "Vietnam", "u": "/explore/locations/VN/vietnam/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Japan", "u": "/explore/locations/JP/japan/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Italy", "u": "/explore/locations/IT/italy/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "Philippines", "u": "/explore/locations/PH/philippines/"}]}, {"path": "/explore/locations/US/united-states", "title": "United States의 위치 • Instagram", "artifact": "p010_www_instagram_com_explore_locations_US_united_states", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "Downtown-PennQuarter-Chinatown", "u": "/explore/locations/c2753900/downtown-pennquarter-chinatown-u"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "CivicCenter", "u": "/explore/locations/c2728343/civiccenter-united-states/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "LosAngeles", "u": "/explore/locations/c2420379/losangeles-united-states/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Discovery", "u": "/explore/locations/c2767424/discovery-united-states/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Chicago", "u": "/explore/locations/c2438177/chicago-united-states/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "MidtownEast", "u": "/explore/locations/c2728325/midtowneast-united-states/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "TheaterDistrict", "u": "/explore/locations/c2728328/theaterdistrict-united-states/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "United", "u": "/explore/locations/c2513785/united-united-states/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "GarmentDistrict", "u": "/explore/locations/c2728320/garmentdistrict-united-states/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "TheStrip", "u": "/explore/locations/c2731353/thestrip-united-states/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "FinancialDistrict", "u": "/explore/locations/c2728334/financialdistrict-united-states/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "LosAngelesCounty", "u": "/explore/locations/c2791472/losangelescounty-united-states/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "Houston", "u": "/explore/locations/c2527622/houston-united-states/"}]}, {"path": "/explore/locations/BR/brazil", "title": "Brazil의 위치 • Instagram", "artifact": "p011_www_instagram_com_explore_locations_BR_brazil", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "BelaVista", "u": "/explore/locations/c2775101/belavista-brazil/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "Centro", "u": "/explore/locations/c2775025/centro-brazil/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "SãoPaulo", "u": "/explore/locations/c269969/saopaulo-brazil/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Consolação", "u": "/explore/locations/c2775048/consolacao-brazil/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "ItaimBibi", "u": "/explore/locations/c2775086/itaimbibi-brazil/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "CampoBelo", "u": "/explore/locations/c2775077/campobelo-brazil/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Pinheiros", "u": "/explore/locations/c2775097/pinheiros-brazil/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "República", "u": "/explore/locations/c2775098/republica-brazil/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "Moema", "u": "/explore/locations/c2775052/moema-brazil/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Londrina", "u": "/explore/locations/c258404/londrina-brazil/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "FeiradeSantana", "u": "/explore/locations/c252968/feiradesantana-brazil/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "Pelotas", "u": "/explore/locations/c263483/pelotas-brazil/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "Tatuape", "u": "/explore/locations/c2775081/tatuape-brazil/"}]}, {"path": "/explore/locations/IN/india", "title": "India의 위치 • Instagram", "artifact": "p012_www_instagram_com_explore_locations_IN_india", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "IndiaGate", "u": "/explore/locations/c2794868/indiagate-india/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "FortArea", "u": "/explore/locations/c2798018/fortarea-india/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Kolkata", "u": "/explore/locations/c1020734/kolkata-india/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Bangarpet", "u": "/explore/locations/c2676285/bangarpet-india/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Adalatganj", "u": "/explore/locations/c2793346/adalatganj-india/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "Wazirganj", "u": "/explore/locations/c2807665/wazirganj-india/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Hyderabad", "u": "/explore/locations/c1027234/hyderabad-india/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "KandivaliWest", "u": "/explore/locations/c2677295/kandivaliwest-india/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "UttamNagar", "u": "/explore/locations/c2793562/uttamnagar-india/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "ShukrawarPeth", "u": "/explore/locations/c2804637/shukrawarpeth-india/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Delhi", "u": "/explore/locations/c1023040/delhi-india/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "CalcuttaBaraBazar", "u": "/explore/locations/c1020733/calcuttabarabazar-india/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "SindhiCamp", "u": "/explore/locations/c2805086/sindhicamp-india/"}]}, {"path": "/explore/locations/ID/indonesia", "title": "Indonesia의 위치 • Instagram", "artifact": "p013_www_instagram_com_explore_locations_ID_indonesia", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "Batavia", "u": "/explore/locations/c950669/batavia-indonesia/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "Batam", "u": "/explore/locations/c2687160/batam-indonesia/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Makassar", "u": "/explore/locations/c973751/makassar-indonesia/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Manado", "u": "/explore/locations/c974074/manado-indonesia/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Gerongan", "u": "/explore/locations/c961056/gerongan-indonesia/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "Djumpandang", "u": "/explore/locations/c958906/djumpandang-indonesia/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Jodoh", "u": "/explore/locations/c963608/jodoh-indonesia/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "Kuta", "u": "/explore/locations/c969889/kuta-indonesia/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "Paloe", "u": "/explore/locations/c980383/paloe-indonesia/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Mariso", "u": "/explore/locations/c974761/mariso-indonesia/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Gorontalo", "u": "/explore/locations/c961559/gorontalo-indonesia/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "Pematangsiantar", "u": "/explore/locations/c983072/pematangsiantar-indonesia/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "Ranotana", "u": "/explore/locations/c986330/ranotana-indonesia/"}]}, {"path": "/explore/locations/GB/united-kingdom", "title": "United Kingdom의 위치 • Instagram", "artifact": "p014_www_instagram_com_explore_locations_GB_united_kingdom", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "Strand,London", "u": "/explore/locations/c2872259/strandlondon-united-kingdom/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "Fitzrovia", "u": "/explore/locations/c2872462/fitzrovia-united-kingdom/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Birmingham", "u": "/explore/locations/c803904/birmingham-united-kingdom/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Chinatown", "u": "/explore/locations/c2872444/chinatown-united-kingdom/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Manchester", "u": "/explore/locations/c812453/manchester-united-kingdom/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "CoventGarden", "u": "/explore/locations/c2872467/coventgarden-united-kingdom/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Liverpool", "u": "/explore/locations/c811568/liverpool-united-kingdom/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "HolbornandCoventGarden", "u": "/explore/locations/c2872239/holbornandcoventgarden-united-ki"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "Cheltenham", "u": "/explore/locations/c805473/cheltenham-united-kingdom/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Nottingham", "u": "/explore/locations/c813758/nottingham-united-kingdom/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Cabot,Bristol", "u": "/explore/locations/c2876334/cabotbristol-united-kingdom/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "Colchester", "u": "/explore/locations/c805917/colchester-united-kingdom/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "LittleVenice,London", "u": "/explore/locations/c2872226/littlevenicelondon-united-kingdo"}]}, {"path": "/explore/locations/TH/thailand", "title": "Thailand의 위치 • Instagram", "artifact": "p015_www_instagram_com_explore_locations_TH_thailand", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "Bangkok", "u": "/explore/locations/c2242475/bangkok-thailand/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "PhraNakhon", "u": "/explore/locations/c2272783/phranakhon-thailand/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Bangkok", "u": "/explore/locations/c3010244/bangkok-thailand/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "BanNaSong", "u": "/explore/locations/c2253879/bannasong-thailand/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "AmphoeBangRak", "u": "/explore/locations/c2237338/amphoebangrak-thailand/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "ChangwatChiangMai", "u": "/explore/locations/c2269078/changwatchiangmai-thailand/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Vadhana", "u": "/explore/locations/c2933353/vadhana-thailand/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "BangSu", "u": "/explore/locations/c2242649/bangsu-thailand/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "BangKapi", "u": "/explore/locations/c2242442/bangkapi-thailand/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Makkasan", "u": "/explore/locations/c2271227/makkasan-thailand/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "BanZongKatiam", "u": "/explore/locations/c2268860/banzongkatiam-thailand/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "BanBangNa", "u": "/explore/locations/c2238863/banbangna-thailand/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "BanYang", "u": "/explore/locations/c2268420/banyang-thailand/"}]}, {"path": "/explore/locations/MX/mexico", "title": "Mexico의 위치 • Instagram", "artifact": "p016_www_instagram_com_explore_locations_MX_mexico", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "MexicoCity", "u": "/explore/locations/c2673660/mexicocity-mexico/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "Centro", "u": "/explore/locations/c2866420/centro-mexico/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Centro", "u": "/explore/locations/c2862163/centro-mexico/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "ZonaRosa", "u": "/explore/locations/c2866941/zonarosa-mexico/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "MonterreyCentro", "u": "/explore/locations/c2818884/monterreycentro-mexico/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "QuerétaroCentro", "u": "/explore/locations/c2854415/queretarocentro-mexico/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "MéridaCentro", "u": "/explore/locations/c2850915/meridacentro-mexico/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "México", "u": "/explore/locations/c2827692/mexico-mexico/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "PueblaCentro", "u": "/explore/locations/c2831753/pueblacentro-mexico/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Juárez", "u": "/explore/locations/c2808609/juarez-mexico/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "CualiacánCentro", "u": "/explore/locations/c2813323/cualiacancentro-mexico/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "CentroHistórico", "u": "/explore/locations/c2842587/centrohistorico-mexico/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "Aguascalientes", "u": "/explore/locations/c1503085/aguascalientes-mexico/"}]}, {"path": "/explore/locations/DE/germany", "title": "Germany의 위치 • Instagram", "artifact": "p017_www_instagram_com_explore_locations_DE_germany", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "38", "c": "link", "p": "detail_link", "e": 1, "t": "Düsseldorf", "u": "/explore/locations/c550095/dusseldorf-germany/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "Frankfurt", "u": "/explore/locations/c554021/frankfurt-germany/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Nuremberg", "u": "/explore/locations/c582671/nuremberg-germany/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Stuttgart", "u": "/explore/locations/c598160/stuttgart-germany/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Munich", "u": "/explore/locations/c579270/munich-germany/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "Hanover", "u": "/explore/locations/c560623/hanover-germany/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Hackenviertel", "u": "/explore/locations/c2865171/hackenviertel-germany/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "Regierungsviertel", "u": "/explore/locations/c2864085/regierungsviertel-germany/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "Leipzig", "u": "/explore/locations/c573831/leipzig-germany/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Düsseldorf", "u": "/explore/locations/c3009522/dusseldorf-germany/"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "BayerischesViertel", "u": "/explore/locations/c2864064/bayerischesviertel-germany/"}, {"n": "60", "c": "link", "p": "detail_link", "e": 1, "t": "Hansaviertel", "u": "/explore/locations/c2864102/hansaviertel-germany/"}, {"n": "62", "c": "link", "p": "detail_link", "e": 1, "t": "Mannheim", "u": "/explore/locations/c576329/mannheim-germany/"}]}, {"path": "/popular", "title": "Instagram", "artifact": "p007_www_instagram_com_popular", "cands": [{"n": "25", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/accounts/login/"}, {"n": "27", "c": "link", "p": "auth_entry", "e": 1, "t": "가입하기", "u": "/accounts/emailsignup/"}, {"n": "40", "c": "link", "p": "detail_link", "e": 1, "t": "Cincode Mayo · 824만 posts", "u": "/popular/cincode-mayo/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Stefon Diggs · 50만 posts", "u": "/popular/stefon-diggs/"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "Fashion Is Art · 93만 posts", "u": "/popular/fashion-is-art/"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "Nursesweek · 305만 posts", "u": "/popular/nursesweek/"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "Mexicanculture", "u": "/popular/mexicanculture/"}, {"n": "50", "c": "link", "p": "detail_link", "e": 1, "t": "Mexican Hat · 22만 posts", "u": "/popular/mexican-hat/"}, {"n": "52", "c": "link", "p": "detail_link", "e": 1, "t": "Teacher Appreciation Week · 549만 posts", "u": "/popular/teacher-appreciation-week/"}, {"n": "54", "c": "link", "p": "detail_link", "e": 1, "t": "Evildeadburn · 6천 posts", "u": "/popular/evildeadburn/"}, {"n": "56", "c": "link", "p": "detail_link", "e": 1, "t": "Jeff Bezos · 542만 posts", "u": "/popular/jeff-bezos/"}, {"n": "251", "c": "login", "p": "auth_entry", "i": "high", "t": "창의력을 발휘하는 데 도움이 되는 새로운 아이디어"}, {"n": "103", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "186", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "246", "c": "button", "p": "primary_cta", "i": "high"}]}, {"path": "/accounts/emailsignup", "title": "Instagram", "artifact": "p003_www_instagram_com_accounts_emailsignup", "cands": [{"n": "183", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "82", "c": "link", "p": "external_link", "e": 1, "t": "회원님의 연락처 정보가 필요한 이유를 알아보세요", "u": "https://help.instagram.com/574047304429005"}, {"n": "194", "c": "link", "p": "external_link", "e": 1, "t": "더 알아보기", "u": "https://www.facebook.com/help/instagram/261704639352628"}, {"n": "198", "c": "link", "p": "external_link", "e": 1, "t": "더 알아보기", "u": "https://help.instagram.com/574047304429005"}, {"n": "99", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호"}, {"n": "34", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "111", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "98", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "124", "c": "dropdown", "p": "dropdown_toggle", "i": "medium"}, {"n": "133", "c": "dropdown", "p": "dropdown_toggle", "i": "medium"}, {"n": "142", "c": "dropdown", "p": "dropdown_toggle", "i": "medium"}]}, {"path": "/", "title": "Instagram", "artifact": "p001_www_instagram_com_", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호"}, {"n": "75", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호를 잊으셨나요?"}, {"n": "87", "c": "login", "p": "auth_entry", "i": "high", "t": "Facebook으로 로그인"}, {"n": "44", "c": "form", "p": "form_submit", "i": "high"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high"}]}, {"path": "/accounts/password/reset", "title": "Instagram", "artifact": "p002_www_instagram_com_accounts_password_reset", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호"}, {"n": "75", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호를 잊으셨나요?"}, {"n": "87", "c": "login", "p": "auth_entry", "i": "high", "t": "Facebook으로 로그인"}, {"n": "44", "c": "form", "p": "form_submit", "i": "high"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high"}]}, {"path": "/accounts/login", "title": "Instagram", "artifact": "p009_www_instagram_com_accounts_login", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호"}, {"n": "75", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호를 잊으셨나요?"}, {"n": "87", "c": "login", "p": "auth_entry", "i": "high", "t": "Facebook으로 로그인"}, {"n": "44", "c": "form", "p": "form_submit", "i": "high"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high"}]}, {"path": "/web/lite", "title": "Instagram", "artifact": "p008_www_instagram_com_web_lite", "cands": []}]}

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
Generate a QA suite for site 'instagram' with augmentation: mix=balanced, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

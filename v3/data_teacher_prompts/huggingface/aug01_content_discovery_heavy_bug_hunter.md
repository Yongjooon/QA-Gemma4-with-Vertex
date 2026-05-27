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
{"site": {"name": "Hugging Face – The AI community building the future.", "rootHost": "huggingface.co", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 14, "examples": ["/datasets", "/models", "/spaces"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/datasets", "/", "/models"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/datasets", "/", "/models"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/storage", "/", "/enterprise"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/datasets", "/", "/models"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/docs", "/", "/storage"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/datasets", "/docs", "/mistralai/Mistral-Medium-3.5-128B"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/datasets", "/models", "/spaces"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/enterprise", "/", "/pricing"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/mistralai/Mistral-Medium-3.5-128B", "/deepseek-ai/DeepSeek-V4-Pro"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/spaces"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/pricing"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/spaces"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns", "tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["primary-cta", "search"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "footer-navigation", "dropdowns", "detail-entry", "external-links"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["dropdowns", "tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["primary-cta", "search"]}}

[ANALYSIS-SUMMARY]
{"host": "huggingface.co", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/datasets", "title": "Datasets – Hugging Face", "artifact": "p003_huggingface_co_datasets", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Main"}, {"n": "69", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Tasks"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Libraries"}, {"n": "73", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Languages"}, {"n": "75", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Licenses"}, {"n": "77", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Other"}, {"n": "234", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Full-text search", "u": "/search/full-text"}, {"n": "237", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Sort: \n\t\tTrending"}, {"n": "1006", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "System theme"}, {"n": "990", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "992", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "994", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "998", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "100"}]}, {"path": "/pricing", "title": "Hugging Face – Pricing", "artifact": "p008_huggingface_co_pricing", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "323", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "987", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "Get PRO", "u": "/subscribe/pro"}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "Get Team (via credit card)", "u": "/enterprise"}, {"n": "238", "c": "link", "p": "detail_link", "e": 1, "t": "Add Storage", "u": "https://huggingface.co/docs/hub/storage-limits"}, {"n": "364", "c": "link", "p": "detail_link", "e": 1, "t": "Get started with Spaces", "u": "/spaces/launch"}, {"n": "933", "c": "link", "p": "detail_link", "e": 1, "t": "Get PRO", "u": "/subscribe/pro"}, {"n": "942", "c": "link", "p": "detail_link", "e": 1, "t": "Inference Providers", "u": "https://huggingface.co/docs/inference-providers"}, {"n": "947", "c": "link", "p": "detail_link", "e": 1, "t": "ZeroGPU", "u": "/spaces"}, {"n": "952", "c": "link", "p": "detail_link", "e": 1, "t": "Spaces Hosting", "u": "/docs/hub/spaces-zerogpu"}, {"n": "957", "c": "link", "p": "detail_link", "e": 1, "t": "Spaces Dev Mode", "u": "/docs/hub/spaces-dev-mode"}, {"n": "963", "c": "link", "p": "detail_link", "e": 1, "t": "Dataset Viewer", "u": "/docs/hub/datasets-viewer"}, {"n": "968", "c": "link", "p": "detail_link", "e": 1, "t": "Blog Articles", "u": "/blog"}]}, {"path": "/", "title": "Hugging Face – The AI community building the future.", "artifact": "p001_huggingface_co_", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "359", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "642", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "69", "c": "link", "p": "detail_link", "e": 1, "t": "Explore AI Apps", "u": "/spaces"}, {"n": "72", "c": "link", "p": "detail_link", "e": 1, "t": "Browse 2M+ models", "u": "/models"}, {"n": "158", "c": "link", "p": "detail_link", "e": 1, "t": "Browse 2M+ models", "u": "/models"}, {"n": "247", "c": "link", "p": "detail_link", "e": 1, "t": "Browse 1M+ applications", "u": "/spaces"}, {"n": "326", "c": "link", "p": "detail_link", "e": 1, "t": "Browse 500k+ datasets", "u": "/datasets"}, {"n": "372", "c": "link", "p": "detail_link", "e": 1, "t": "Getting started", "u": "/enterprise"}, {"n": "377", "c": "link", "p": "detail_link", "e": 1, "t": "Regions", "u": "/enterprise"}, {"n": "379", "c": "link", "p": "detail_link", "e": 1, "t": "Audit Logs", "u": "/enterprise"}, {"n": "380", "c": "link", "p": "detail_link", "e": 1, "t": "Resource Groups", "u": "/enterprise"}, {"n": "415", "c": "link", "p": "detail_link", "e": 1, "t": "Explore Models", "u": "/inference/models"}, {"n": "422", "c": "link", "p": "detail_link", "e": 1, "t": "Inference Endpoints", "u": "/pricing"}]}, {"path": "/mistralai/Mistral-Medium-3.5-128B", "title": "mistralai/Mistral-Medium-3.5-128B · Hugging Face", "artifact": "p012_huggingface_co_mistralai_Mistral_Medium_3_5_128B", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "86", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "280"}, {"n": "93", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "17.2k"}, {"n": "132", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Model card", "u": "/mistralai/Mistral-Medium-3.5-128B"}, {"n": "148", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Community", "u": "/mistralai/Mistral-Medium-3.5-128B/discussions"}, {"n": "72", "c": "link", "p": "global_nav", "e": 1, "t": "mistralai", "u": "/mistralai"}, {"n": "75", "c": "link", "p": "global_nav", "e": 1, "t": "Mistral-Medium-3.5-128B", "u": "/mistralai/Mistral-Medium-3.5-128B"}, {"n": "183", "c": "link", "p": "detail_link", "e": 1, "t": "EAGLE model", "u": "https://huggingface.co/mistralai/Mistral-Medium-3.5-128B-EAG"}, {"n": "186", "c": "link", "p": "detail_link", "e": 1, "t": "commit", "u": "https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/com"}, {"n": "218", "c": "link", "p": "detail_link", "e": 1, "t": "Modified MIT License", "u": "https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/blo"}, {"n": "398", "c": "link", "p": "detail_link", "e": 1, "t": "here", "u": "https://huggingface.co/unsloth/Mistral-Medium-3.5-128B-GGUF"}, {"n": "418", "c": "link", "p": "detail_link", "e": 1, "t": "commit", "u": "https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/com"}, {"n": "443", "c": "link", "p": "detail_link", "e": 1, "t": "EAGLE model", "u": "https://huggingface.co/mistralai/Mistral-Medium-3.5-128B-EAG"}, {"n": "689", "c": "link", "p": "detail_link", "e": 1, "t": "EAGLE model", "u": "https://huggingface.co/mistralai/Mistral-Medium-3.5-128B-EAG"}]}, {"path": "/docs", "title": "Hugging Face - Documentation", "artifact": "p006_huggingface_co_docs", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "335", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "System theme"}, {"n": "310", "c": "link", "p": "detail_link", "e": 1, "t": "Blog", "u": "/blog"}, {"n": "314", "c": "link", "p": "detail_link", "e": 1, "t": "Learn", "u": "/learn"}, {"n": "321", "c": "link", "p": "detail_link", "e": 1, "t": "Discord", "u": "/join/discord"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "339", "c": "link", "p": "section_nav", "e": 1, "t": "TOS", "u": "/terms-of-service"}, {"n": "340", "c": "link", "p": "section_nav", "e": 1, "t": "Privacy", "u": "/privacy"}]}, {"path": "/deepseek-ai/DeepSeek-V4-Pro", "title": "deepseek-ai/DeepSeek-V4-Pro · Hugging Face", "artifact": "p011_huggingface_co_deepseek_ai_DeepSeek_V4_Pro", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "86", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "3.63k"}, {"n": "93", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "130k"}, {"n": "183", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Deploy"}, {"n": "190", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Use this model"}, {"n": "1306", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Send"}, {"n": "1633", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "View API Code"}, {"n": "1638", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Dismiss"}, {"n": "152", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Model card", "u": "/deepseek-ai/DeepSeek-V4-Pro"}, {"n": "168", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Community", "u": "/deepseek-ai/DeepSeek-V4-Pro/discussions"}, {"n": "1273", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "+2"}, {"n": "72", "c": "link", "p": "global_nav", "e": 1, "t": "deepseek-ai", "u": "/deepseek-ai"}, {"n": "75", "c": "link", "p": "global_nav", "e": 1, "t": "DeepSeek-V4-Pro", "u": "/deepseek-ai/DeepSeek-V4-Pro"}, {"n": "349", "c": "link", "p": "detail_link", "e": 1, "t": "HuggingFace", "u": "https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-Base"}]}, {"path": "/models", "title": "Models – Hugging Face", "artifact": "p002_huggingface_co_models", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "67", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Main"}, {"n": "69", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Tasks"}, {"n": "71", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Libraries"}, {"n": "73", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Languages"}, {"n": "75", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Licenses"}, {"n": "77", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Other"}, {"n": "139", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "+ 44"}, {"n": "294", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "+ 42"}, {"n": "345", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "+ 7"}, {"n": "404", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "+ 11"}, {"n": "419", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Full-text search", "u": "/search/full-text"}, {"n": "421", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Inference Available"}, {"n": "427", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Sort: \n\t\tTrending"}]}, {"path": "/storage", "title": "Storage - Hugging Face", "artifact": "p005_huggingface_co_storage", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "750", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "206", "c": "link", "p": "detail_link", "e": 1, "t": "Create a Bucket", "u": "/new-bucket"}, {"n": "208", "c": "link", "p": "detail_link", "e": 1, "t": "Get a Storage package", "u": "/settings/billing"}, {"n": "323", "c": "link", "p": "detail_link", "e": 1, "t": "Enterprise or Enterprise Plus", "u": "/enterprise"}, {"n": "457", "c": "link", "p": "detail_link", "e": 1, "t": "Enterprise or Enterprise Plus", "u": "/enterprise"}, {"n": "621", "c": "link", "p": "detail_link", "e": 1, "t": "HF CLI skill", "u": "https://huggingface.co/docs/hub/en/agents-cli"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}]}, {"path": "/login", "title": "Hugging Face – The AI community building the future.", "artifact": "p009_huggingface_co_login", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "66", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In"}, {"n": "76", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Login"}, {"n": "78", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "73", "c": "link", "p": "detail_link", "e": 1, "t": "Forgot your password?", "u": "/password_reset"}, {"n": "80", "c": "link", "p": "detail_link", "e": 1, "t": "Unlock SSO", "u": "https://huggingface.co/docs/hub/enterprise-sso"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "67", "c": "login", "p": "auth_entry", "i": "high", "t": "With your Hugging Face Account"}]}, {"path": "/enterprise", "title": "Team & Enterprise Plans - Hugging Face", "artifact": "p007_huggingface_co_enterprise", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "672", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "232", "c": "link", "p": "support_entry", "e": 1, "t": "Contact sales for Enterprise", "u": "/contact/sales"}, {"n": "430", "c": "link", "p": "support_entry", "e": 1, "t": "Contact sales for Enterprise", "u": "/contact/sales"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "226", "c": "login", "p": "auth_entry", "i": "high", "t": "Subscribe to Team", "u": "/login"}, {"n": "424", "c": "login", "p": "auth_entry", "i": "high", "t": "Subscribe to Team", "u": "/login"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high"}]}, {"path": "/SulphurAI/Sulphur-2-base", "title": "429 – Hugging Face", "artifact": "p013_huggingface_co_SulphurAI_Sulphur_2_base", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "74", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "t": "We had to rate limit your IP (112.148.29"}, {"n": "9", "c": "input", "p": "global_nav", "i": "medium"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/openai/privacy-filter", "title": "429 – Hugging Face", "artifact": "p014_huggingface_co_openai_privacy_filter", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "74", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "t": "We had to rate limit your IP (112.148.29"}, {"n": "9", "c": "input", "p": "global_nav", "i": "medium"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/XiaomiMiMo/MiMo-V2.5-Pro", "title": "429 – Hugging Face", "artifact": "p015_huggingface_co_XiaomiMiMo_MiMo_V2_5_Pro", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "74", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "t": "We had to rate limit your IP (112.148.29"}, {"n": "9", "c": "input", "p": "global_nav", "i": "medium"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/search/full-text", "title": "429 – Hugging Face", "artifact": "p021_huggingface_co_search_full_text", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "74", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "System theme"}, {"n": "15", "c": "link", "p": "section_nav", "e": 1, "t": "Models", "u": "/models"}, {"n": "21", "c": "link", "p": "section_nav", "e": 1, "t": "Datasets", "u": "/datasets"}, {"n": "27", "c": "link", "p": "section_nav", "e": 1, "t": "Spaces", "u": "/spaces"}, {"n": "33", "c": "link", "p": "section_nav", "e": 1, "t": "Buckets", "u": "/storage"}, {"n": "40", "c": "link", "p": "section_nav", "e": 1, "t": "Docs", "u": "/docs"}, {"n": "45", "c": "link", "p": "section_nav", "e": 1, "t": "Enterprise", "u": "/enterprise"}, {"n": "49", "c": "link", "p": "section_nav", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "52", "c": "button", "p": "section_nav", "i": "high"}, {"n": "68", "c": "login", "p": "auth_entry", "i": "high", "t": "We had to rate limit your IP (112.148.29"}, {"n": "9", "c": "input", "p": "global_nav", "i": "medium"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/spaces", "title": "Spaces - Hugging Face", "artifact": "p004_huggingface_co_spaces", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In", "u": "/login"}, {"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign Up", "u": "/join"}, {"n": "240", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Sort: \n\t\tRelevance"}, {"n": "92", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "1372", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1374", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1376", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "1380", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "100"}, {"n": "1382", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "Next"}, {"n": "93", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "96", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "209", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "220", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "224", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "234", "c": "button", "p": "primary_cta", "i": "high"}]}]}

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
Generate a QA suite for site 'huggingface' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

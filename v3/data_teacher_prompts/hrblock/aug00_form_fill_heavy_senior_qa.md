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
{"site": {"name": "File Taxes Online or In Person with H&R Block® Tax Services", "rootHost": "www.hrblock.com", "analyzedPageCount": 8, "briefedPageCount": 8}, "pageGroups": [{"group": "misc", "count": 7, "examples": ["/tax-center", "/online-tax-filing", "/tax-offices/business-services"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/tax-center", "/", "/online-tax-filing"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/tax-center", "/", "/online-tax-filing"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/tax-center", "/", "/online-tax-filing"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/tax-offices/business-services", "/", "/tax-offices"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/tax-center", "/", "/financial-services"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/tax-center", "/", "/tax-offices"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/tax-center", "/financial-services"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/tax-center", "/filing-options-and-products"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/financial-services"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "deferredDynamicPatterns": ["modals", "tabs-and-accordions", "carousels"], "externalNavigationPatternCount": 0, "lowConfidencePatterns": ["tabs-and-accordions", "carousels", "search", "footer-navigation"]}, "assertionVocabulary": ["modal_closed", "modal_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["modals", "global-navigation", "expand-more", "support-entry", "detail-entry"], "e2e": [], "deferredDynamic": ["modals", "tabs-and-accordions", "carousels"], "authSensitive": [], "externalNavigation": [], "contentDiscovery": ["expand-more", "detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["tabs-and-accordions", "carousels", "search", "footer-navigation"]}}

[ANALYSIS-SUMMARY]
{"host": "www.hrblock.com", "n_total_pages": 8, "n_kept_pages": 8, "pages": [{"path": "/filing-options-and-products", "title": "Options for Filing Your Taxes | H&R Block® Tax Services", "artifact": "p002_www_hrblock_com_filing_options_and_products", "cands": [{"n": "255", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Find my filing option"}, {"n": "81", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "We can help with that"}, {"n": "208", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Start with a tax pro"}, {"n": "232", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Work with a pro"}, {"n": "245", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "“Which filing option should I choose?”"}, {"n": "301", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "What sets apart"}, {"n": "311", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Filing with a tax pro"}, {"n": "321", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Work with a pro"}, {"n": "329", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Filing on your own"}, {"n": "357", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "See why clients worldwide trusted H&R Bl"}, {"n": "380", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "100% Accuracy"}, {"n": "392", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Maximum Refund"}, {"n": "404", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "No Surprise"}, {"n": "453", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Get help with all your tax needs"}, {"n": "515", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "What are the different ways to file taxe"}]}, {"path": "/tax-software", "title": "Tax Software for Easy Filing. Download & File at Home | H&R ", "artifact": "p008_www_hrblock_com_tax_software", "cands": [{"n": "367", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Get state software", "u": "/tax-software/state-editions/"}, {"n": "326", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Meet of filing"}, {"n": "344", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Save money when you"}, {"n": "387", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "How our tax software works"}, {"n": "397", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Download and install your software"}, {"n": "406", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Follow the easy, step-by-step process"}, {"n": "415", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File with our 100% Accuracy Guarantee"}, {"n": "433", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "We’ve got you covered"}, {"n": "442", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Easily download and go"}, {"n": "450", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "5 federal e-files on us"}, {"n": "458", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Seamlessly switch from TurboTax"}, {"n": "471", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Get real-time refund results"}, {"n": "479", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Multiple layers of protection"}, {"n": "487", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Worry-free audit support"}, {"n": "499", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Tax software guarantees you can trust"}]}, {"path": "/tax-offices", "title": "File with an H&R Block® Tax Pro | Online or In Person Tax He", "artifact": "p007_www_hrblock_com_tax_offices", "cands": [{"n": "435", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Learn more", "u": "/tax-appointment-preparation/"}, {"n": "81", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Your neighborhood tax pros can help"}, {"n": "94", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File from home"}, {"n": "95", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Work with a pro"}, {"n": "105", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File your way with a pro who’s got your "}, {"n": "128", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File virtually"}, {"n": "145", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Make an appointment"}, {"n": "164", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Start with drop off"}, {"n": "170", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Estimate the of your tax prep"}, {"n": "278", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Get started with a tax pro"}, {"n": "293", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Make appointment"}, {"n": "307", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "See why clients worldwide trusted H&R Bl"}, {"n": "330", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "100% Accuracy"}, {"n": "342", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Maximum Refund"}, {"n": "354", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "No Surprise"}]}, {"path": "/tax-offices/business-services", "title": "Small Business Tax Services and Preparation | H&R Block®", "artifact": "p004_www_hrblock_com_tax_offices_business_services", "cands": [{"n": "358", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Learn more", "u": "/tax-offices/business-services/business-formation-incorporat"}, {"n": "85", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "198", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "273", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "File on my own"}, {"n": "297", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Learn about tax changes", "u": "/tax-reform-and-law-changes/"}, {"n": "318", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Explore bookkeeping", "u": "/tax-offices/business-services/small-business-bookkeeping-se"}, {"n": "332", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Explore payroll services", "u": "/tax-offices/business-services/small-business-payroll-servic"}, {"n": "354", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "80", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Missed the small business tax deadline? "}, {"n": "87", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File with a tax pro"}, {"n": "154", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File your way with Block Advisors"}, {"n": "223", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File with a tax pro"}, {"n": "281", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "No problem."}, {"n": "292", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "We’ll help you keep up with the new tax "}, {"n": "311", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Get your books in great shape"}]}, {"path": "/tax-center", "title": "Tax Help, Tips, Tools & Tax Questions Answered | H&R Block", "artifact": "p005_www_hrblock_com_tax_center", "cands": [{"n": "378", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Audit & Tax Notice Support", "u": "/tax-offices/extended-tax-services/tax-audit/audit-support/"}, {"n": "445", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Customer help & support", "u": "/support/"}, {"n": "165", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Tax calculator", "u": "https://www.hrblock.com/tax-calculator/"}, {"n": "166", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "All tools", "u": "https://www.hrblock.com/tax-center/tax-tools-and-calculators"}, {"n": "314", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "File with a tax pro", "u": "https://www.hrblock.com/tax-offices/"}, {"n": "316", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "File online", "u": "https://www.hrblock.com/online-tax-filing/"}, {"n": "100", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "152", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "153", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "154", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "155", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "270", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "1"}, {"n": "272", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "2"}, {"n": "274", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "3"}, {"n": "276", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "4"}]}, {"path": "/online-tax-filing", "title": "Online Tax Filing: File Your Taxes Online | H&R Block®", "artifact": "p006_www_hrblock_com_online_tax_filing", "cands": [{"n": "106", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Start my taxes"}, {"n": "148", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Get started"}, {"n": "171", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Get started"}, {"n": "194", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Get started"}, {"n": "217", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Get started"}, {"n": "366", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Start for free"}, {"n": "410", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Start my taxes"}, {"n": "427", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Explore Tax Pro Review", "u": "/online-tax-filing/tax-pro-review/"}, {"n": "103", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "We can still help with your online taxes"}, {"n": "389", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "File on your own but alone"}, {"n": "441", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "See why clients worldwide trusted H&R Bl"}, {"n": "464", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "100% Accuracy"}, {"n": "476", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Maximum Refund"}, {"n": "488", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "No Surprise"}, {"n": "542", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Download the H&R Block Tax Prep app"}]}, {"path": "/financial-services", "title": "Financial Services | H&R Block®", "artifact": "p003_www_hrblock_com_financial_services", "cands": [{"n": "302", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Audit & Tax Notice Support", "u": "/tax-offices/extended-tax-services/tax-audit/audit-support/"}, {"n": "370", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Customer help & support", "u": "/support/"}, {"n": "286", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "Reschedule or manage appointment", "u": "/tax-offices/manage-appointment/"}, {"n": "288", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "Online tax filing", "u": "/online-tax-filing/"}, {"n": "149", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Learn more", "u": "/financial-services/spruce/"}, {"n": "85", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "129", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "145", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "170", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "173", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Explore Emerald Card", "u": "/financial-services/emerald-card-services/"}, {"n": "80", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "H&R Block Financial Services"}, {"n": "135", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Make the most of every dollar with"}, {"n": "165", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Emerald Card®"}, {"n": "197", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "The is your year-round financial compani"}]}, {"path": "/", "title": "File Taxes Online or In Person with H&R Block® Tax Services", "artifact": "p001_www_hrblock_com_", "cands": [{"n": "578", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Audit & Tax Notice Support", "u": "/tax-offices/extended-tax-services/tax-audit/audit-support/"}, {"n": "646", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Customer help & support", "u": "/support/"}, {"n": "95", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "File my own taxes", "u": "/online-tax-filing/"}, {"n": "154", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Start for free"}, {"n": "283", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "327", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "*"}, {"n": "89", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "We’ve got your back."}, {"n": "94", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Work with a tax pro"}, {"n": "228", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Start with a tax pro"}, {"n": "311", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Get a Second Look® review"}, {"n": "344", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "See why clients worldwide trusted H&R Bl"}, {"n": "367", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "100% Accuracy"}, {"n": "379", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Maximum Refund"}, {"n": "391", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "No Surprise"}, {"n": "452", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "Look for my office"}]}]}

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
Generate a QA suite for site 'hrblock' with augmentation: mix=form_fill_heavy, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

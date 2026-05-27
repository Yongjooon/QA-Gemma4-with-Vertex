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
{"site": {"name": "Free Online Appointment Scheduling Software | Calendly", "rootHost": "calendly.com", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 12, "examples": ["/pt", "/es", "/fr"]}, {"group": "support", "count": 2, "examples": ["/contact", "/contacts"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/pt", "/contact", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/pt", "/contact", "/es"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/pt", "/", "/contacts"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/pt", "/", "/es"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/login", "/notetaker"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc"], "representativePaths": ["/signup"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["support"], "representativePaths": ["/contact"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/resources"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["support"], "representativePaths": ["/contact"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions", "dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["footer-navigation", "tabs-and-accordions", "primary-cta", "dropdowns"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["global-navigation", "external-links", "detail-entry", "support-entry"], "e2e": [], "deferredDynamic": ["tabs-and-accordions", "dropdowns"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["footer-navigation", "tabs-and-accordions", "primary-cta", "dropdowns"]}}

[ANALYSIS-SUMMARY]
{"host": "calendly.com", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/pricing", "title": "Pricing | Calendly", "artifact": "p010_calendly_com_pricing", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "63", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Billed yearly"}, {"n": "65", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Billed monthly"}, {"n": "1543", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What happens at the end of my trial?"}, {"n": "1549", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Which plan is best for me and my team?"}, {"n": "1555", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Can we try Calendly with multiple users?"}, {"n": "1561", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What does the renewal process look like?"}, {"n": "1567", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "How do I upgrade or downgrade?"}, {"n": "1573", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "We’re a non-profit organization, is ther"}, {"n": "1579", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What payment methods do you accept?"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "1590", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}]}, {"path": "/contacts", "title": "Contact management without the busywork | Calendly", "artifact": "p015_calendly_com_contacts", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "234", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What is contact management?"}, {"n": "240", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What are the benefits of creating a cont"}, {"n": "246", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What size of business is Calendly's cont"}, {"n": "252", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "How do I manage contacts within Calendly"}, {"n": "258", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "How does Calendly help me synchronize my"}, {"n": "264", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What can I do with my contacts within Ca"}, {"n": "270", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "How is Calendly Contacts different from "}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "423", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "292", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "309", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/resources", "title": "Resources | Calendly", "artifact": "p009_calendly_com_resources", "cands": [{"n": "93", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "E-books & Guides"}, {"n": "94", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Webinars"}, {"n": "95", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Customer Stories"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Blog"}, {"n": "97", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Video Tutorials"}, {"n": "98", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Help Center"}, {"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "183", "c": "login", "p": "auth_entry", "i": "high", "t": "Register now"}, {"n": "461", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "80", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "122", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/scheduling", "title": "Automated scheduling software | Calendly", "artifact": "p013_calendly_com_scheduling", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "419", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What is automated scheduling?"}, {"n": "425", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What is online scheduling software used "}, {"n": "431", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Why use a scheduling tool?"}, {"n": "437", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Why choose Calendly?"}, {"n": "443", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "How does using scheduling software help "}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "596", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "166", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "179", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "192", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "205", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/contact", "title": "Contact Sales | Calendly", "artifact": "p006_calendly_com_contact", "cands": [{"n": "108", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Submit"}, {"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "115", "c": "link", "p": "detail_link", "e": 1, "t": "Terms", "u": "https://calendly.com/legal"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://calendly.com/legal/privacy-notice"}, {"n": "219", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "83", "c": "form", "p": "form_submit", "i": "high"}, {"n": "394", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "396", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "26", "c": "button", "p": "section_nav", "i": "high"}, {"n": "31", "c": "button", "p": "section_nav", "i": "high"}, {"n": "36", "c": "button", "p": "section_nav", "i": "high"}]}, {"path": "/fr", "title": "Logiciel gratuit de planification de rendez-vous en ligne | ", "artifact": "p002_calendly_com_fr", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Produit", "u": "/fr/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/fr/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Ressources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Tarifs", "u": "/fr/pricing"}, {"n": "716", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Facturé annuellement"}, {"n": "718", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Facturé mensuellement"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Parler aux ventes", "u": "/fr/contact"}, {"n": "1019", "c": "login", "p": "auth_entry", "i": "high", "t": "S'inscrire gratuitement", "u": "/fr/signup"}, {"n": "63", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "67", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "532", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "546", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "848", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "867", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "886", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/es", "title": "Software de programación de reuniones en línea gratuito | Ca", "artifact": "p003_calendly_com_es", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Producto", "u": "/es/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Soluciones", "u": "/es/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Recursos", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Precios", "u": "/es/pricing"}, {"n": "716", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Facturación anual"}, {"n": "718", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Facturación mensual"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Hablar con ventas", "u": "/es/contact"}, {"n": "79", "c": "login", "p": "auth_entry", "i": "high", "t": "Regístrate gratis con tu email .", "u": "/es/signup"}, {"n": "1019", "c": "login", "p": "auth_entry", "i": "high", "t": "Regístrate gratis", "u": "/es/signup"}, {"n": "63", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "67", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "532", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "546", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "848", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "867", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/de", "title": "Kostenlose Online-Terminplanungssoftware | Calendly", "artifact": "p004_calendly_com_de", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Produkt", "u": "/de/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Lösungen", "u": "/de/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Ressourcen", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Preise", "u": "/de/pricing"}, {"n": "717", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Jährliche Abrechnung"}, {"n": "719", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Monatliche Abrechnung"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Vertrieb kontakten", "u": "/de/contact"}, {"n": "1020", "c": "login", "p": "auth_entry", "i": "high", "t": "Kostenlos anmelden", "u": "/de/signup"}, {"n": "63", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "67", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "533", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "547", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "849", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "868", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "887", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/pt", "title": "Software gratuito de agendamento de compromissos | Calendly", "artifact": "p005_calendly_com_pt", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Produto", "u": "/pt/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Soluções", "u": "/pt/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Recursos", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Preços", "u": "/pt/pricing"}, {"n": "716", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Cobrança anual"}, {"n": "718", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Cobrança mensal"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Fale com Vendas", "u": "/pt/contact"}, {"n": "1019", "c": "login", "p": "auth_entry", "i": "high", "t": "Inscreva-se gratuitamente", "u": "/pt/signup"}, {"n": "63", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "67", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "532", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "546", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "848", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "867", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "886", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/login", "title": "Welcome back to Calendly. Log in to your account here. | Cal", "artifact": "p011_calendly_com_login", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "56", "c": "link", "p": "external_link", "e": 1, "t": "Get the Chrome extension", "u": "https://chrome.google.com/webstore/detail/calendly-meeting-s"}, {"n": "61", "c": "login", "p": "auth_entry", "i": "high", "t": "Log in to your account"}, {"n": "97", "c": "login", "p": "auth_entry", "i": "high", "t": "Don’t have an account?"}, {"n": "99", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "185", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "69", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "65", "c": "form", "p": "form_submit", "i": "high"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "360", "c": "button", "p": "footer_navigation", "i": "high"}]}, {"path": "/notetaker", "title": "Welcome back to Calendly. Log in to your account here. | Cal", "artifact": "p014_calendly_com_notetaker", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "56", "c": "link", "p": "external_link", "e": 1, "t": "Get the Chrome extension", "u": "https://chrome.google.com/webstore/detail/calendly-meeting-s"}, {"n": "61", "c": "login", "p": "auth_entry", "i": "high", "t": "Log in to your account"}, {"n": "97", "c": "login", "p": "auth_entry", "i": "high", "t": "Don’t have an account?"}, {"n": "99", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "185", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "69", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "65", "c": "form", "p": "form_submit", "i": "high"}, {"n": "74", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "360", "c": "button", "p": "footer_navigation", "i": "high"}]}, {"path": "/", "title": "Free Online Appointment Scheduling Software | Calendly", "artifact": "p001_calendly_com_", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "66", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up with Google"}, {"n": "75", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up with Microsoft"}, {"n": "79", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up free with email .", "u": "/signup"}, {"n": "339", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "561", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "1023", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "63", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "67", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "533", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "547", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/features", "title": "Calendly Features - Workflows, Integrations, Embeds, Routing", "artifact": "p007_calendly_com_features", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "62", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "678", "c": "login", "p": "auth_entry", "i": "high", "t": "Control account access"}, {"n": "916", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "465", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "478", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "494", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "505", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "517", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "529", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "541", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/solutions", "title": "Industry Solutions | Calendly", "artifact": "p008_calendly_com_solutions", "cands": [{"n": "25", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Product", "u": "/features"}, {"n": "30", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Solutions", "u": "/solutions"}, {"n": "35", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Resources", "u": "/resources"}, {"n": "40", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Pricing", "u": "/pricing"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "64", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "158", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free"}, {"n": "243", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up for free", "u": "/signup"}, {"n": "418", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "420", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "26", "c": "button", "p": "section_nav", "i": "high"}, {"n": "31", "c": "button", "p": "section_nav", "i": "high"}, {"n": "36", "c": "button", "p": "section_nav", "i": "high"}, {"n": "77", "c": "button", "p": "accordion_toggle", "i": "high"}, {"n": "90", "c": "button", "p": "accordion_toggle", "i": "high"}]}, {"path": "/signup", "title": "Sign Up for Calendly | Calendly", "artifact": "p012_calendly_com_signup", "cands": [{"n": "26", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In"}, {"n": "119", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Log In"}, {"n": "16", "c": "link", "p": "global_nav", "e": 1, "t": "Talk to sales", "u": "/contact"}, {"n": "87", "c": "login", "p": "auth_entry", "i": "high", "t": "Create your free account"}, {"n": "117", "c": "login", "p": "auth_entry", "i": "high", "t": "Already have an account?"}, {"n": "95", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "91", "c": "form", "p": "form_submit", "i": "high"}, {"n": "101", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "105", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "144", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "146", "c": "button", "p": "footer_navigation", "i": "high"}, {"n": "25", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "28", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "93", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "118", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}]}]}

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
Generate a QA suite for site 'calendly' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

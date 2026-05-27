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
{"site": {"name": "Audible | Listen to Audiobooks, Podcasts, & Originals", "rootHost": "www.audible.com", "analyzedPageCount": 200, "briefedPageCount": 200}, "pageGroups": [{"group": "misc", "count": 188, "examples": ["/author/Matt-Dinniman/B002BLP1QY", "/author/Andy-Weir/B00G0WYW92", "/author/Caro-Claire-Burke/B0G2312QRC"]}, {"group": "about", "count": 11, "examples": ["/about", "/about/leadership", "/about/people-principles"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "about"], "representativePaths": ["/author/Caro-Claire-Burke/B0G2312QRC", "/about", "/author/Belle-Burden/B0FDL8444Q"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home", "about"], "representativePaths": ["/author/Matt-Dinniman/B002BLP1QY", "/", "/about"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/author/Matt-Dinniman/B002BLP1QY", "/", "/author/Andy-Weir/B00G0WYW92"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/author/Matt-Dinniman/B002BLP1QY", "/", "/author/Andy-Weir/B00G0WYW92"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/author/Matt-Dinniman/B002BLP1QY", "/author/Andy-Weir/B00G0WYW92", "/author/Caro-Claire-Burke/B0G2312QRC"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "about", "home"], "representativePaths": ["/author/Matt-Dinniman/B002BLP1QY", "/about", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "about"], "representativePaths": ["/blog/matt-dinniman-dungeon-crawler-carl-audio-interview", "/about", "/blog"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "about"], "representativePaths": ["/blog/matt-dinniman-dungeon-crawler-carl-audio-interview", "/about", "/blog"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/blog/matt-dinniman-dungeon-crawler-carl-audio-interview", "/blog", "/blog/interview"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/blog"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["about"], "representativePaths": ["/about"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["about"], "representativePaths": ["/about"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions", "carousels", "dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "primary-cta", "tabs-and-accordions", "expand-more", "carousels", "dropdowns"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry", "global-navigation"], "regression": ["external-links", "detail-entry", "global-navigation", "footer-navigation", "support-entry"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["tabs-and-accordions", "carousels", "dropdowns"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "primary-cta", "tabs-and-accordions", "expand-more", "carousels"]}}

[ANALYSIS-SUMMARY]
{"host": "www.audible.com", "n_total_pages": 200, "n_kept_pages": 15, "pages": [{"path": "/ep/booktok", "title": "Best #BookTok Audiobooks | Audible.com", "artifact": "p029_www_audible_com_ep_booktok", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "68", "c": "link", "p": "detail_link", "e": 1, "t": "Project Hail Mary", "u": "/pd/Project-Hail-Mary-Audiobook/B08G9PRS1K"}, {"n": "70", "c": "link", "p": "detail_link", "e": 1, "t": "Andy Weir", "u": "/author/Andy-Weir/B00G0WYW92"}, {"n": "78", "c": "link", "p": "detail_link", "e": 1, "t": "Theo of Golden", "u": "/pd/Theo-of-Golden-Audiobook/B0FTT6KFKR"}, {"n": "80", "c": "link", "p": "detail_link", "e": 1, "t": "Allen Levi", "u": "/author/Allen-Levi/B0C17YM74N"}, {"n": "88", "c": "link", "p": "detail_link", "e": 1, "t": "Yesteryear: A GMA Book Club Pick", "u": "/pd/Yesteryear-A-GMA-Book-Club-Pick-Audiobook/B0FKV9JSWV"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "Caro Claire Burke", "u": "/author/Caro-Claire-Burke/B0G2312QRC"}, {"n": "98", "c": "link", "p": "detail_link", "e": 1, "t": "Dungeon Crawler Carl", "u": "/pd/Dungeon-Crawler-Carl-Audiobook/B08V8B2CGV"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "108", "c": "link", "p": "detail_link", "e": 1, "t": "The Let Them Theory", "u": "/pd/The-Let-Them-Theory-Audiobook/B0DFMX1RT8"}, {"n": "110", "c": "link", "p": "detail_link", "e": 1, "t": "Mel Robbins", "u": "/author/Mel-Robbins/B004SWIOHW"}, {"n": "118", "c": "link", "p": "detail_link", "e": 1, "t": "Red Rising", "u": "/pd/Red-Rising-Audiobook/B00I2VWW5U"}]}, {"path": "/series/Die-Wolves-of-Ruin-Reihe-Audiobooks/B0G8823YRP", "title": "Die Wolves-of-Ruin Reihe Audiobooks | Audible.com", "artifact": "p037_www_audible_com_series_Die_Wolves_of_Ruin_Reihe_Audiobooks_B0G8823YRP", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "112", "c": "link", "p": "detail_link", "e": 1, "t": "Dire Bound", "u": "/pd/Dire-Bound-Audiobook/B0FLJR2RPN"}, {"n": "117", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "120", "c": "link", "p": "detail_link", "e": 1, "t": "Nina Reithmeier", "u": "/search"}, {"n": "121", "c": "link", "p": "detail_link", "e": 1, "t": "Julian Tennstedt", "u": "/search"}, {"n": "170", "c": "link", "p": "detail_link", "e": 1, "t": "Dire Bound", "u": "/pd/Dire-Bound-Audiobook/B0G5251T6Q"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "178", "c": "link", "p": "detail_link", "e": 1, "t": "Nina Reithmeier", "u": "/search"}, {"n": "179", "c": "link", "p": "detail_link", "e": 1, "t": "Julian Tennstedt", "u": "/search"}, {"n": "228", "c": "link", "p": "detail_link", "e": 1, "t": "Fury Bound", "u": "/pd/Fury-Bound-Audiobook/B0G7GRGWCM"}, {"n": "233", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "234", "c": "link", "p": "detail_link", "e": 1, "t": "Julia Schwenk - Übersetzer", "u": "/search"}]}, {"path": "/author/Virginia-Evans/B0DK61N74V", "title": "Virginia Evans – Audio Books, Best Sellers, Author Bio | Aud", "artifact": "p007_www_audible_com_author_Virginia_Evans_B0DK61N74V", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "The Correspondent", "u": "/pd/The-Correspondent-Audiobook/B0DG3SGZYN"}, {"n": "140", "c": "link", "p": "detail_link", "e": 1, "t": "Virginia Evans", "u": "/author/Virginia-Evans/B0DK61N74V"}, {"n": "143", "c": "link", "p": "detail_link", "e": 1, "t": "Maggi-Meg Reed", "u": "/search"}, {"n": "144", "c": "link", "p": "detail_link", "e": 1, "t": "Jane Oppenheimer", "u": "/search"}, {"n": "145", "c": "link", "p": "detail_link", "e": 1, "t": "Carly Robins", "u": "/search"}, {"n": "146", "c": "link", "p": "detail_link", "e": 1, "t": "Jeff Ebner", "u": "/search"}, {"n": "147", "c": "link", "p": "detail_link", "e": 1, "t": "David Pittu", "u": "/search"}, {"n": "148", "c": "link", "p": "detail_link", "e": 1, "t": "Chris Andrew Ciulla", "u": "/search"}, {"n": "149", "c": "link", "p": "detail_link", "e": 1, "t": "Mark Bramhall", "u": "/search"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Petrea Burchard", "u": "/search"}, {"n": "151", "c": "link", "p": "detail_link", "e": 1, "t": "Robert Petkoff", "u": "/search"}, {"n": "152", "c": "link", "p": "detail_link", "e": 1, "t": "Kimberly Farr", "u": "/search"}]}, {"path": "/series/The-Wolves-of-Ruin-Audiobooks/B0F998PTKH", "title": "The Wolves of Ruin Audiobooks | Audible.com", "artifact": "p035_www_audible_com_series_The_Wolves_of_Ruin_Audiobooks_B0F998PTKH", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "Dire Bound", "u": "/pd/Dire-Bound-Audiobook/B0F94KQYBF"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "Avery Caris", "u": "/search"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "Gabriel Michael", "u": "/search"}, {"n": "203", "c": "link", "p": "detail_link", "e": 1, "t": "Dire Bound", "u": "/pd/Dire-Bound-Audiobook/B0F96L9Z84"}, {"n": "206", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "209", "c": "link", "p": "detail_link", "e": 1, "t": "Avery Caris", "u": "/search"}, {"n": "210", "c": "link", "p": "detail_link", "e": 1, "t": "Gabriel Michael", "u": "/search"}, {"n": "279", "c": "link", "p": "detail_link", "e": 1, "t": "Fury Bound", "u": "/pd/Fury-Bound-Audiobook/B0FBSFRHL9"}, {"n": "284", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "287", "c": "link", "p": "detail_link", "e": 1, "t": "Avery Caris", "u": "/search"}, {"n": "288", "c": "link", "p": "detail_link", "e": 1, "t": "Gabriel Michael", "u": "/search"}]}, {"path": "/blog/category/editors", "title": "Editors | Audible.com", "artifact": "p057_www_audible_com_blog_category_editors", "cands": [{"n": "25", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "More"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Aaron Schwartz", "u": "/blog/author/aaron-schwartz"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Alanna McAuliffe", "u": "/blog/author/alanna-mcauliffe"}, {"n": "72", "c": "link", "p": "detail_link", "e": 1, "t": "Dawn Gentle", "u": "/blog/author/dawn-gentle"}, {"n": "79", "c": "link", "p": "detail_link", "e": 1, "t": "Emily Cox", "u": "/blog/author/emily-cox"}, {"n": "86", "c": "link", "p": "detail_link", "e": 1, "t": "Haley Hill", "u": "/blog/author/haley-hill"}, {"n": "93", "c": "link", "p": "detail_link", "e": 1, "t": "Kat Johnson", "u": "/blog/author/kat-johnson"}, {"n": "100", "c": "link", "p": "detail_link", "e": 1, "t": "Katie O'Connor", "u": "/blog/author/katie-oconnor"}, {"n": "107", "c": "link", "p": "detail_link", "e": 1, "t": "Margaret Hargrove", "u": "/blog/author/margaret-hargrove"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "Melissa Bendixen", "u": "/blog/author/melissa-bendixen"}, {"n": "121", "c": "link", "p": "detail_link", "e": 1, "t": "Michael Collina", "u": "/blog/author/michael-collina"}, {"n": "128", "c": "link", "p": "detail_link", "e": 1, "t": "Nicole Ransome", "u": "/blog/author/nicole-ransome"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Patty K Rivera", "u": "/blog/author/patty-rivera"}, {"n": "142", "c": "link", "p": "detail_link", "e": 1, "t": "Rachael Xerri", "u": "/blog/author/rachael-xerri"}, {"n": "149", "c": "link", "p": "detail_link", "e": 1, "t": "Sam Danis", "u": "/blog/author/sam-danis"}]}, {"path": "/series/Dungeon-Crawler-Carl-Audiobooks/B0937JMKYV", "title": "Dungeon Crawler Carl Audiobooks | Audible.com", "artifact": "p027_www_audible_com_series_Dungeon_Crawler_Carl_Audiobooks_B0937JMKYV", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "129", "c": "link", "p": "detail_link", "e": 1, "t": "Dungeon Crawler Carl", "u": "/pd/Dungeon-Crawler-Carl-Audiobook/B08V8B2CGV"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "Jeff Hays", "u": "/search"}, {"n": "215", "c": "link", "p": "detail_link", "e": 1, "t": "Carl's Doomsday Scenario", "u": "/pd/Carls-Doomsday-Scenario-Audiobook/B0934GTSGT"}, {"n": "220", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "223", "c": "link", "p": "detail_link", "e": 1, "t": "Jeff Hays", "u": "/search"}, {"n": "292", "c": "link", "p": "detail_link", "e": 1, "t": "The Dungeon Anarchist's Cookbook", "u": "/pd/The-Dungeon-Anarchists-Cookbook-Audiobook/B094XCNV6G"}, {"n": "297", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "300", "c": "link", "p": "detail_link", "e": 1, "t": "Jeff Hays", "u": "/search"}, {"n": "301", "c": "link", "p": "detail_link", "e": 1, "t": "The Critical Drinker", "u": "/search"}, {"n": "379", "c": "link", "p": "detail_link", "e": 1, "t": "The Gate of the Feral Gods", "u": "/pd/The-Gate-of-the-Feral-Gods-Audiobook/B09GCYRZRQ"}, {"n": "384", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}]}, {"path": "/series/The-Far-Reaches-Collection-Audiobooks/B0C7KFP798", "title": "The Far Reaches Collection Audiobooks | Audible.com", "artifact": "p062_www_audible_com_series_The_Far_Reaches_Collection_Audiobooks_B0C7KFP79", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "127", "c": "link", "p": "detail_link", "e": 1, "t": "The Far Reaches", "u": "/pd/The-Far-Reaches-Audiobook/B0C7HKHDGR"}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "James S. A. Corey", "u": "/author/James-S-A-Corey/B004AQ1W8Y"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "Veronica Roth", "u": "/author/Veronica-Roth/B004FX672S"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "Rebecca Roanhorse", "u": "/author/Rebecca-Roanhorse/B0788YCRS2"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Ann Leckie", "u": "/author/Ann-Leckie/B00BS14SXA"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "Nnedi Okorafor", "u": "/author/Nnedi-Okorafor/B001IYTVPM"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "John Scalzi", "u": "/author/John-Scalzi/\tB001IGJOCA"}, {"n": "140", "c": "link", "p": "detail_link", "e": 1, "t": "James Patrick Cronin", "u": "/search"}, {"n": "141", "c": "link", "p": "detail_link", "e": 1, "t": "Soneela Nankani", "u": "/search"}, {"n": "142", "c": "link", "p": "detail_link", "e": 1, "t": "Shaun Taylor-Corbett", "u": "/search"}, {"n": "143", "c": "link", "p": "detail_link", "e": 1, "t": "P. J. Morgan", "u": "/search"}, {"n": "144", "c": "link", "p": "detail_link", "e": 1, "t": "Délé Ogundiran", "u": "/search"}]}, {"path": "/series/Dominion-of-Blades-Audiobooks/B07FFFG8HC", "title": "Dominion of Blades Audiobooks | Audible.com", "artifact": "p028_www_audible_com_series_Dominion_of_Blades_Audiobooks_B07FFFG8HC", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "127", "c": "link", "p": "detail_link", "e": 1, "t": "Dominion of Blades", "u": "/pd/Dominion-of-Blades-Audiobook/B072XTFXLG"}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Andrea Parsneau", "u": "/search"}, {"n": "204", "c": "link", "p": "detail_link", "e": 1, "t": "The Hobgoblin Riot", "u": "/pd/The-Hobgoblin-Riot-Audiobook/B07FCRJFDP"}, {"n": "209", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "212", "c": "link", "p": "detail_link", "e": 1, "t": "Andrea Parsneau", "u": "/search"}, {"n": "213", "c": "link", "p": "detail_link", "e": 1, "t": "Hays McGee", "u": "/search"}, {"n": "272", "c": "link", "p": "detail_link", "e": 1, "t": "Chaos Seeds", "u": "/series/Chaos-Seeds-Audiobooks/B072YW73X4"}, {"n": "284", "c": "link", "p": "detail_link", "e": 1, "t": "The Ten Realms: A Military Portal Fantas", "u": "/series/The-Ten-Realms-A-Military-Portal-Fantasy-LitRPG-Seri"}, {"n": "296", "c": "link", "p": "detail_link", "e": 1, "t": "The Wraith's Haunt: A LitRPG Series", "u": "/series/The-Wraiths-Haunt-Series-Audiobooks/B07D4HT412"}, {"n": "308", "c": "link", "p": "detail_link", "e": 1, "t": "Emerilia: A Science fiction fantasy LitR", "u": "/series/Emerilia-A-Science-fiction-fantasy-LitRPG-Series-Aud"}, {"n": "320", "c": "link", "p": "detail_link", "e": 1, "t": "Threadbare Series", "u": "/series/Threadbare-Series-Audiobooks/B07D3SLTNS"}]}, {"path": "/", "title": "Audible | Listen to Audiobooks, Podcasts, & Originals", "artifact": "p001_www_audible_com_", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "83", "c": "link", "p": "detail_link", "e": 1, "t": "Project Hail Mary", "u": "/pd/Project-Hail-Mary-Audiobook/B08G9PRS1K"}, {"n": "85", "c": "link", "p": "detail_link", "e": 1, "t": "Andy Weir", "u": "/author/Andy-Weir/B00G0WYW92"}, {"n": "93", "c": "link", "p": "detail_link", "e": 1, "t": "Yesteryear: A GMA Book Club Pick", "u": "/pd/Yesteryear-A-GMA-Book-Club-Pick-Audiobook/B0FKV9JSWV"}, {"n": "95", "c": "link", "p": "detail_link", "e": 1, "t": "Caro Claire Burke", "u": "/author/Caro-Claire-Burke/B0G2312QRC"}, {"n": "103", "c": "link", "p": "detail_link", "e": 1, "t": "Dungeon Crawler Carl", "u": "/pd/Dungeon-Crawler-Carl-Audiobook/B08V8B2CGV"}, {"n": "105", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "113", "c": "link", "p": "detail_link", "e": 1, "t": "Theo of Golden", "u": "/pd/Theo-of-Golden-Audiobook/B0FTT6KFKR"}, {"n": "115", "c": "link", "p": "detail_link", "e": 1, "t": "Allen Levi", "u": "/author/Allen-Levi/B0C17YM74N"}, {"n": "123", "c": "link", "p": "detail_link", "e": 1, "t": "The Gate of the Feral Gods", "u": "/pd/The-Gate-of-the-Feral-Gods-Audiobook/B09GCYRZRQ"}, {"n": "125", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "A Parade of Horribles", "u": "/pd/A-Parade-of-Horribles-Audiobook/B0FXY6DVJS"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Matt Dinniman", "u": "/author/Matt-Dinniman/B002BLP1QY"}]}, {"path": "/author/Clare-Leslie-Hall/B0DSLWDB98", "title": "Clare Leslie Hall – Audio Books, Best Sellers, Author Bio | ", "artifact": "p039_www_audible_com_author_Clare_Leslie_Hall_B0DSLWDB98", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "Broken Country (Reese's Book Club)", "u": "/pd/Broken-Country-Audiobook/B0D9HKM74N"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Clare Leslie Hall", "u": "/author/Clare-Leslie-Hall/B0DSLWDB98"}, {"n": "138", "c": "link", "p": "detail_link", "e": 1, "t": "Hattie Morahan", "u": "/search"}, {"n": "204", "c": "link", "p": "detail_link", "e": 1, "t": "Days You Were Mine", "u": "/pd/Days-You-Were-Mine-Audiobook/B0F2P4PS6B"}, {"n": "207", "c": "link", "p": "detail_link", "e": 1, "t": "Clare Leslie Hall", "u": "/author/Clare-Leslie-Hall/B0DSLWDB98"}, {"n": "210", "c": "link", "p": "detail_link", "e": 1, "t": "Dominic Thorburn", "u": "/search"}, {"n": "211", "c": "link", "p": "detail_link", "e": 1, "t": "Cassie Layton", "u": "/search"}, {"n": "277", "c": "link", "p": "detail_link", "e": 1, "t": "Pictures of Him", "u": "/pd/Pictures-of-Him-Audiobook/B0F2NXJ4Q4"}, {"n": "280", "c": "link", "p": "detail_link", "e": 1, "t": "Clare Leslie Hall", "u": "/author/Clare-Leslie-Hall/B0DSLWDB98"}, {"n": "283", "c": "link", "p": "detail_link", "e": 1, "t": "Nathalie Buscombe", "u": "/search"}, {"n": "284", "c": "link", "p": "detail_link", "e": 1, "t": "Max Dowler", "u": "/search"}]}, {"path": "/series/Forward-Collection-Audiobooks/B07XJZMWHW", "title": "Forward Collection Audiobooks | Audible.com", "artifact": "p010_www_audible_com_series_Forward_Collection_Audiobooks_B07XJZMWHW", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "Forward", "u": "/pd/Forward-Audiobook/1799755193"}, {"n": "131", "c": "link", "p": "detail_link", "e": 1, "t": "Veronica Roth", "u": "/author/Veronica-Roth/B004FX672S"}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "Blake Crouch", "u": "/author/Blake-Crouch/B001H6U8X0"}, {"n": "133", "c": "link", "p": "detail_link", "e": 1, "t": "Amor Towles", "u": "/author/Amor-Towles/B004MW8MG6"}, {"n": "134", "c": "link", "p": "detail_link", "e": 1, "t": "Paul Tremblay", "u": "/author/Paul-Tremblay/B001JRTI1K"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Andy Weir", "u": "/author/Andy-Weir/B00G0WYW92"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "N. K. Jemisin", "u": "/author/N-K-Jemisin/B0028OIVC0"}, {"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "Evan Rachel Wood", "u": "/search"}, {"n": "140", "c": "link", "p": "detail_link", "e": 1, "t": "Rosa Salazar", "u": "/search"}, {"n": "141", "c": "link", "p": "detail_link", "e": 1, "t": "Jason Isaacs", "u": "/search"}, {"n": "142", "c": "link", "p": "detail_link", "e": 1, "t": "David Harbour", "u": "/search"}, {"n": "143", "c": "link", "p": "detail_link", "e": 1, "t": "Steven Strait", "u": "/search"}]}, {"path": "/author/Lily-King/B001HCW4YK", "title": "Lily King – Audio Books, Best Sellers, Author Bio | Audible.", "artifact": "p015_www_audible_com_author_Lily_King_B001HCW4YK", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Heart the Lover", "u": "/pd/Heart-the-Lover-Audiobook/B0F3LNNH16"}, {"n": "138", "c": "link", "p": "detail_link", "e": 1, "t": "Lily King", "u": "/author/Lily-King/B001HCW4YK"}, {"n": "141", "c": "link", "p": "detail_link", "e": 1, "t": "Rebecca Lowman", "u": "/search"}, {"n": "207", "c": "link", "p": "detail_link", "e": 1, "t": "Writers & Lovers", "u": "/pd/Writers-Lovers-Audiobook/1094059293"}, {"n": "212", "c": "link", "p": "detail_link", "e": 1, "t": "Lily King", "u": "/author/Lily-King/B001HCW4YK"}, {"n": "215", "c": "link", "p": "detail_link", "e": 1, "t": "Stacey Glemboski", "u": "/search"}, {"n": "279", "c": "link", "p": "detail_link", "e": 1, "t": "Five Tuesdays in Winter", "u": "/pd/Five-Tuesdays-in-Winter-Audiobook/1094059374"}, {"n": "284", "c": "link", "p": "detail_link", "e": 1, "t": "Lily King", "u": "/author/Lily-King/B001HCW4YK"}, {"n": "287", "c": "link", "p": "detail_link", "e": 1, "t": "Bronson Pinchot", "u": "/search"}, {"n": "288", "c": "link", "p": "detail_link", "e": 1, "t": "Mark Bramhall", "u": "/search"}, {"n": "289", "c": "link", "p": "detail_link", "e": 1, "t": "Stacey Glemboski", "u": "/search"}]}, {"path": "/author/Maria-Semple/B001JSAT4E", "title": "Maria Semple – Audio Books, Best Sellers, Author Bio | Audib", "artifact": "p042_www_audible_com_author_Maria_Semple_B001JSAT4E", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "152", "c": "link", "p": "detail_link", "e": 1, "t": "Go Gentle: Oprah's Book Club", "u": "/pd/Go-Gentle-Audiobook/B0FJPS5XLN"}, {"n": "155", "c": "link", "p": "detail_link", "e": 1, "t": "Maria Semple", "u": "/author/Maria-Semple/B001JSAT4E"}, {"n": "158", "c": "link", "p": "detail_link", "e": 1, "t": "Saskia Maarleveld", "u": "/search"}, {"n": "222", "c": "link", "p": "detail_link", "e": 1, "t": "Where'd You Go, Bernadette", "u": "/pd/Whered-You-Go-Bernadette-Audiobook/B008N27DLQ"}, {"n": "227", "c": "link", "p": "detail_link", "e": 1, "t": "Maria Semple", "u": "/author/Maria-Semple/B001JSAT4E"}, {"n": "230", "c": "link", "p": "detail_link", "e": 1, "t": "Kathleen Wilhoite", "u": "/search"}, {"n": "296", "c": "link", "p": "detail_link", "e": 1, "t": "Where'd You Go, Bernadette", "u": "/pd/Whered-You-Go-Bernadette-Audiobook/B008BT3D7Y"}, {"n": "301", "c": "link", "p": "detail_link", "e": 1, "t": "Maria Semple", "u": "/author/Maria-Semple/B001JSAT4E"}, {"n": "304", "c": "link", "p": "detail_link", "e": 1, "t": "Kathleen Wilhoite", "u": "/search"}, {"n": "362", "c": "link", "p": "detail_link", "e": 1, "t": "Where'd You Go, Bernadette: A Novel: Boo", "u": "/pd/Whered-You-Go-Bernadette-A-Novel-Audiobook/1549146750"}, {"n": "365", "c": "link", "p": "detail_link", "e": 1, "t": "Maria Semple", "u": "/author/Maria-Semple/B001JSAT4E"}, {"n": "368", "c": "link", "p": "detail_link", "e": 1, "t": "Kathleen Wilhoite", "u": "/search"}]}, {"path": "/author/Sable-Sorensen/B0D9PJVXGV", "title": "Sable Sorensen – Audio Books, Best Sellers, Author Bio | Aud", "artifact": "p006_www_audible_com_author_Sable_Sorensen_B0D9PJVXGV", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "132", "c": "link", "p": "detail_link", "e": 1, "t": "Fury Bound", "u": "/pd/Fury-Bound-Audiobook/B0F9QQQ32H"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "138", "c": "link", "p": "detail_link", "e": 1, "t": "Avery Caris", "u": "/search"}, {"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "Gabriel Michael", "u": "/search"}, {"n": "140", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/search"}, {"n": "143", "c": "link", "p": "detail_link", "e": 1, "t": "The Wolves of Ruin", "u": "/series/The-Wolves-of-Ruin-Audiobooks/B0F998PTKH"}, {"n": "209", "c": "link", "p": "detail_link", "e": 1, "t": "Fury Bound", "u": "/pd/Fury-Bound-Audiobook/B0FBSFRHL9"}, {"n": "214", "c": "link", "p": "detail_link", "e": 1, "t": "Sable Sorensen", "u": "/author/Sable-Sorensen/B0D9PJVXGV"}, {"n": "217", "c": "link", "p": "detail_link", "e": 1, "t": "Avery Caris", "u": "/search"}, {"n": "218", "c": "link", "p": "detail_link", "e": 1, "t": "Gabriel Michael", "u": "/search"}, {"n": "221", "c": "link", "p": "detail_link", "e": 1, "t": "The Wolves of Ruin", "u": "/series/The-Wolves-of-Ruin-Audiobooks/B0F998PTKH"}]}, {"path": "/author/Tayari-Jones/B001IXTSWE", "title": "Tayari Jones – Audio Books, Best Sellers, Author Bio | Audib", "artifact": "p016_www_audible_com_author_Tayari_Jones_B001IXTSWE", "cands": [{"n": "15", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/audible/signinRedirect"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "222", "c": "link", "p": "detail_link", "e": 1, "t": "Kin: Oprah's Book Club", "u": "/pd/Kin-Oprahs-Book-Club-Audiobook/B0FSLJ7L9R"}, {"n": "227", "c": "link", "p": "detail_link", "e": 1, "t": "Tayari Jones", "u": "/author/Tayari-Jones/B001IXTSWE"}, {"n": "230", "c": "link", "p": "detail_link", "e": 1, "t": "Angel Pean", "u": "/search"}, {"n": "231", "c": "link", "p": "detail_link", "e": 1, "t": "Ashley J. Hobbs", "u": "/search"}, {"n": "291", "c": "link", "p": "detail_link", "e": 1, "t": "An American Marriage (Oprah’s Book Club)", "u": "/pd/An-American-Marriage-Oprahs-Book-Club-Audiobook/B078Z2TJ"}, {"n": "296", "c": "link", "p": "detail_link", "e": 1, "t": "Tayari Jones", "u": "/author/Tayari-Jones/B001IXTSWE"}, {"n": "299", "c": "link", "p": "detail_link", "e": 1, "t": "Sean Crisden", "u": "/search"}, {"n": "300", "c": "link", "p": "detail_link", "e": 1, "t": "Eisa Davis", "u": "/search"}, {"n": "360", "c": "link", "p": "detail_link", "e": 1, "t": "Dispossession", "u": "/pd/Dispossession-Audiobook/B08S5B25Y3"}, {"n": "363", "c": "link", "p": "detail_link", "e": 1, "t": "Tayari Jones", "u": "/author/Tayari-Jones/B001IXTSWE"}, {"n": "366", "c": "link", "p": "detail_link", "e": 1, "t": "Gabrielle Union", "u": "/search"}]}]}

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
Generate a QA suite for site 'audible' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

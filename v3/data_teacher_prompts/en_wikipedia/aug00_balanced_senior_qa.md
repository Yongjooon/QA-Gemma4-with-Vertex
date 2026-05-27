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
{"site": {"name": "Wikipedia, the free encyclopedia", "rootHost": "en.wikipedia.org", "analyzedPageCount": 5, "briefedPageCount": 5}, "pageGroups": [{"group": "misc", "count": 4, "examples": ["/wiki/Main_Page", "/wiki/Special:Random", "/wiki/Wikipedia:Contents"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/wiki/Main_Page", "/", "/wiki/Special:Random"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/wiki/Main_Page", "/", "/wiki/Special:Random"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/wiki/Main_Page", "/", "/wiki/Special:Random"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/wiki/Main_Page", "/", "/wiki/Special:Random"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc"], "representativePaths": ["/wiki/Special:Random", "/wiki/Portal:Current_events"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/wiki/Main_Page"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "deferredDynamicPatterns": ["dropdowns", "tabs-and-accordions"], "externalNavigationPatternCount": 0, "lowConfidencePatterns": ["search", "tabs-and-accordions"]}, "assertionVocabulary": ["dropdown_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["global-navigation", "dropdowns", "pagination", "detail-entry"], "e2e": [], "deferredDynamic": ["dropdowns", "tabs-and-accordions"], "authSensitive": [], "externalNavigation": [], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["search", "tabs-and-accordions"]}}

[ANALYSIS-SUMMARY]
{"host": "en.wikipedia.org", "n_total_pages": 5, "n_kept_pages": 5, "pages": [{"path": "/wiki/Portal:Current_events", "title": "Portal:Current events - Wikipedia", "artifact": "p004_en_wikipedia_org_wiki_Portal_Current_events", "cands": [{"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "19", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Search"}, {"n": "88", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Text"}, {"n": "108", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Width"}, {"n": "123", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Color"}, {"n": "1853", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "1855", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "1858", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "3"}, {"n": "1860", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "4"}, {"n": "1862", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "5"}, {"n": "1864", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "6"}, {"n": "34", "c": "login", "p": "auth_entry", "i": "high"}]}, {"path": "/", "title": "Wikipedia, the free encyclopedia", "artifact": "p001_en_wikipedia_org_", "cands": [{"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "19", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Search"}, {"n": "78", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Text"}, {"n": "97", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Width"}, {"n": "112", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Color"}, {"n": "68", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Tools"}, {"n": "862", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "346 languages"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "Wikipedia", "u": "/wiki/Wikipedia"}, {"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "free", "u": "/wiki/Free_content"}, {"n": "34", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "4", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "22", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/wiki/Main_Page", "title": "Wikipedia, the free encyclopedia", "artifact": "p002_en_wikipedia_org_wiki_Main_Page", "cands": [{"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "19", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Search"}, {"n": "78", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Text"}, {"n": "97", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Width"}, {"n": "112", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Color"}, {"n": "68", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Tools"}, {"n": "862", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "346 languages"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "Wikipedia", "u": "/wiki/Wikipedia"}, {"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "free", "u": "/wiki/Free_content"}, {"n": "34", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "4", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "22", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/wiki/Special:Random", "title": "Dasht-e Sachak - Wikipedia", "artifact": "p005_en_wikipedia_org_wiki_Special_Random", "cands": [{"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "19", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Search"}, {"n": "110", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Text"}, {"n": "129", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Width"}, {"n": "144", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Color"}, {"n": "235", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "73", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "2 languages"}, {"n": "100", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Tools"}, {"n": "34", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "4", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "22", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/wiki/Wikipedia:Contents", "title": "Wikipedia:Contents - Wikipedia", "artifact": "p003_en_wikipedia_org_wiki_Wikipedia_Contents", "cands": [{"n": "13", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "16", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "19", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Search"}, {"n": "142", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Text"}, {"n": "161", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Width"}, {"n": "176", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "Color"}, {"n": "105", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "47 languages"}, {"n": "34", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "4", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "22", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "109", "c": "nav", "p": "global_nav", "i": "medium"}]}]}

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
Generate a QA suite for site 'en_wikipedia' with augmentation: mix=balanced, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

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
{"site": {"name": "국세청", "rootHost": "www.nts.go.kr", "analyzedPageCount": 1, "briefedPageCount": 1}, "pageGroups": [{"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "deferredDynamicPatterns": ["carousels"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["carousels", "search"]}, "assertionVocabulary": ["page_title_changed", "slide_index_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": [], "regression": ["external-links", "global-navigation", "detail-entry", "pagination"], "e2e": [], "deferredDynamic": ["carousels"], "authSensitive": [], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["carousels", "search"]}}

[ANALYSIS-SUMMARY]
{"host": "www.nts.go.kr", "n_total_pages": 1, "n_kept_pages": 1, "pages": [{"path": "/", "title": "국세청", "artifact": "p001_www_nts_go_kr_", "cands": [{"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "71", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "26"}, {"n": "34", "c": "link", "p": "global_nav", "e": 1, "t": "알림·소식", "u": "/nts/na/ntt/selectNttList.do"}, {"n": "36", "c": "link", "p": "global_nav", "e": 1, "t": "국민소통", "u": "/nts/ad/cntnts/cntntsView.do"}, {"n": "38", "c": "link", "p": "global_nav", "e": 1, "t": "국세신고안내", "u": "/nts/cm/cntnts/cntntsView.do"}, {"n": "40", "c": "link", "p": "global_nav", "e": 1, "t": "국세정책/제도", "u": "/nts/cm/cntnts/cntntsView.do"}, {"n": "42", "c": "link", "p": "global_nav", "e": 1, "t": "정보공개", "u": "/nts/cm/cntnts/cntntsView.do"}, {"n": "304", "c": "link", "p": "detail_link", "e": 1, "t": "국립조세박물관", "u": "https://www.nts.go.kr/museum/main.do"}, {"n": "310", "c": "link", "p": "detail_link", "e": 1, "t": "납세자권익24", "u": "https://www.nts.go.kr/taxpayer_advocate/main.do"}, {"n": "312", "c": "link", "p": "detail_link", "e": 1, "t": "세무서식", "u": "https://www.nts.go.kr/nts/ad/nf/nltFormatApiList.do"}, {"n": "328", "c": "link", "p": "detail_link", "e": 1, "t": "글로벌최저한세 포털", "u": "https://www.nts.go.kr/gmt/main.do"}, {"n": "330", "c": "link", "p": "detail_link", "e": 1, "t": "지방청·세무서", "u": "/nts/taxSrch/taxSrchPage.do"}, {"n": "290", "c": "link", "p": "external_link", "e": 1, "t": "국가상징", "u": "https://www.mois.go.kr/frt/sub/popup/p_taegugki_banner/scree"}, {"n": "298", "c": "link", "p": "external_link", "e": 1, "t": "홈택스", "u": "https://www.hometax.go.kr"}]}]}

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
Generate a QA suite for site 'nts' with augmentation: mix=form_fill_heavy, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

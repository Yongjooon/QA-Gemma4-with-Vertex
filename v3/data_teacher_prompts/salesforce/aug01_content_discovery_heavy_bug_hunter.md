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
{"site": {"name": "Salesforce: 세계 최고의 AI CRM | Salesforce KR", "rootHost": "www.salesforce.com", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 14, "examples": ["/kr", "/kr/small-business/starter", "/kr/small-business/free-trial/starter-suite-v2"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/small-business/starter"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/small-business/starter"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/small-business/starter"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/small-business/starter"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/engineering-construction-real-estate"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/products"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "home"], "representativePaths": ["/kr", "/", "/kr/salesforce-on-salesforce"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/kr/engineering-construction-real-estate", "/kr/retail", "/kr/professional-services"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/kr/small-business/starter"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": false, "deferredDynamicPatterns": ["modals", "tabs-and-accordions", "dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["primary-cta", "tabs-and-accordions", "dropdowns"]}, "assertionVocabulary": ["dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["modals", "expand-more", "detail-entry", "global-navigation", "external-links"], "e2e": ["detail-entry"], "deferredDynamic": ["modals", "tabs-and-accordions", "dropdowns"], "authSensitive": [], "externalNavigation": ["external-links"], "contentDiscovery": ["expand-more", "detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["primary-cta", "tabs-and-accordions", "dropdowns"]}}

[ANALYSIS-SUMMARY]
{"host": "www.salesforce.com", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/", "title": "Salesforce: 세계 최고의 AI CRM | Salesforce KR", "artifact": "p001_www_salesforce_com_", "cands": [{"n": "75", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "Agentforce Help 체험하기", "u": "https://help.salesforce.com/s/"}, {"n": "73", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/salesforce-on-salesforce"}, {"n": "126", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/\t"}, {"n": "146", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/"}, {"n": "166", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/"}, {"n": "186", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/engineering-construction-real-"}, {"n": "206", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/"}, {"n": "226", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/professional-services/"}, {"n": "246", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/high-tech/"}, {"n": "266", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/manufacturing/"}, {"n": "299", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/sales/state-of-sales/"}, {"n": "311", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/marketing/resources/state-of-m"}, {"n": "323", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/analytics/state-of-data-and-an"}, {"n": "473", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/events/world-tour/korea/"}, {"n": "486", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/events/webinars"}]}, {"path": "/kr", "title": "Salesforce: 세계 최고의 AI CRM | Salesforce KR", "artifact": "p002_www_salesforce_com_kr", "cands": [{"n": "75", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "Agentforce Help 체험하기", "u": "https://help.salesforce.com/s/"}, {"n": "73", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/salesforce-on-salesforce"}, {"n": "126", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/\t"}, {"n": "146", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/"}, {"n": "166", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/"}, {"n": "186", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/engineering-construction-real-"}, {"n": "206", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/"}, {"n": "226", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/professional-services/"}, {"n": "246", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/high-tech/"}, {"n": "266", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/manufacturing/"}, {"n": "299", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/sales/state-of-sales/"}, {"n": "311", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/marketing/resources/state-of-m"}, {"n": "323", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/analytics/state-of-data-and-an"}, {"n": "473", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/events/world-tour/korea/"}, {"n": "486", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/events/webinars"}]}, {"path": "/kr/healthcare-life-sciences", "title": "최고의 의료 및 생명 과학 소프트웨어 | Salesforce KR", "artifact": "p012_www_salesforce_com_kr_healthcare_life_sciences", "cands": [{"n": "138", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/healt"}, {"n": "154", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/life-"}, {"n": "183", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/healt"}, {"n": "197", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/payer"}, {"n": "211", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/publi"}, {"n": "225", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/pharm"}, {"n": "239", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/healthcare-life-sciences/medte"}, {"n": "26", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기 (영문)", "u": "https://www.salesforce.com/kr/form/industries/healthcare/hea"}, {"n": "28", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "고객 사례집 다운받기", "u": "https://www.salesforce.com/kr/form/pdf/beauty-healthcare-cus"}, {"n": "289", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "스토리 읽기", "u": "https://www.salesforce.com/kr/customer-success-stories/airsm"}, {"n": "308", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "보고서 읽기", "u": "https://www.salesforce.com/kr/form/industries/healthcare/for"}, {"n": "320", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "가이드 다운로드", "u": "https://www.salesforce.com/kr/resources/articles/healthcare-"}, {"n": "332", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "보고서 읽기", "u": "https://www.salesforce.com/kr/resources/healthcare-life-scie"}, {"n": "344", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "보고서 읽기", "u": "https://www.salesforce.com/kr/resources/healthcare-life-scie"}, {"n": "348", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모든 리소스 보기", "u": "https://www.salesforce.com/kr/resources/healthcare-life-scie"}]}, {"path": "/kr/retail", "title": "최고의 리테일 CRM 솔루션 | Salesforce KR", "artifact": "p011_www_salesforce_com_kr_retail", "cands": [{"n": "25", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "문의하기", "u": "https://www.salesforce.com/kr/form/contact/contactme-industr"}, {"n": "164", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/cloud-pos/"}, {"n": "189", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/marketing-software/"}, {"n": "202", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/commerce-software/"}, {"n": "215", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/customer-service-softwa"}, {"n": "228", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/operations-software/"}, {"n": "241", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/b2b-wholesale-software/"}, {"n": "265", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/fashion-software/"}, {"n": "279", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/restaurant-software/"}, {"n": "293", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/grocery-convenience-sto"}, {"n": "307", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/retail/department-store-softwa"}, {"n": "333", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/media/advertising-sales-manage"}, {"n": "23", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/form/industries/salesforce-ret"}, {"n": "143", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Agentforce 살펴보기", "u": "https://www.salesforce.com/kr/retail/artificial-intelligence"}, {"n": "319", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "쇼핑 인사이트 본사 방문하기", "u": "https://www.salesforce.com/kr/retail/peak-holiday/"}]}, {"path": "/kr/professional-services", "title": "전문 서비스를 위한 최고의 CRM 소프트웨어 | Salesforce KR", "artifact": "p015_www_salesforce_com_kr_professional_services", "cands": [{"n": "23", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "문의하기", "u": "https://www.salesforce.com/kr/company/contact-us/"}, {"n": "132", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/professional-services/accounti"}, {"n": "146", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/professional-services/consulti"}, {"n": "160", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/professional-services/legal/"}, {"n": "174", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/professional-services/recruiti"}, {"n": "195", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/products/"}, {"n": "209", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/services/"}, {"n": "223", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/small-business/starter/"}, {"n": "245", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/ai-driven-s"}, {"n": "257", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/turbocharge"}, {"n": "269", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "보고서 읽기", "u": "https://www.salesforce.com/kr/form/pdf/hbr-transforming-cons"}, {"n": "281", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/mcdermott-w"}, {"n": "285", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모든 리소스 보기", "u": "https://www.salesforce.com/kr/blog/category/consulting-partn"}, {"n": "305", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "전화 요청", "u": "https://www.salesforce.com/kr/form/contact/contactme-industr"}, {"n": "380", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}]}, {"path": "/kr/financial-services", "title": "금융 서비스 소프트웨어 및 CRM | Salesforce KR", "artifact": "p010_www_salesforce_com_kr_financial_services", "cands": [{"n": "151", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/artificial-"}, {"n": "172", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/cloud/"}, {"n": "211", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/banking-sof"}, {"n": "225", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/credit-unio"}, {"n": "239", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/mortgage-so"}, {"n": "253", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/banking-sof"}, {"n": "279", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/insurance-a"}, {"n": "293", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/group-benef"}, {"n": "307", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/life-insura"}, {"n": "321", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/property-ca"}, {"n": "346", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/asset-manag"}, {"n": "360", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/financial-services/wealth-mana"}, {"n": "30", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/financial-services/demos/agent"}, {"n": "375", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "보고서 읽기", "u": "https://www.salesforce.com/kr/resources/research-reports/fin"}, {"n": "430", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "스토리 읽기", "u": "https://www.salesforce.com/resources/customer-stories/penfed"}]}, {"path": "/kr/education", "title": "Education Cloud CRM 소프트웨어 | Salesforce KR", "artifact": "p014_www_salesforce_com_kr_education", "cands": [{"n": "159", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/artificial-intellige"}, {"n": "186", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/recruitment-admissio"}, {"n": "199", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/student-success-soft"}, {"n": "212", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/advancement-software"}, {"n": "225", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/marketing-software/"}, {"n": "238", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/lifelong-learning-so"}, {"n": "265", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/k-12-software/"}, {"n": "283", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/education/cloud/"}, {"n": "311", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/agentforce/"}, {"n": "325", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/marketing/"}, {"n": "339", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/analytics/"}, {"n": "353", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/mulesoft/"}, {"n": "367", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/data/"}, {"n": "27", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/form/sfdo/edu/salesforce-for-e"}, {"n": "29", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "고등 교육 AI 플레이북 받기", "u": "https://www.salesforce.com/kr/form/sfdo/edu/transform-higher"}]}, {"path": "/kr/engineering-construction-real-estate", "title": "엔지니어링, 건설 및 부동산 CRM | Salesforce KR", "artifact": "p013_www_salesforce_com_kr_engineering_construction_real_estate", "cands": [{"n": "19", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "문의하기", "u": "https://www.salesforce.com/kr/form/contact/contactme-industr"}, {"n": "122", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/engineering-construction-real-"}, {"n": "136", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/engineering-construction-real-"}, {"n": "150", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/engineering-construction-real-"}, {"n": "171", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/products/"}, {"n": "185", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/services/"}, {"n": "199", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/small-business/starter/"}, {"n": "221", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/surpass-cus"}, {"n": "233", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/next-gen-re"}, {"n": "245", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/using-analy"}, {"n": "257", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "웨비나 보기", "u": "https://www.salesforce.com/kr/resources/webinars/redefining-"}, {"n": "261", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모든 리소스 보기", "u": "https://www.salesforce.com/kr/resources/engineering-construc"}, {"n": "281", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "전화 요청", "u": "https://www.salesforce.com/kr/form/contact/contactme-industr"}, {"n": "343", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}, {"n": "344", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "개인정보 보호처리방침", "u": "https://www.salesforce.com/kr/company/privacy/full-privacy/"}]}, {"path": "/kr/small-business/starter", "title": "Starter Suite CRM: 지금 무료로 체험해 보세요 | Salesforce KR", "artifact": "p004_www_salesforce_com_kr_small_business_starter", "cands": [{"n": "203", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/customer-stories/cloudfit-ai-d"}, {"n": "233", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/crm/free-crm/"}, {"n": "21", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/form/demo/small-business/smb-o"}, {"n": "66", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}, {"n": "96", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/pros"}, {"n": "104", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "주요 기능 비교", "u": "https://www.salesforce.com/kr/small-business/pricing/"}, {"n": "246", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}, {"n": "259", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/pros"}, {"n": "263", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모든 가격 보기", "u": "https://www.salesforce.com/kr/small-business/pricing/"}, {"n": "278", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Pro Suite 무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/pros"}, {"n": "282", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/small-business/demos/smb-overv"}, {"n": "331", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "인사이트 얻기", "u": "https://www.salesforce.com/kr/blog/smb-make-enterprise-level"}, {"n": "343", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "온디맨드 동영상 시청", "u": "https://www.salesforce.com/kr/events/webinars/get-ai-ready-b"}, {"n": "347", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모든 리소스 보기", "u": "https://www.salesforce.com/kr/blog/small-business/"}, {"n": "367", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료로 시작하기", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}]}, {"path": "/kr/small-business/pricing", "title": "Salesforce 소규모 비즈니스 요금제: 올인원 CRM 솔루션 | Salesforce KR", "artifact": "p005_www_salesforce_com_kr_small_business_pricing", "cands": [{"n": "364", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/small-business/starter/"}, {"n": "110", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}, {"n": "140", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 체험", "u": "https://www.salesforce.com/kr/small-business/free-trial/pros"}, {"n": "148", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "주요 기능 비교", "u": "https://www.salesforce.com/kr/small-business/pricing/"}, {"n": "360", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 시작", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}, {"n": "387", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "영업 살펴보기", "u": "https://www.salesforce.com/kr/sales/"}, {"n": "405", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "서비스 살펴보기", "u": "https://www.salesforce.com/kr/service/"}, {"n": "423", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "마케팅 살펴보기", "u": "https://www.salesforce.com/kr/marketing/"}, {"n": "441", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "상거래 살펴보기", "u": "https://www.salesforce.com/kr/commerce/"}, {"n": "472", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "https://www.salesforce.com/kr/services/success-plans/overvie"}, {"n": "497", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "https://www.salesforce.com/kr/services/success-plans/overvie"}, {"n": "522", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "https://www.salesforce.com/kr/services/success-plans/overvie"}, {"n": "546", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Professional Services 알아보기", "u": "https://www.salesforce.com/kr/services/professional-services"}, {"n": "581", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료로 시작하기", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}, {"n": "593", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "전화 요청", "u": "https://www.salesforce.com/kr/form/contact/contactme-smb/"}]}, {"path": "/kr/salesforce-on-salesforce", "title": "Salesforce on Salesforce | Salesforce KR", "artifact": "p008_www_salesforce_com_kr_salesforce_on_salesforce", "cands": [{"n": "140", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "더 알아보기", "u": "https://www.tableau.com/ko-kr/solutions/customer/tableau-age"}, {"n": "101", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/salesforce-stories/data-cloud-"}, {"n": "157", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "https://www.salesforce.com/kr/salesforce-stories/salesforceo"}, {"n": "178", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "자세히 알아보기", "u": "/kr/agentforce/agentic-enterprise/"}, {"n": "44", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "블로그 확인하기", "u": "https://www.salesforce.com/kr/blog/slackbot-my-learning-budd"}, {"n": "61", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 보러가기", "u": "https://www.salesforce.com/kr/blog/customer-zero-experience/"}, {"n": "124", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "더 알아보기", "u": "https://www.salesforce.com/kr/slack/agentforce-customer-zero"}, {"n": "192", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "이북 다운받기", "u": "/kr/form/pdf/the-agentic-wave/"}, {"n": "248", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "지금 시청하기", "u": "https://www.salesforce.com/kr/form/demo/salesforce-demo-c360"}, {"n": "261", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "상담 신청하기", "u": "https://www.salesforce.com/kr/company/contact-us/"}, {"n": "274", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "뉴스레터 구독 신청하기", "u": "https://www.salesforce.com/kr/form/other/newsletter-registra"}, {"n": "284", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}, {"n": "285", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "개인정보 보호처리방침", "u": "https://www.salesforce.com/kr/company/privacy/full-privacy/"}, {"n": "286", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 동의 관리자"}, {"n": "290", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}]}, {"path": "/kr/products", "title": "Salesforce 전체 제품 및 소프트웨어 제품군 | Salesforce KR", "artifact": "p009_www_salesforce_com_kr_products", "cands": [{"n": "100", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Slack 자세히 알아보기", "u": "https://www.salesforce.com/kr/Slack"}, {"n": "18", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "안내에 따라 둘러보기", "u": "https://www.salesforce.com/kr/products/demos/interactive-por"}, {"n": "22", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "제품으로 이동", "u": "https://www.salesforce.com/kr/products/"}, {"n": "51", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "모든 사례 살펴보기", "u": "https://www.salesforce.com/kr/customer-stories/"}, {"n": "102", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/form/demo/slack/"}, {"n": "119", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Agentforce로 구축하기", "u": "https://www.salesforce.com/kr/agentforce"}, {"n": "121", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/form/demo/slack/"}, {"n": "138", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Customer 360 살펴보기", "u": "https://www.salesforce.com/kr/products/what-is-customer-360/"}, {"n": "140", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "안내에 따라 둘러보기", "u": "https://www.salesforce.com/kr/products/demos/interactive-por"}, {"n": "160", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Data 360 살펴보기", "u": "https://www.salesforce.com/kr/data"}, {"n": "162", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "데모 보기", "u": "https://www.salesforce.com/kr/form/data/data-cloud-explainer"}, {"n": "178", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "제품 데모 보기", "u": "https://www.salesforce.com/kr/products/demos/"}, {"n": "300", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "무료 시작", "u": "https://www.salesforce.com/kr/small-business/free-trial/star"}, {"n": "446", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}, {"n": "447", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "개인정보 보호처리방침", "u": "https://www.salesforce.com/kr/company/privacy/full-privacy/"}]}, {"path": "/kr/events/world-tour/korea/register", "title": "에이전트포스 월드투어 코리아 2026 등록하기 – Agentforce World Tour | 세일즈포스 | ", "artifact": "p022_www_salesforce_com_kr_events_world_tour_korea_register", "cands": [{"n": "31", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "오프라인 무료 등록 신청"}, {"n": "52", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "온라인 무료 등록", "u": "https://www.salesforce.com/plus/experience/agentforce_world_"}, {"n": "87", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}, {"n": "88", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "개인정보 보호처리방침", "u": "https://www.salesforce.com/kr/company/privacy/full-privacy/"}, {"n": "89", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 동의 관리자"}, {"n": "93", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "온라인 컨퍼런스", "u": "https://www.salesforce.com/plus/experience/agentforce_world_"}, {"n": "84", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "85", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/kr/events/world-tour/korea", "title": "Agentforce World Tour Korea 2026 | Salesforce KR", "artifact": "p003_www_salesforce_com_kr_events_world_tour_korea", "cands": [{"n": "133", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "상세 어젠다 보기", "u": "/kr/events/world-tour/korea/agenda/"}, {"n": "209", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "온라인 무료 등록", "u": "https://www.salesforce.com/plus/experience/agentforce_world_"}, {"n": "215", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}, {"n": "216", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "개인정보 보호처리방침", "u": "https://www.salesforce.com/kr/company/privacy/full-privacy/"}, {"n": "217", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 동의 관리자"}, {"n": "221", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "24", "c": "login", "p": "auth_entry", "i": "high", "t": "무료 등록하기", "u": "/kr/events/world-tour/korea/register/"}, {"n": "212", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "213", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/kr/small-business/free-trial/starter-suite-v2", "title": "Starter Suite 무료 평가판: 시작하기 | Salesforce KR", "artifact": "p006_www_salesforce_com_kr_small_business_free_trial_starter_suite_v2", "cands": [{"n": "17", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "당사는 당사 웹 사이트와 귀하의 더 의미 있는 상호 작용을 위해 쿠키를 "}, {"n": "18", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "개인정보 보호처리방침", "u": "https://www.salesforce.com/kr/company/privacy/full-privacy/"}, {"n": "19", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 동의 관리자"}, {"n": "23", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "14", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high"}]}]}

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
Generate a QA suite for site 'salesforce' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

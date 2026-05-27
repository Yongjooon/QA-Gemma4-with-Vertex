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
{"site": {"name": "Figma | 협업을 위한 인터페이스 디자인 도구", "rootHost": "www.figma.com", "analyzedPageCount": 21, "briefedPageCount": 21}, "pageGroups": [{"group": "misc", "count": 20, "examples": ["/ko-kr/dev-mode", "/ko-kr", "/ko-kr/figjam"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/ko-kr/dev-mode", "/", "/ko-kr"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/ko-kr/dev-mode", "/", "/ko-kr"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/ko-kr/dev-mode", "/", "/ko-kr"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/ko-kr/dev-mode", "/", "/ko-kr"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/ko-kr/dev-mode", "/ko-kr/draw", "/ko-kr/ai"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/ko-kr/dev-mode", "/ko-kr/buzz", "/ko-kr/sites"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/ko-kr/dev-mode", "/ko-kr/draw", "/ko-kr/buzz"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/ko-kr", "/", "/ko-kr/figjam"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/ko-kr/ai", "/ko-kr/sites", "/ko-kr/release-notes"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/ko-kr/release-notes"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "downloads", "type": "navigation", "subtype": "download_link", "description": "Direct file downloads (pdf/zip/hwp/etc.).", "representativePageGroups": ["misc"], "representativePaths": ["/ko-kr/downloads"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["download_started"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["modals", "dropdowns", "tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["dropdowns", "primary-cta"]}, "assertionVocabulary": ["auth_redirected", "download_started", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["modals", "global-navigation", "footer-navigation", "detail-entry", "external-links"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["modals", "dropdowns", "tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more", "downloads"], "reviewFirst": [], "needsBriefRecheck": ["dropdowns", "primary-cta"]}}

[ANALYSIS-SUMMARY]
{"host": "www.figma.com", "n_total_pages": 21, "n_kept_pages": 15, "pages": [{"path": "/ko-kr/dev-mode", "title": "Dev Mode: 디자인에서 개발까지 | Figma", "artifact": "p004_www_figma_com_ko_kr_dev_mode", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "628", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "307", "c": "link", "p": "detail_link", "e": 1, "t": "기사 보기", "u": "https://www.figma.com/blog/everything-you-need-to-know-about"}, {"n": "316", "c": "link", "p": "detail_link", "e": 1, "t": "기사 보기", "u": "https://www.figma.com/blog/5-things-designers-need-to-know-f"}, {"n": "325", "c": "link", "p": "detail_link", "e": 1, "t": "플러그인 살펴보기", "u": "/community"}, {"n": "162", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/15023193382935-Compare"}, {"n": "171", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/22012921621015-Guide-t"}, {"n": "180", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/23919923330455-Dev-Mod"}, {"n": "189", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/15023121296151-Figma-f"}]}, {"path": "/ko-kr/ai", "title": "Figma AI: Figma AI가 열어주는 나만의 창의력", "artifact": "p011_www_figma_com_ko_kr_ai", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "346", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma의 AI 기능은 어디에서 찾을 수 있나요?"}, {"n": "351", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma의 AI 기능은 누가 액세스할 수 있나요?"}, {"n": "356", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "AI 크레딧은 어떤 방식으로 적용되나요?"}, {"n": "361", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma는 AI 저작권 보호를 제공하나요?"}, {"n": "366", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma의 AI 정책에 대한 자세한 내용은 어디에서 확인할 수 있나요?"}, {"n": "371", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma의 AI 기능은 무엇을 기반으로 하나요?"}, {"n": "376", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "AI 크레딧은 어떤 방식으로 적용되나요?"}, {"n": "662", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}]}, {"path": "/ko-kr/ux-design-tool", "title": "무료 온라인 UX 디자인 도구 및 UX 소프트웨어 | Figma", "artifact": "p017_www_figma_com_ko_kr_ux_design_tool", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "231", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma란?"}, {"n": "236", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "UX 디자인이란 무엇이며 왜 중요한가요?"}, {"n": "241", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "UX 디자인 원칙과 모범 사례에 대한 자세한 내용은 어디에서 확인할 수 "}, {"n": "531", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Figma Community 살펴보기", "u": "https://www.figma.com/community"}, {"n": "202", "c": "link", "p": "detail_link", "e": 1, "t": "가이드 보기", "u": "https://www.figma.com/blog/design-critiques-at-figma/"}, {"n": "211", "c": "link", "p": "detail_link", "e": 1, "t": "기사 보기", "u": "https://www.figma.com/blog/crop-ready-four-life-program-ux-d"}, {"n": "220", "c": "link", "p": "detail_link", "e": 1, "t": "가이드 보기", "u": "https://www.figma.com/blog/an-insiders-guide-to-a-seamless-f"}]}, {"path": "/ko-kr/design-systems", "title": "팀을 위한 온라인 디자인 시스템 소프트웨어 | Figma", "artifact": "p015_www_figma_com_ko_kr_design_systems", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "246", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma란?"}, {"n": "251", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "디자인 시스템이란 무엇이며 어떻게 만들 수 있나요?"}, {"n": "256", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "디자인 시스템의 예로는 어떤 것이 있나요?"}, {"n": "546", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "183", "c": "link", "p": "detail_link", "e": 1, "t": "가이드 보기", "u": "https://www.figma.com/plugin-docs/working-with-variables/"}, {"n": "235", "c": "link", "p": "detail_link", "e": 1, "t": "가이드 보기", "u": "https://www.figma.com/best-practices/make-the-most-of-design"}, {"n": "165", "c": "link", "p": "external_link", "e": 1, "t": "변수 시작하기", "u": "https://help.figma.com/hc/ko/articles/15339657135383-Guide-t"}, {"n": "174", "c": "link", "p": "external_link", "e": 1, "t": "컴포넌트 속성 살펴보기", "u": "https://help.figma.com/hc/ko/articles/5579474826519-Explore-"}]}, {"path": "/ko-kr/web-design", "title": "팀을 위한 무료 온라인 웹 디자인 도구 | Figma", "artifact": "p018_www_figma_com_ko_kr_web_design", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "236", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma란?"}, {"n": "241", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "웹 디자인이란?"}, {"n": "246", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "웹 디자인은 어떻게 배울 수 있나요?"}, {"n": "536", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "153", "c": "link", "p": "detail_link", "e": 1, "t": "Figma Community 둘러보기", "u": "https://www.figma.com/community"}, {"n": "180", "c": "link", "p": "detail_link", "e": 1, "t": "개발 모드 살펴보기", "u": "https://www.figma.com/ko-kr/dev-mode/"}, {"n": "207", "c": "link", "p": "detail_link", "e": 1, "t": "기사 보기", "u": "https://www.figma.com/blog/figma-on-figma-how-we-built-figma"}, {"n": "216", "c": "link", "p": "detail_link", "e": 1, "t": "Figma Community 살펴보기", "u": "https://www.figma.com/community/tag/web"}]}, {"path": "/ko-kr/downloads", "title": "Figma 다운로드 | 데스크톱 및 모바일용 웹 디자인 앱", "artifact": "p013_www_figma_com_ko_kr_downloads", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "413", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "116", "c": "link", "p": "download_link", "e": 1, "t": "macOS 설치 프로그램", "u": "https://desktop.figma.com/agent/mac/InstallFigmaAgent.dmg"}, {"n": "118", "c": "link", "p": "download_link", "e": 1, "t": "Windows 설치 프로그램", "u": "https://desktop.figma.com/agent/win/InstallFigmaAgent.exe"}, {"n": "90", "c": "link", "p": "detail_link", "e": 1, "t": "macOS용 데스크톱 앱", "u": "/download/desktop/mac"}, {"n": "92", "c": "link", "p": "detail_link", "e": 1, "t": "Windows용 데스크톱 앱", "u": "/download/desktop/win"}, {"n": "94", "c": "link", "p": "detail_link", "e": 1, "t": "Windows Arm용 데스크톱 앱", "u": "/download/desktop/win-arm"}, {"n": "96", "c": "link", "p": "external_link", "e": 1, "t": "여기에서 베타 앱 다운로드", "u": "https://help.figma.com/hc/ko/articles/5601429983767"}, {"n": "104", "c": "link", "p": "external_link", "e": 1, "t": "iOS용 Figma", "u": "https://itunes.apple.com/app/figma-mirror/id1152747299"}]}, {"path": "/ko-kr/prototyping", "title": "무료 프로토타입 제작 도구: 인터랙티브 프로토타입 디자인 제작하기 | Figma", "artifact": "p016_www_figma_com_ko_kr_prototyping", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "238", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Figma란?"}, {"n": "243", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "프로토타입 제작이란?"}, {"n": "248", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "디자인에서 프로토타입 제작의 목적은 무엇인가요?"}, {"n": "538", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "218", "c": "link", "p": "detail_link", "e": 1, "t": "기사 보기", "u": "https://www.figma.com/blog/why-cultivating-a-prototyping-cul"}, {"n": "227", "c": "link", "p": "detail_link", "e": 1, "t": "팁과 비법 살펴보기", "u": "https://www.figma.com/best-practices/five-ways-to-improve-yo"}, {"n": "152", "c": "link", "p": "external_link", "e": 1, "t": "예시 살펴보기", "u": "https://help.figma.com/hc/ko/articles/17146044893591-Advance"}, {"n": "162", "c": "link", "p": "external_link", "e": 1, "t": "스마트 애니메이션 알아보기", "u": "https://help.figma.com/hc/ko/articles/360039818874-Smart-ani"}]}, {"path": "/ko-kr/figjam/agile-workflows", "title": "애자일 업무 흐름 도구 및 온라인 스크럼 보드 | Figma가 제작한 FigJam", "artifact": "p021_www_figma_com_ko_kr_figjam_agile_workflows", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "261", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "왜 프로젝트 관리 도구 대신 FigJam에서 애자일 업무 흐름 방식을 수"}, {"n": "266", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "애자일 및 스크럼 업무 흐름을 실행하는 것 외에 FigJam으로 또 어떤"}, {"n": "271", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "FigJam의 가격은 다른 온라인 화이트보드 도구와 비교하여 얼마인가요?"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "137", "c": "link", "p": "detail_link", "e": 1, "t": "Asana", "u": "https://www.figma.com/asana-for-figma/"}, {"n": "138", "c": "link", "p": "detail_link", "e": 1, "t": "Jira", "u": "https://www.figma.com/jira-for-figma/"}, {"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "Github", "u": "https://www.figma.com/github-for-figjam/"}, {"n": "146", "c": "link", "p": "detail_link", "e": 1, "t": "템플릿", "u": "https://www.figma.com/ko-kr/templates/"}, {"n": "287", "c": "link", "p": "expand_more", "e": 1, "t": "자세히 알아보기", "u": "https://www.figma.com/ko-kr/figjam/diagramming-tool/"}]}, {"path": "/ko-kr/buzz", "title": "Figma Buzz: 온브랜드 에셋을 빠르게 만들고 공유하세요", "artifact": "p008_www_figma_com_ko_kr_buzz", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "576", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "278", "c": "link", "p": "detail_link", "e": 1, "t": "더 알아보기", "u": "/community/plugins"}, {"n": "181", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31271733056023"}, {"n": "190", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31271664997911"}, {"n": "233", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31271824185623"}, {"n": "242", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31271693614487"}, {"n": "251", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31434032783383"}, {"n": "260", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/24004542669463-Make-an"}]}, {"path": "/", "title": "Figma | 협업을 위한 인터페이스 디자인 도구", "artifact": "p001_www_figma_com_", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "180", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "프롬프트"}, {"n": "181", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "디자인"}, {"n": "182", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "그리기"}, {"n": "183", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "개발"}, {"n": "184", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "게시"}, {"n": "185", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "홍보"}, {"n": "186", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "협업"}, {"n": "187", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "프레젠테이션"}]}, {"path": "/ko-kr", "title": "Figma | 협업을 위한 인터페이스 디자인 도구", "artifact": "p002_www_figma_com_ko_kr", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "182", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "프롬프트"}, {"n": "183", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "디자인"}, {"n": "184", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "그리기"}, {"n": "185", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "개발"}, {"n": "186", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "게시"}, {"n": "187", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "홍보"}, {"n": "188", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "협업"}, {"n": "189", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "프레젠테이션"}]}, {"path": "/ko-kr/wireframe-tool", "title": "팀을 위한 무료 온라인 와이어프레임 도구 | Figma", "artifact": "p019_www_figma_com_ko_kr_wireframe_tool", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "511", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "154", "c": "link", "p": "detail_link", "e": 1, "t": "템플릿 살펴보기", "u": "https://www.figma.com/community/tag/wireframe"}, {"n": "214", "c": "link", "p": "detail_link", "e": 1, "t": "더 알아보기", "u": "https://www.figma.com/blog/how-to-wireframe/"}, {"n": "223", "c": "link", "p": "detail_link", "e": 1, "t": "키트 살펴보기", "u": "https://www.figma.com/ko-kr/templates/wireframe-kits/"}, {"n": "173", "c": "link", "p": "external_link", "e": 1, "t": "앱 다운로드", "u": "https://apps.apple.com/us/app/figjam-whiteboard-draw/id64436"}, {"n": "205", "c": "link", "p": "external_link", "e": 1, "t": "비디오 보기", "u": "https://www.youtube.com/watch"}, {"n": "164", "c": "link", "p": "expand_more", "e": 1, "t": "프로토타입 제작 자세히 알아보기", "u": "https://www.figma.com/ko-kr/prototyping/"}, {"n": "106", "c": "login", "p": "auth_entry", "i": "high", "t": "페이지에 아이디어를 담아보세요"}]}, {"path": "/ko-kr/design", "title": "웹사이트, 제품 디자인 등을 위한 무료 디자인 도구 | Figma", "artifact": "p003_www_figma_com_ko_kr_design", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "631", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "265", "c": "link", "p": "detail_link", "e": 1, "t": "플러그인 및 위젯 살펴보기", "u": "https://www.figma.com/community/plugins"}, {"n": "274", "c": "link", "p": "detail_link", "e": 1, "t": "통합", "u": "https://www.figma.com/product-integrations/"}, {"n": "283", "c": "link", "p": "detail_link", "e": 1, "t": "모든 템플릿 및 파일 보기", "u": "https://www.figma.com/ko-kr/templates/"}, {"n": "310", "c": "link", "p": "detail_link", "e": 1, "t": "FigJam 시작하기", "u": "https://www.figma.com/ko-kr/figjam/"}, {"n": "319", "c": "link", "p": "detail_link", "e": 1, "t": "프로토타입 제작 시작하기", "u": "https://www.figma.com/ko-kr/prototyping/"}, {"n": "328", "c": "link", "p": "detail_link", "e": 1, "t": "Dev Mode 살펴보기", "u": "https://www.figma.com/ko-kr/dev-mode/"}, {"n": "2", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/ko-kr/draw", "title": "Figma Draw: 일러스트레이션 및 비주얼 디자인을 위한 창작 도구", "artifact": "p007_www_figma_com_ko_kr_draw", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "503", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "116", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31440438150935"}, {"n": "125", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/360041488473-Apply-sha"}, {"n": "134", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/360049283914-Apply-and"}, {"n": "143", "c": "link", "p": "external_link", "e": 1, "t": "더 알아보기", "u": "https://help.figma.com/hc/ko/articles/360039957634-Edit-vect"}, {"n": "174", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/360039956434-Guide-to-"}, {"n": "183", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.figma.com/hc/ko/articles/31440427042839"}, {"n": "2", "c": "modal", "p": "modal_open", "i": "high"}]}, {"path": "/ko-kr/release-notes", "title": "Figma 제품 뉴스 및 릴리즈 노트", "artifact": "p014_www_figma_com_ko_kr_release_notes", "cands": [{"n": "63", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "641", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "6", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 설정"}, {"n": "11", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "모든 쿠키 허용"}, {"n": "15", "c": "modal", "p": "modal_open", "i": "high", "e": 1, "t": "쿠키 허용 안 함"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "솔루션"}, {"n": "48", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "커뮤니티"}, {"n": "54", "c": "nav", "p": "global_nav", "i": "medium", "e": 1, "t": "리소스"}, {"n": "126", "c": "link", "p": "detail_link", "e": 1, "t": "지금 바로 새로운 업무 흐름을 탐색하고 Figma Weave를 시작해 보", "u": "https://www.figma.com/community/weave"}, {"n": "187", "c": "link", "p": "detail_link", "e": 1, "t": "Make 키트가 어떻게 모든 프로토타입에 디자인 시스템을 적용하는지 살펴", "u": "https://www.figma.com/blog/introducing-make-kits-and-make-at"}, {"n": "225", "c": "link", "p": "detail_link", "e": 1, "t": "Make 첨부 파일이 실제 프로젝트 컨텍스트를 작업에 어떻게 녹여내는지 ", "u": "https://www.figma.com/blog/introducing-make-kits-and-make-at"}, {"n": "128", "c": "link", "p": "external_link", "e": 1, "t": "지원 센터", "u": "https://help.figma.com/hc/ko/articles/35965787376919-Figma-W"}, {"n": "352", "c": "link", "p": "expand_more", "e": 1, "t": "에이전트를 사용하여 디자인 시스템을 Figma 캔버스에서 직접 구축하는 ", "u": "https://www.figma.com/blog/the-figma-canvas-is-now-open-to-a"}, {"n": "83", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "90", "c": "button", "p": "primary_cta", "i": "high"}]}]}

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
Generate a QA suite for site 'figma' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

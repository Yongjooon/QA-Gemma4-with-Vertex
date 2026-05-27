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
{"site": {"name": "LinkedIn 로그인 또는 회원 가입", "rootHost": "www.linkedin.com", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 13, "examples": ["/learning/search", "/legal/cookie-policy", "/top-content"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "support", "count": 1, "examples": ["/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy"]}], "functionalPatterns": [{"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home", "support"], "representativePaths": ["/learning/search", "/", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "support", "home"], "representativePaths": ["/legal/cookie-policy", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy", "/"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/legal/cookie-policy", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy", "/top-content"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/legal/cookie-policy", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy", "/top-content"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/learning/search", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy", "/jobs/search"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "support"], "representativePaths": ["/legal/cookie-policy", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "support"], "representativePaths": ["/login/ko", "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/legal/user-agreement", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/legal/privacy-policy"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["support"], "representativePaths": ["/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/legal/cookie-policy"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns", "tabs-and-accordions", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["dropdowns", "search", "primary-cta", "modals"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry", "global-navigation"], "regression": ["global-navigation", "detail-entry", "external-links", "expand-more", "tabs-and-accordions"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["dropdowns", "tabs-and-accordions", "modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["dropdowns", "search", "primary-cta", "modals"]}}

[ANALYSIS-SUMMARY]
{"host": "www.linkedin.com", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/jobs/search", "title": "미국 채용공고 4,267,000+", "artifact": "p007_www_linkedin_com_jobs_search", "cands": [{"n": "45", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/login"}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "25", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "34", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "40", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "41", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "110", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "114", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "115", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "Administrative Business Partner"}, {"n": "116", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "118", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "119", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "미국 뉴욕 뉴욕"}, {"n": "120", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "1시간 전"}]}, {"path": "/learning/search", "title": "LinkedIn Learning의 학습 자료와 튜토리얼", "artifact": "p006_www_linkedin_com_learning_search", "cands": [{"n": "29", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/learning-login/"}, {"n": "12", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "19", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "20", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "22", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "23", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "24", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "81", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "87", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "89", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "90", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "91", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "33초"}, {"n": "92", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "93", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "적응성이 중요한 이유"}, {"n": "94", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "- 변화와 불확실함에 적응할 수 있는 직원이 되는 방법"}]}, {"path": "/top-content", "title": "LinkedIn의 인기 콘텐츠", "artifact": "p005_www_linkedin_com_top_content", "cands": [{"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "67", "c": "link", "p": "detail_link", "e": 1, "t": "Tips for Managing Stressors with Mental ", "u": "https://www.linkedin.com/top-content/training-development/mi"}, {"n": "69", "c": "link", "p": "detail_link", "e": 1, "t": "How to Navigate Difficult Conversations ", "u": "https://www.linkedin.com/top-content/communication/managing-"}, {"n": "71", "c": "link", "p": "detail_link", "e": 1, "t": "Top Emerging AI Use Cases and Their Capa", "u": "https://www.linkedin.com/top-content/innovation/ai-trends-an"}, {"n": "74", "c": "link", "p": "detail_link", "e": 1, "t": "How Leaders Foster Psychological Safety", "u": "https://www.linkedin.com/top-content/employee-experience/men"}, {"n": "76", "c": "link", "p": "detail_link", "e": 1, "t": "Tips for Curating a Professional Network", "u": "https://www.linkedin.com/top-content/career/building-profess"}, {"n": "78", "c": "link", "p": "detail_link", "e": 1, "t": "Tips for Strategic Career Planning", "u": "https://www.linkedin.com/top-content/career/career-path-deve"}, {"n": "81", "c": "link", "p": "detail_link", "e": 1, "t": "How to Find the Right Mentor for Your Ca", "u": "https://www.linkedin.com/top-content/career/mentorship-coach"}, {"n": "85", "c": "link", "p": "detail_link", "e": 1, "t": "How to Set Priorities as a Leader", "u": "https://www.linkedin.com/top-content/leadership/strategic-de"}, {"n": "95", "c": "link", "p": "detail_link", "e": 1, "t": "Career", "u": "https://www.linkedin.com/top-content/career/"}, {"n": "98", "c": "link", "p": "detail_link", "e": 1, "t": "Career Advancement Tips", "u": "https://www.linkedin.com/top-content/career/career-advanceme"}, {"n": "102", "c": "link", "p": "detail_link", "e": 1, "t": "Training & Development", "u": "https://www.linkedin.com/top-content/training-development/"}, {"n": "105", "c": "link", "p": "detail_link", "e": 1, "t": "Mindset Development Tips", "u": "https://www.linkedin.com/top-content/training-development/mi"}, {"n": "109", "c": "link", "p": "detail_link", "e": 1, "t": "Innovation", "u": "https://www.linkedin.com/top-content/innovation/"}, {"n": "112", "c": "link", "p": "detail_link", "e": 1, "t": "AI Trends and Innovations", "u": "https://www.linkedin.com/top-content/innovation/ai-trends-an"}]}, {"path": "/", "title": "LinkedIn 로그인 또는 회원 가입", "artifact": "p001_www_linkedin_com_", "cands": [{"n": "58", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/login/ko"}, {"n": "195", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://www.linkedin.com/signup"}, {"n": "112", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "더보기"}, {"n": "86", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Career", "u": "https://www.linkedin.com/top-content/career/"}, {"n": "87", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Productivity", "u": "https://www.linkedin.com/top-content/productivity/"}, {"n": "88", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Finance", "u": "https://www.linkedin.com/top-content/finance/"}, {"n": "89", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Soft Skills & Emotional Intelligence", "u": "https://www.linkedin.com/top-content/soft-skills-emotional-i"}, {"n": "90", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Project Management", "u": "https://www.linkedin.com/top-content/project-management/"}, {"n": "91", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Education", "u": "https://www.linkedin.com/top-content/education/"}, {"n": "92", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Technology", "u": "https://www.linkedin.com/top-content/technology/"}, {"n": "93", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Leadership", "u": "https://www.linkedin.com/top-content/leadership/"}, {"n": "94", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Ecommerce", "u": "https://www.linkedin.com/top-content/ecommerce/"}, {"n": "95", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "모두 표시", "u": "https://www.linkedin.com/top-content/"}, {"n": "102", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "공학", "u": "https://www.linkedin.com/jobs/engineering-jobs-화곡1동"}, {"n": "103", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "사업개발", "u": "https://www.linkedin.com/jobs/business-development-jobs-화곡1동"}]}, {"path": "/legal/user-agreement", "title": "User Agreement | LinkedIn", "artifact": "p002_www_linkedin_com_legal_user_agreement", "cands": [{"n": "57", "c": "link", "p": "detail_link", "e": 1, "t": "Effective on November 3, 2025", "u": "https://www.linkedin.com/help/linkedin/answer/a1341216/updat"}, {"n": "113", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "114", "c": "link", "p": "detail_link", "e": 1, "t": "Cookie Policy", "u": "https://www.linkedin.com/legal/cookie-policy"}, {"n": "115", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "235", "c": "link", "p": "detail_link", "e": 1, "t": "Professional Community Policies", "u": "https://www.linkedin.com/legal/professional-community-polici"}, {"n": "268", "c": "link", "p": "detail_link", "e": 1, "t": "additional terms", "u": "https://www.linkedin.com/legal/pop/terms-for-paid-services"}, {"n": "274", "c": "link", "p": "detail_link", "e": 1, "t": "cancel or suspend", "u": "https://www.linkedin.com/help/linkedin/answer/50"}, {"n": "277", "c": "link", "p": "detail_link", "e": 1, "t": "refund policy", "u": "https://www.linkedin.com/help/linkedin/answer/5704"}, {"n": "280", "c": "link", "p": "detail_link", "e": 1, "t": "Purchase History", "u": "https://www.linkedin.com/payments/purchasehistory"}, {"n": "300", "c": "link", "p": "detail_link", "e": 1, "t": "control and limit", "u": "https://www.linkedin.com/help/linkedin/answer/67"}, {"n": "353", "c": "link", "p": "detail_link", "e": 1, "t": "content", "u": "https://www.linkedin.com/legal/user-agreement"}, {"n": "355", "c": "link", "p": "detail_link", "e": 1, "t": "Affiliates", "u": "https://www.linkedin.com/legal/user-agreement"}, {"n": "360", "c": "link", "p": "detail_link", "e": 1, "t": "social actions", "u": "https://www.linkedin.com/legal/user-agreement"}, {"n": "382", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}]}, {"path": "/legal/cookie-policy", "title": "Cookie Policy | LinkedIn", "artifact": "p004_www_linkedin_com_legal_cookie_policy", "cands": [{"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "73", "c": "link", "p": "detail_link", "e": 1, "t": "tags", "u": "https://www.linkedin.com/help/linkedin/answer/65521"}, {"n": "89", "c": "link", "p": "detail_link", "e": 1, "t": "cookie tables", "u": "https://www.linkedin.com/legal/l/cookie-table"}, {"n": "135", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "145", "c": "link", "p": "detail_link", "e": 1, "t": "Sections 1.4 and 2.4 of the Privacy Poli", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "148", "c": "link", "p": "detail_link", "e": 1, "t": "Section 1.4", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "149", "c": "link", "p": "detail_link", "e": 1, "t": "Designated Countries", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "152", "c": "link", "p": "detail_link", "e": 1, "t": "Section 1.4 of the Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Section 2.4 of the Privacy Policy", "u": "https://www.linkedin.com/legal/privacy-policy"}, {"n": "177", "c": "link", "p": "detail_link", "e": 1, "t": "here", "u": "https://www.linkedin.com/psettings/advertising"}, {"n": "179", "c": "link", "p": "detail_link", "e": 1, "t": "here", "u": "https://www.linkedin.com/psettings/guest-controls/retargetin"}, {"n": "169", "c": "link", "p": "support_entry", "e": 1, "t": "LinkedIn’s Help Center", "u": "https://www.linkedin.com/help/linkedin/answer/83251"}, {"n": "14", "c": "link", "p": "external_link", "e": 1, "t": "User Agreement", "u": "https://linkedin.com/legal/user-agreement"}, {"n": "22", "c": "link", "p": "external_link", "e": 1, "t": "Privacy Policy", "u": "https://linkedin.com/legal/privacy-policy"}, {"n": "26", "c": "link", "p": "external_link", "e": 1, "t": "Professional Community Policies", "u": "https://linkedin.com/legal/professional-community-policies"}]}, {"path": "/help/linkedin/answer/a1341216/updates-to-user-agreement-and-privacy-policy", "title": "사용자약관 및 개인정보 처리방침 업데이트 | LinkedIn 고객센터", "artifact": "p020_www_linkedin_com_help_linkedin_answer_a1341216_updates_to_user_agreeme", "cands": [{"n": "40", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/checkpoint/lg/login"}, {"n": "4", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "내용으로 가기"}, {"n": "5", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "검색으로 가기"}, {"n": "97", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "네"}, {"n": "98", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "아니요"}, {"n": "138", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "이용약관"}, {"n": "25", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "27", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "29", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "33", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "70", "c": "link", "p": "detail_link", "e": 1, "t": "유럽 지역 개인정보보호 고지", "u": "https://www.linkedin.com/legal/privacy/eu"}, {"n": "73", "c": "link", "p": "detail_link", "e": 1, "t": "사용자약관", "u": "https://www.linkedin.com/legal/preview/user-agreement "}, {"n": "74", "c": "link", "p": "detail_link", "e": 1, "t": "개인정보 처리방침", "u": "https://www.linkedin.com/legal/preview/privacy-policy"}, {"n": "91", "c": "link", "p": "external_link", "e": 1, "t": "SlideShare 사업에 대한 언급 제거", "u": "https://news.linkedin.com/2020/august/digital-library-leader"}, {"n": "67", "c": "login", "p": "auth_entry", "i": "high", "t": "자세히 보기", "u": "https://account.microsoft.com/privacy/ad-settings/signedout"}]}, {"path": "/legal/privacy-policy", "title": "LinkedIn Privacy Policy", "artifact": "p003_www_linkedin_com_legal_privacy_policy", "cands": [{"n": "69", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "Key Terms"}, {"n": "415", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "Key Terms"}, {"n": "668", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "Key Terms"}, {"n": "1032", "c": "button", "p": "accordion_toggle", "i": "high", "e": 1, "t": "Key Terms"}, {"n": "58", "c": "link", "p": "detail_link", "e": 1, "t": "Effective November 3, 2025", "u": "https://www.linkedin.com/help/linkedin/answer/a1341216/updat"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Cookie Policy", "u": "https://www.linkedin.com/legal/cookie-policy"}, {"n": "116", "c": "link", "p": "detail_link", "e": 1, "t": "European Regional Privacy Notice", "u": "https://www.linkedin.com/legal/privacy/eu"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "California Privacy Disclosure", "u": "https://www.linkedin.com/legal/california-privacy-disclosure"}, {"n": "162", "c": "login", "p": "auth_entry", "i": "high", "t": "close your account.", "u": "https://www.linkedin.com/help/linkedin/answer/63"}, {"n": "201", "c": "login", "p": "auth_entry", "i": "high", "t": "Profile"}, {"n": "440", "c": "login", "p": "auth_entry", "i": "high", "t": "here", "u": "https://www.linkedin.com/blog/member/trust-and-safety/respon"}, {"n": "692", "c": "login", "p": "auth_entry", "i": "high", "t": "Profile"}, {"n": "883", "c": "login", "p": "auth_entry", "i": "high", "t": "profile", "u": "https://www.linkedin.com/profile/edit"}, {"n": "903", "c": "login", "p": "auth_entry", "i": "high", "t": "4.3 Account Closure"}, {"n": "142", "c": "login", "p": "auth_entry", "i": "high", "t": "As a Visitor or Member of our Services, "}]}, {"path": "/login/ko", "title": "LinkedIn 로그인, 로그인 | LinkedIn", "artifact": "p009_www_linkedin_com_login_ko", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "95", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "29", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입"}, {"n": "42", "c": "login", "p": "auth_entry", "i": "high", "t": "Microsoft 계정으로 로그인"}, {"n": "48", "c": "login", "p": "auth_entry", "i": "high", "t": "애플 계정으로 로그인"}, {"n": "74", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호"}, {"n": "85", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호를 잊으셨나요?"}, {"n": "92", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인 상태 유지"}, {"n": "37", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "43", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "78", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "93", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "113", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "27", "c": "login", "p": "auth_entry", "i": "high", "u": "/signup/cold-join/"}, {"n": "70", "c": "login", "p": "auth_entry", "i": "high"}]}, {"path": "/top-content/career", "title": "LinkedIn 회원의 인기 Career 콘텐츠", "artifact": "p011_www_linkedin_com_top_content_career", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입", "u": "https://www.linkedin.com/signup/cold-join"}, {"n": "105", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 16", "u": "https://www.linkedin.com/uas/login"}, {"n": "157", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 82", "u": "https://www.linkedin.com/uas/login"}, {"n": "211", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 97", "u": "https://www.linkedin.com/uas/login"}, {"n": "267", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 403", "u": "https://www.linkedin.com/uas/login"}, {"n": "305", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 31", "u": "https://www.linkedin.com/uas/login"}, {"n": "339", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 88", "u": "https://www.linkedin.com/uas/login"}, {"n": "374", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 1,374", "u": "https://www.linkedin.com/uas/login"}, {"n": "413", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 661", "u": "https://www.linkedin.com/uas/login"}, {"n": "446", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 583", "u": "https://www.linkedin.com/uas/login"}, {"n": "481", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 2,203", "u": "https://www.linkedin.com/uas/login"}, {"n": "100", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "107", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "112", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}]}, {"path": "/top-content/productivity", "title": "LinkedIn 회원의 인기 Productivity 콘텐츠", "artifact": "p012_www_linkedin_com_top_content_productivity", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입", "u": "https://www.linkedin.com/signup/cold-join"}, {"n": "117", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 140", "u": "https://www.linkedin.com/uas/login"}, {"n": "169", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 704", "u": "https://www.linkedin.com/uas/login"}, {"n": "229", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 887", "u": "https://www.linkedin.com/uas/login"}, {"n": "277", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 122", "u": "https://www.linkedin.com/uas/login"}, {"n": "311", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 365", "u": "https://www.linkedin.com/uas/login"}, {"n": "351", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 15", "u": "https://www.linkedin.com/uas/login"}, {"n": "386", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 726", "u": "https://www.linkedin.com/uas/login"}, {"n": "421", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 110", "u": "https://www.linkedin.com/uas/login"}, {"n": "456", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 81", "u": "https://www.linkedin.com/uas/login"}, {"n": "488", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 196", "u": "https://www.linkedin.com/uas/login"}, {"n": "112", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "119", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "124", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}]}, {"path": "/top-content/finance", "title": "LinkedIn 회원의 인기 Finance 콘텐츠", "artifact": "p013_www_linkedin_com_top_content_finance", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입", "u": "https://www.linkedin.com/signup/cold-join"}, {"n": "114", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 75", "u": "https://www.linkedin.com/uas/login"}, {"n": "174", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 92", "u": "https://www.linkedin.com/uas/login"}, {"n": "234", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 238", "u": "https://www.linkedin.com/uas/login"}, {"n": "284", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 158", "u": "https://www.linkedin.com/uas/login"}, {"n": "319", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 72", "u": "https://www.linkedin.com/uas/login"}, {"n": "355", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 328", "u": "https://www.linkedin.com/uas/login"}, {"n": "392", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 202", "u": "https://www.linkedin.com/uas/login"}, {"n": "420", "c": "login", "p": "auth_entry", "i": "high", "t": "#climatechange", "u": "https://www.linkedin.com/uas/login"}, {"n": "428", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 55", "u": "https://www.linkedin.com/uas/login"}, {"n": "460", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 115", "u": "https://www.linkedin.com/uas/login"}, {"n": "109", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "116", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "121", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}]}, {"path": "/top-content/soft-skills-emotional-intelligence", "title": "LinkedIn 회원의 인기 Soft Skills & Emotional Intelligence 콘텐츠", "artifact": "p014_www_linkedin_com_top_content_soft_skills_emotional_intelligence", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입", "u": "https://www.linkedin.com/signup/cold-join"}, {"n": "107", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 1,227", "u": "https://www.linkedin.com/uas/login"}, {"n": "166", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 183", "u": "https://www.linkedin.com/uas/login"}, {"n": "218", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 415", "u": "https://www.linkedin.com/uas/login"}, {"n": "267", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 243", "u": "https://www.linkedin.com/uas/login"}, {"n": "302", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 253", "u": "https://www.linkedin.com/uas/login"}, {"n": "337", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 1,381", "u": "https://www.linkedin.com/uas/login"}, {"n": "373", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 179", "u": "https://www.linkedin.com/uas/login"}, {"n": "412", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 82", "u": "https://www.linkedin.com/uas/login"}, {"n": "447", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 155", "u": "https://www.linkedin.com/uas/login"}, {"n": "482", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 345", "u": "https://www.linkedin.com/uas/login"}, {"n": "102", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "109", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}, {"n": "114", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}]}, {"path": "/top-content/project-management", "title": "LinkedIn 회원의 인기 Project Management 콘텐츠", "artifact": "p015_www_linkedin_com_top_content_project_management", "cands": [{"n": "59", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "58", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입", "u": "https://www.linkedin.com/signup/cold-join"}, {"n": "114", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 49", "u": "https://www.linkedin.com/uas/login"}, {"n": "174", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 186", "u": "https://www.linkedin.com/uas/login"}, {"n": "230", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 721", "u": "https://www.linkedin.com/uas/login"}, {"n": "285", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 155", "u": "https://www.linkedin.com/uas/login"}, {"n": "320", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 93", "u": "https://www.linkedin.com/uas/login"}, {"n": "355", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 209", "u": "https://www.linkedin.com/uas/login"}, {"n": "383", "c": "login", "p": "auth_entry", "i": "high", "t": "#energy", "u": "https://www.linkedin.com/uas/login"}, {"n": "384", "c": "login", "p": "auth_entry", "i": "high", "t": "#efficiency", "u": "https://www.linkedin.com/uas/login"}, {"n": "385", "c": "login", "p": "auth_entry", "i": "high", "t": "#Wind", "u": "https://www.linkedin.com/uas/login"}, {"n": "393", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 19", "u": "https://www.linkedin.com/uas/login"}, {"n": "432", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 192", "u": "https://www.linkedin.com/uas/login"}, {"n": "474", "c": "login", "p": "auth_entry", "i": "high", "t": "댓글 198", "u": "https://www.linkedin.com/uas/login"}, {"n": "109", "c": "login", "p": "auth_entry", "i": "high", "u": "https://www.linkedin.com/uas/login"}]}, {"path": "/games", "title": "LinkedIn: 게임", "artifact": "p008_www_linkedin_com_games", "cands": [{"n": "60", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://www.linkedin.com/uas/login"}, {"n": "59", "c": "login", "p": "auth_entry", "i": "high", "t": "회원 가입", "u": "https://www.linkedin.com/signup/cold-join"}, {"n": "2", "c": "button", "p": "scroll_to_top", "i": "high", "t": "본문 내용으로 가기"}, {"n": "4", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "144", "c": "dropdown", "p": "dropdown_toggle", "i": "medium"}, {"n": "18", "c": "nav", "p": "scroll_to_top", "i": "medium"}, {"n": "20", "c": "nav", "p": "scroll_to_top", "i": "medium", "u": "https://www.linkedin.com/top-content"}, {"n": "21", "c": "nav", "p": "scroll_to_top", "i": "medium"}, {"n": "24", "c": "nav", "p": "scroll_to_top", "i": "medium", "t": "대표 콘텐츠"}, {"n": "26", "c": "nav", "p": "scroll_to_top", "i": "medium", "u": "https://www.linkedin.com/pub/dir/+/+"}, {"n": "27", "c": "nav", "p": "scroll_to_top", "i": "medium"}, {"n": "32", "c": "nav", "p": "scroll_to_top", "i": "medium", "u": "https://www.linkedin.com/learning/search"}, {"n": "33", "c": "nav", "p": "scroll_to_top", "i": "medium"}, {"n": "39", "c": "nav", "p": "scroll_to_top", "i": "medium", "t": "온라인클래스"}, {"n": "41", "c": "nav", "p": "scroll_to_top", "i": "medium", "u": "https://www.linkedin.com/jobs/search"}]}]}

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
Generate a QA suite for site 'linkedin' with augmentation: mix=balanced, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

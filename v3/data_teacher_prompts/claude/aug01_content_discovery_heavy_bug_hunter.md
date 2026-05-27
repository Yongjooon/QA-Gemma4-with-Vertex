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
{"site": {"name": "Sign in - Claude", "rootHost": "claude.ai", "analyzedPageCount": 2, "briefedPageCount": 2}, "pageGroups": [{"group": "home", "count": 1, "examples": ["/"]}, {"group": "misc", "count": 1, "examples": ["/login"]}], "functionalPatterns": [{"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/login"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/login"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/login"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/login"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/login"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["dropdowns"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["global-navigation"]}, "assertionVocabulary": ["auth_redirected", "dropdown_opened", "page_title_changed", "url_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": [], "regression": ["dropdowns", "footer-navigation", "external-links"], "e2e": [], "deferredDynamic": ["dropdowns"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": [], "reviewFirst": [], "needsBriefRecheck": ["global-navigation"]}}

[ANALYSIS-SUMMARY]
{"host": "claude.ai", "n_total_pages": 2, "n_kept_pages": 2, "pages": [{"path": "/", "title": "Sign in - Claude", "artifact": "p001_claude_ai_", "cands": [{"n": "355", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/login"}, {"n": "496", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "개인정보 선택"}, {"n": "78", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "개인"}, {"n": "79", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Team 및 Enterprise"}, {"n": "41", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "영업팀 문의", "u": "https://claude.com/contact-sales"}, {"n": "42", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "49", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "빠르게 생각하고, 더 빠르게 구축하세요"}, {"n": "54", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Google로 계속하기"}, {"n": "60", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "이메일로 계속하기"}, {"n": "62", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "데스크톱 앱 다운로드"}, {"n": "98", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "163", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "227", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "257", "c": "link", "p": "external_link", "e": 1, "t": "사용 제한이 적용됩니다.", "u": "https://support.anthropic.com/en/articles/9797557-usage-limi"}, {"n": "428", "c": "login", "p": "auth_entry", "i": "high", "t": "콘솔 로그인", "u": "https://platform.claude.com/"}]}, {"path": "/login", "title": "Sign in - Claude", "artifact": "p003_claude_ai_login", "cands": [{"n": "355", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/login"}, {"n": "496", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "개인정보 선택"}, {"n": "78", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "개인"}, {"n": "79", "c": "checkbox", "p": "toggle_state", "i": "medium", "e": 1, "t": "Team 및 Enterprise"}, {"n": "41", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "영업팀 문의", "u": "https://claude.com/contact-sales"}, {"n": "42", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "49", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "빠르게 생각하고, 더 빠르게 구축하세요"}, {"n": "54", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Google로 계속하기"}, {"n": "60", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "이메일로 계속하기"}, {"n": "62", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "데스크톱 앱 다운로드"}, {"n": "98", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "163", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "227", "c": "dropdown", "p": "dropdown_toggle", "i": "medium", "e": 1, "t": "Claude 체험하기"}, {"n": "257", "c": "link", "p": "external_link", "e": 1, "t": "사용 제한이 적용됩니다.", "u": "https://support.anthropic.com/en/articles/9797557-usage-limi"}, {"n": "428", "c": "login", "p": "auth_entry", "i": "high", "t": "콘솔 로그인", "u": "https://platform.claude.com/"}]}]}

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
Generate a QA suite for site 'claude' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

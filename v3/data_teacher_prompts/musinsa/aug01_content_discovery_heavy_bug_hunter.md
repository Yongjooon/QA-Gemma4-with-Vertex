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
{"site": {"name": "무신사", "rootHost": "www.musinsa.com", "analyzedPageCount": 8, "briefedPageCount": 8}, "pageGroups": [{"group": "misc", "count": 7, "examples": ["/main/musinsa", "/main/player", "/main/outlet"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "dropdowns", "type": "deferred_dynamic", "subtype": "deferred_dropdown_toggle", "description": "Dropdown / select toggles. Option enumeration is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main/musinsa", "/", "/main/player"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["dropdown_opened"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main/musinsa", "/", "/main/player"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/main/musinsa", "/", "/main/player"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "deferredDynamicPatterns": ["dropdowns"], "externalNavigationPatternCount": 0, "lowConfidencePatterns": ["dropdowns", "global-navigation", "search"]}, "assertionVocabulary": ["dropdown_opened", "page_title_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": [], "regression": [], "e2e": [], "deferredDynamic": ["dropdowns"], "authSensitive": [], "externalNavigation": [], "contentDiscovery": [], "reviewFirst": [], "needsBriefRecheck": ["dropdowns", "global-navigation", "search"]}}

[ANALYSIS-SUMMARY]
{"host": "www.musinsa.com", "n_total_pages": 8, "n_kept_pages": 8, "pages": [{"path": "/main/outlet", "title": "무신사 아울렛", "artifact": "p005_www_musinsa_com_main_outlet", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "940", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "943", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "945", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "951", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "54", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "58", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "192", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "195", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/main/beauty", "title": "무신사 뷰티", "artifact": "p003_www_musinsa_com_main_beauty", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "780", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "783", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "785", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "791", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "54", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "58", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "193", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "196", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "199", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/main/kids", "title": "무신사 키즈", "artifact": "p008_www_musinsa_com_main_kids", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "1423", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "1426", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "1428", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "1434", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "54", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "58", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "167", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "170", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "173", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/main/boutique", "title": "무신사 부티크", "artifact": "p006_www_musinsa_com_main_boutique", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "1342", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "1345", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "1347", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "1353", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "54", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "58", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "193", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "196", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "199", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/", "title": "무신사", "artifact": "p001_www_musinsa_com_", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "1071", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "1074", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "1076", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "1082", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "86", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "91", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "96", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "98", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "427", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "445", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "463", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "480", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/main/musinsa", "title": "무신사", "artifact": "p002_www_musinsa_com_main_musinsa", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "1058", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "1061", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "1063", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "1069", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "73", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "78", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "83", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "85", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "414", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "432", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "450", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "467", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/main/player", "title": "무신사 스포츠", "artifact": "p004_www_musinsa_com_main_player", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "868", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "871", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "873", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "879", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "54", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "58", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "203", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "220", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "236", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/main/sneaker", "title": "무신사 킥스", "artifact": "p007_www_musinsa_com_main_sneaker", "cands": [{"n": "31", "c": "search", "p": "search_submit", "i": "high", "e": 1, "t": "검색"}, {"n": "37", "c": "login", "p": "auth_entry", "i": "high", "t": "마이", "u": "https://www.musinsa.com/mypage"}, {"n": "1315", "c": "button", "p": "auth_entry", "i": "high", "t": "서비스 가입사실 확인", "u": "https://image.msscdn.net/static/common/payment_guarantee.htm"}, {"n": "1318", "c": "login", "p": "auth_entry", "i": "high", "t": "개인정보처리방침", "u": "https://www.musinsa.com/member/join/agreement/privacy-policy"}, {"n": "1320", "c": "login", "p": "auth_entry", "i": "high", "t": "이용약관", "u": "https://www.musinsa.com/member/join/agreement/service"}, {"n": "1326", "c": "login", "p": "auth_entry", "i": "high", "t": "영상정보처리기기 운영 · 관리방침", "u": "https://www.musinsa.com/member/join/agreement/cctv"}, {"n": "51", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "54", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "58", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "63", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "68", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "70", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "519", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "534", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "552", "c": "button", "p": "secondary_cta", "i": "high"}]}]}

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
Generate a QA suite for site 'musinsa' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

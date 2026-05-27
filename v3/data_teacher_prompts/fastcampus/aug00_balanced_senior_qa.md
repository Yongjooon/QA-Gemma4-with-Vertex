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
{"site": {"name": "📢단 5일 한정 1+3 이벤트 (~4/10) | 패스트캠퍼스", "rootHost": "fastcampus.co.kr", "analyzedPageCount": 5, "briefedPageCount": 5}, "pageGroups": [{"group": "misc", "count": 4, "examples": ["/event_online_onepone_2605", "/account/sign-in", "/community"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/event_online_onepone_2605", "/", "/community"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/event_online_onepone_2605", "/", "/community"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/event_online_onepone_2605", "/", "/community"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/event_online_onepone_2605", "/", "/event_online_202605recom"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "carousels", "type": "deferred_dynamic", "subtype": "deferred_carousel_navigation", "description": "Carousel/slider next/prev navigation. Slide change is verified at QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/event_online_onepone_2605", "/", "/event_online_202605recom"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["slide_index_changed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/community"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/community"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/account/sign-in"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc"], "representativePaths": ["/event_online_202605recom"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions", "carousels"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "tabs-and-accordions", "carousels", "detail-entry", "primary-cta"]}, "assertionVocabulary": ["auth_redirected", "page_title_changed", "region_expanded", "slide_index_changed", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "expand-more", "external-links"], "e2e": ["auth-entry"], "deferredDynamic": ["tabs-and-accordions", "carousels"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "tabs-and-accordions", "carousels", "detail-entry", "primary-cta"]}}

[ANALYSIS-SUMMARY]
{"host": "fastcampus.co.kr", "n_total_pages": 5, "n_kept_pages": 5, "pages": [{"path": "/community", "title": "패스트캠퍼스 커뮤니티", "artifact": "p004_fastcampus_co_kr_community", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/account/sign-in"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "link", "p": "global_nav", "e": 1, "t": "커뮤니티", "u": "/community"}, {"n": "448", "c": "link", "p": "detail_link", "e": 1, "t": "온톨로지 기반 지식 구조화 : 설계부터 Graph RAG·추론·BPM을 ", "u": "/data_online_ontology"}, {"n": "481", "c": "link", "p": "detail_link", "e": 1, "t": "프로에게 배우는 ComfyUI Cloud 45개 프로젝트 : 노트북으로 ", "u": "/data_online_cloud"}, {"n": "428", "c": "link", "p": "expand_more", "e": 1, "t": "더보기", "u": "/community/question"}, {"n": "65", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "84", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "110", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "113", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "137", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/", "title": "📢단 5일 한정 1+3 이벤트 (~4/10) | 패스트캠퍼스", "artifact": "p001_fastcampus_co_kr_", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/account/sign-in"}, {"n": "157", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1+3 이벤트 대상 강의 확인하기 →", "u": "https://fastcampus.co.kr/event_online_onepone_2605_a"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1+3 이벤트 대상 강의 확인하기 →", "u": "https://fastcampus.co.kr/event_online_onepone_2605_a"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "link", "p": "global_nav", "e": 1, "t": "커뮤니티", "u": "/community"}, {"n": "146", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "211", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "246", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "282", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "316", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "345", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "386", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/event_online_onepone_2605", "title": "📢단 5일 한정 1+3 이벤트 (~4/10) | 패스트캠퍼스", "artifact": "p002_fastcampus_co_kr_event_online_onepone_2605", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/account/sign-in"}, {"n": "157", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1+3 이벤트 대상 강의 확인하기 →", "u": "https://fastcampus.co.kr/event_online_onepone_2605_a"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "1+3 이벤트 대상 강의 확인하기 →", "u": "https://fastcampus.co.kr/event_online_onepone_2605_a"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "link", "p": "global_nav", "e": 1, "t": "커뮤니티", "u": "/community"}, {"n": "146", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "211", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "246", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "282", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "316", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "345", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "386", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/event_online_202605recom", "title": "(5/1~5/10) 5월은 어른이날 : 커리어 종합 선물 세트 | 패스트캠퍼스", "artifact": "p005_fastcampus_co_kr_event_online_202605recom", "cands": [{"n": "24", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "/account/sign-in"}, {"n": "15", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "17", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "18", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "21", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "26", "c": "link", "p": "global_nav", "e": 1, "t": "커뮤니티", "u": "/community"}, {"n": "181", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "150", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "199", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "232", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "265", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "298", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "331", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "364", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "398", "c": "button", "p": "secondary_cta", "i": "high"}]}, {"path": "/account/sign-in", "title": "인증 | 패스트캠퍼스", "artifact": "p003_fastcampus_co_kr_account_sign_in", "cands": [{"n": "39", "c": "link", "p": "external_link", "e": 1, "t": "자주 묻는 질문 바로가기 >", "u": "https://day1fastcampussupport.zendesk.com/hc/ko/articles/150"}, {"n": "12", "c": "login", "p": "auth_entry", "i": "high", "t": "카카오로 1초 만에 시작하기"}, {"n": "23", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호"}, {"n": "30", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호 찾기", "u": "/account/find-password"}, {"n": "36", "c": "login", "p": "auth_entry", "i": "high", "t": "이메일로 회원가입"}, {"n": "38", "c": "login", "p": "auth_entry", "i": "high", "t": "로그인/회원 관련 궁금하신 사항이 있다면?"}, {"n": "16", "c": "form", "p": "form_submit", "i": "high"}, {"n": "32", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "35", "c": "button", "p": "secondary_cta", "i": "high"}, {"n": "2", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "3", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "21", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "25", "c": "login", "p": "auth_entry", "i": "high"}, {"n": "34", "c": "login", "p": "auth_entry", "i": "high", "u": "/account/sign-up"}]}]}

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
Generate a QA suite for site 'fastcampus' with augmentation: mix=balanced, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

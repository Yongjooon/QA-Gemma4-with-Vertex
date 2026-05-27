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
{"site": {"name": "NAVER", "rootHost": "www.naver.com", "analyzedPageCount": 3, "briefedPageCount": 3}, "pageGroups": [{"group": "misc", "count": 2, "examples": ["/more.html", "/NOTICE"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/more.html", "/NOTICE"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["home", "misc"], "representativePaths": ["/", "/more.html"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/NOTICE"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["primary-cta", "search", "global-navigation"]}, "assertionVocabulary": ["auth_redirected", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": [], "regression": ["external-links", "tabs-and-accordions", "detail-entry"], "e2e": [], "deferredDynamic": ["tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry"], "reviewFirst": [], "needsBriefRecheck": ["primary-cta", "search", "global-navigation"]}}

[ANALYSIS-SUMMARY]
{"host": "www.naver.com", "n_total_pages": 3, "n_kept_pages": 3, "pages": [{"path": "/more.html", "title": "NAVER", "artifact": "p003_www_naver_com_more_html", "cands": [{"n": "21", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "가나다순"}, {"n": "22", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "주제별"}, {"n": "29", "c": "link", "p": "external_link", "e": 1, "t": "가계부", "u": "https://moneybook.naver.com/"}, {"n": "31", "c": "link", "p": "external_link", "e": 1, "t": "검역정보사전입력", "u": "https://qcode.nid.naver.com"}, {"n": "33", "c": "link", "p": "external_link", "e": 1, "t": "고객센터", "u": "https://help.naver.com/index.help"}, {"n": "35", "c": "link", "p": "external_link", "e": 1, "t": "공식블로그", "u": "https://m.blog.naver.com/OfficialBlog.naver"}, {"n": "37", "c": "link", "p": "external_link", "e": 1, "t": "국어사전", "u": "https://ko.dict.naver.com/"}, {"n": "44", "c": "link", "p": "external_link", "e": 1, "t": "나눔글꼴", "u": "https://hangeul.naver.com/font"}, {"n": "46", "c": "link", "p": "external_link", "e": 1, "t": "날씨", "u": "https://weather.naver.com"}, {"n": "48", "c": "link", "p": "external_link", "e": 1, "t": "네이버 가격비교 입점", "u": "https://join.shopping.naver.com/"}, {"n": "50", "c": "link", "p": "external_link", "e": 1, "t": "네이버 광고주센터", "u": "https://ads.naver.com"}, {"n": "52", "c": "link", "p": "external_link", "e": 1, "t": "네이버 다이어리", "u": "https://blog.naver.com/naver_diary"}, {"n": "56", "c": "link", "p": "external_link", "e": 1, "t": "네이버 비즈니스", "u": "https://business.naver.com/service.html"}, {"n": "58", "c": "link", "p": "external_link", "e": 1, "t": "네이버 비즈니스 금융센터", "u": "https://finsupport.naver.com/"}, {"n": "60", "c": "link", "p": "external_link", "e": 1, "t": "네이버 비즈니스 스쿨", "u": "https://bizschool.naver.com/"}]}, {"path": "/", "title": "NAVER", "artifact": "p001_www_naver_com_", "cands": [{"n": "461", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인", "u": "https://nid.naver.com/nidlogin.login"}, {"n": "466", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "회원가입", "u": "https://nid.naver.com/nidregister.form"}, {"n": "131", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "전체언론사"}, {"n": "453", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "펼쳐보기"}, {"n": "640", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "다른 추천 보기"}, {"n": "21", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "28", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "31", "c": "search", "p": "search_input", "i": "high", "e": 1}, {"n": "32", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "34", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "36", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "117", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "뉴스스탠드"}, {"n": "118", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "언론사편집"}, {"n": "120", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "엔터"}, {"n": "122", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "스포츠"}]}, {"path": "/NOTICE", "title": "네이버 : 공지사항", "artifact": "p002_www_naver_com_NOTICE", "cands": [{"n": "39", "c": "link", "p": "detail_link", "e": 1, "t": "이용약관", "u": "https://www.naver.com/policy/service.html"}, {"n": "44", "c": "link", "p": "detail_link", "e": 1, "t": "청소년보호정책", "u": "https://www.naver.com/policy/youthpolicy.html"}, {"n": "46", "c": "link", "p": "detail_link", "e": 1, "t": "책임의 한계와 법적고지", "u": "https://www.naver.com/policy/disclaimer.html"}, {"n": "48", "c": "link", "p": "detail_link", "e": 1, "t": "검색결과수집에 대한 정책", "u": "https://www.naver.com/policy/search_policy.html"}, {"n": "33", "c": "link", "p": "external_link", "e": 1, "t": "회사소개", "u": "http://www.navercorp.com/"}, {"n": "35", "c": "link", "p": "external_link", "e": 1, "t": "인재채용", "u": "https://recruit.navercorp.com/"}, {"n": "37", "c": "link", "p": "external_link", "e": 1, "t": "제휴제안", "u": "https://www.navercorp.com/company/partnership"}, {"n": "50", "c": "link", "p": "external_link", "e": 1, "t": "네이버 고객센터", "u": "https://help.naver.com/"}, {"n": "54", "c": "login", "p": "auth_entry", "i": "high", "t": "NAVER Corp.", "u": "https://www.navercorp.com/"}]}]}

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
Generate a QA suite for site 'naver' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

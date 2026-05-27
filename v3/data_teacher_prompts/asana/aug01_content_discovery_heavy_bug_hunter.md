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
{"site": {"name": "온라인에서 팀의 업무, 프로젝트, 작업 관리• Asana • Asana", "rootHost": "asana.com", "analyzedPageCount": 15, "briefedPageCount": 15}, "pageGroups": [{"group": "misc", "count": 14, "examples": ["/id", "/es", "/ko"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/id", "/", "/es"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/id", "/", "/es"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "home"], "representativePaths": ["/id", "/", "/es"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/es", "/", "/ko"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/ko", "/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/ja"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/ru"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/id"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "low", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}], "executionNotes": {"introOverlayPresent": false, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["tabs-and-accordions", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["tabs-and-accordions", "modals"]}, "assertionVocabulary": ["auth_redirected", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation"], "regression": ["detail-entry", "global-navigation", "external-links", "support-entry", "expand-more"], "e2e": ["detail-entry"], "deferredDynamic": ["tabs-and-accordions", "modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["tabs-and-accordions", "modals"]}}

[ANALYSIS-SUMMARY]
{"host": "asana.com", "n_total_pages": 15, "n_kept_pages": 15, "pages": [{"path": "/ko/pricing", "title": "Asana 요금 | Personal, Starter, Advanced, Enterprise 플랜 • Asan", "artifact": "p003_asana_com_ko_pricing", "cands": [{"n": "46", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "데모 보기", "u": "/ko/demo/main"}, {"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "앱 다운로드", "u": "/ko/download"}, {"n": "45", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "영업팀에 문의", "u": "/ko/sales"}, {"n": "511", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "내 플랜에 포함된 사용자는 몇 명인가요?"}, {"n": "516", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "AI 스튜디오의 가격은 어떻게 책정되나요?"}, {"n": "521", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "내 플랜에 다른 사람을 추가하려면 어떻게 해야 하나요?"}, {"n": "526", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Asana는 얼마나 안전한가요?"}, {"n": "531", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "학생용 요금을 제공하나요?"}, {"n": "536", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "내 조직이나 팀을 업그레이드해야 하나요?"}, {"n": "541", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "판매세가 부과되나요? (미국의 경우)"}, {"n": "546", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Asana 온프레미스 버전이 있나요?"}, {"n": "551", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Asana는 내 데이터를 어떻게 보호하나요?"}, {"n": "556", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Asana에서는 데이터를 어떻게 저장하나요?"}, {"n": "561", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "부가가치세(VAT) 또는 재화 및 용역세(GST)가 청구되나요?"}, {"n": "566", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Asana는 비영리 단체에 할인을 제공하나요?"}]}, {"path": "/", "title": "온라인에서 팀의 업무, 프로젝트, 작업 관리• Asana • Asana", "artifact": "p001_asana_com_", "cands": [{"n": "43", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "데모 보기", "u": "/ko/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "앱 다운로드", "u": "/ko/download"}, {"n": "47", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "영업팀에 문의", "u": "/ko/sales"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "시작하기", "u": "/ko/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마케팅"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "운영"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "리더십"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "제품"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "솔루션"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "지원하다"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "시작하기", "u": "/ko/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "데모 보기", "u": "/ko/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "시작하기", "u": "/ko/create-account"}]}, {"path": "/ko", "title": "온라인에서 팀의 업무, 프로젝트, 작업 관리• Asana • Asana", "artifact": "p002_asana_com_ko", "cands": [{"n": "43", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "로그인"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "데모 보기", "u": "/ko/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "앱 다운로드", "u": "/ko/download"}, {"n": "47", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "영업팀에 문의", "u": "/ko/sales"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "시작하기", "u": "/ko/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "마케팅"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "운영"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "리더십"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "제품"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "솔루션"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "지원하다"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "시작하기", "u": "/ko/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "데모 보기", "u": "/ko/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "시작하기", "u": "/ko/create-account"}]}, {"path": "/es", "title": "Gestiona el trabajo, los proyectos y las tareas de tu equipo", "artifact": "p006_asana_com_es", "cands": [{"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Ver demo", "u": "/es/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Descargar la aplicación", "u": "/es/download"}, {"n": "47", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contactar a Ventas", "u": "/es/sales"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Comenzar", "u": "/es/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Operaciones"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "TI"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Equipo directivo"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Producto"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Soluciones"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Apoyo"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Comenzar", "u": "/es/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Ver demo de los Compañeros de equipo de ", "u": "/es/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Comenzar", "u": "/es/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Ver la gestión de campañas", "u": "/es/uses/campaign-management"}]}, {"path": "/it", "title": "Gestisci il lavoro, i progetti e le attività del tuo team on", "artifact": "p008_asana_com_it", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Contatta le vendite", "u": "/it/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Guarda la demo", "u": "/it/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Scarica l’app", "u": "/it/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Inizia", "u": "/it/create-account"}, {"n": "23", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Supporto"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Operazioni"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Leadership"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Prodotto"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Soluzioni"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Inizia", "u": "/it/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Guarda la demo", "u": "/it/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Inizia", "u": "/it/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Visualizza la gestione delle campagne", "u": "/it/uses/campaign-management"}]}, {"path": "/nl", "title": "Beheer het werk, de projecten en de taken van je team online", "artifact": "p010_asana_com_nl", "cands": [{"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Demo bekijken", "u": "/nl/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "App downloaden", "u": "/nl/download"}, {"n": "47", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact opnemen met verkoop", "u": "/nl/sales"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Aan de slag", "u": "/nl/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Bedrijfsvoering"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Leiderschap"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Product"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Oplossingen"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Steun"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Aan de slag", "u": "/nl/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Demo bekijken", "u": "/nl/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Aan de slag", "u": "/nl/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Campagnemanagement bekijken", "u": "/nl/uses/campaign-management"}]}, {"path": "/pl", "title": "Zarządzaj pracą, projektami i zadaniami swojego zespołu onli", "artifact": "p011_asana_com_pl", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Kontakt ze sprzedażą", "u": "/pl/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Wyświetl prezentację", "u": "/pl/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Pobierz aplikację", "u": "/pl/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Rozpocznij", "u": "/pl/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Operacje"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Przywództwo"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Produkt"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Rozwiązania"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Wsparcie"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Rozpocznij", "u": "/pl/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Zobacz demo", "u": "/pl/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Rozpocznij", "u": "/pl/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Zapoznaj się z zarządzaniem kampaniami", "u": "/pl/uses/campaign-management"}]}, {"path": "/ru", "title": "Manage your team’s work, projects, & tasks online • Asana", "artifact": "p013_asana_com_ru", "cands": [{"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "View demo", "u": "/ru/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Download app", "u": "/ru/download"}, {"n": "47", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact sales", "u": "/ru/sales"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Начать работу", "u": "/ru/create-account"}, {"n": "23", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Learning & support"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Маркетинг"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Операции"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "ИТ"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Руководство"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Product"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Начать работу", "u": "/ru/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Посмотреть демо", "u": "/ru/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Начало работы", "u": "/ru/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Посмотрите управление кампаниями", "u": "/ru/uses/campaign-management"}]}, {"path": "/sv", "title": "Hantera teamets arbete, projekt och uppgifter online • Asana", "artifact": "p014_asana_com_sv", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Kontakta försäljning", "u": "/sv/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Visa demo", "u": "/sv/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Ladda ned app", "u": "/sv/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Kom igång", "u": "/sv/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marknadsföring"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Verksamhet"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "It"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Ledarskap"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Produkt"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Lösningar"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Stöd"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Kom igång", "u": "/sv/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Visa demo", "u": "/sv/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Kom igång", "u": "/sv/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Se kampanjhantering", "u": "/sv/uses/campaign-management"}]}, {"path": "/zh-tw", "title": "線上管理您團隊的工作、專案和任務 • Asana • Asana", "artifact": "p015_asana_com_zh_tw", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "聯絡銷售部", "u": "/zh-tw/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "檢視示範", "u": "/zh-tw/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "下載應用程式", "u": "/zh-tw/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "開始使用", "u": "/zh-tw/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "行銷"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "營運"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "領導力"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "產品"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "解決方案"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "支持"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "開始使用", "u": "/zh-tw/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "觀看示範", "u": "/zh-tw/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "開始使用", "u": "/zh-tw/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "查看行銷活動管理", "u": "/zh-tw/uses/campaign-management"}]}, {"path": "/id", "title": "Kelola pekerjaan, proyek, & tugas tim Anda secara online • A", "artifact": "p004_asana_com_id", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Hubungi penjualan", "u": "/id/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Lihat demo", "u": "/id/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Unduh aplikasi", "u": "/id/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Mulai", "u": "/id/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Pemasaran"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Operasi"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "TI"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Kepemimpinan"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Produk"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solusi"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Mendukung"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Mulai", "u": "/id/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Lihat demo", "u": "/id/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Mulai", "u": "/id/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Lihat pengelolaan kampanye", "u": "/id/uses/campaign-management"}]}, {"path": "/de", "title": "Verwalten Sie die Arbeit, Projekte und Aufgaben Ihres Teams ", "artifact": "p005_asana_com_de", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Vertrieb kontaktieren", "u": "/de/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Demo ansehen", "u": "/de/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "App herunterladen", "u": "/de/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Jetzt beginnen", "u": "/de/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Operations"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Führung"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Produkt"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Lösungen"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Unterstützung"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Jetzt beginnen", "u": "/de/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Demo ansehen", "u": "/de/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Jetzt starten", "u": "/de/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "Mehr dazu hier", "u": "/de/uses/campaign-management"}]}, {"path": "/fr", "title": "Gérez le travail et les projets de votre équipe en ligne • A", "artifact": "p007_asana_com_fr", "cands": [{"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Voir une démo", "u": "/fr/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Télécharger l’application", "u": "/fr/download"}, {"n": "47", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contacter le service commercial", "u": "/fr/sales"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Je me lance", "u": "/fr/create-account"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Opérations"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "119", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Leaders"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Produit"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Soutien"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Je me lance", "u": "/fr/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "Regarder la démo", "u": "/fr/demo/ai-teammates"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "Commencer", "u": "/fr/create-account"}, {"n": "175", "c": "link", "p": "detail_link", "e": 1, "t": "En savoir plus", "u": "/fr/uses/campaign-management"}]}, {"path": "/pt", "title": "Faça a gestão on-line dos trabalhos, projetos e tarefas da s", "artifact": "p012_asana_com_pt", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Falar com Vendas", "u": "/pt/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Veja uma demonstração", "u": "/pt/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Baixar o aplicativo", "u": "/pt/download"}, {"n": "44", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Começar", "u": "/pt/create-account"}, {"n": "115", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Marketing"}, {"n": "116", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Operações"}, {"n": "117", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "TI"}, {"n": "118", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Liderança"}, {"n": "15", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Produto"}, {"n": "19", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Soluções"}, {"n": "23", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Apoiar"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "Dê a partida", "u": "/pt/create-account"}, {"n": "149", "c": "link", "p": "detail_link", "e": 1, "t": "Começar", "u": "/pt/create-account"}, {"n": "174", "c": "link", "p": "detail_link", "e": 1, "t": "Veja a gestão de campanhas", "u": "/pt/uses/campaign-management"}, {"n": "189", "c": "link", "p": "detail_link", "e": 1, "t": "Veja a produção criativa", "u": "/pt/uses/creative-production"}]}, {"path": "/ja", "title": "チームの仕事、プロジェクト、タスクをオンラインで管理 • Asana • Asana", "artifact": "p009_asana_com_ja", "cands": [{"n": "47", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "セールスチームに問い合わせる", "u": "/ja/sales"}, {"n": "48", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "デモを見る", "u": "/ja/demo/main"}, {"n": "49", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "モバイルアプリをダウンロード", "u": "/ja/download"}, {"n": "188", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "マーケティング"}, {"n": "189", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "オペレーション"}, {"n": "190", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "IT"}, {"n": "191", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "リーダーシップ"}, {"n": "65", "c": "link", "p": "detail_link", "e": 1, "t": "始める", "u": "/ja/create-account"}, {"n": "66", "c": "link", "p": "detail_link", "e": 1, "t": "デモを見る", "u": "/ja/demo/ai-teammates"}, {"n": "127", "c": "link", "p": "detail_link", "e": 1, "t": "今すぐ視聴する", "u": "/ja/work-innovation-summit-on-demand-tokyo"}, {"n": "172", "c": "link", "p": "detail_link", "e": 1, "t": "開催予定のイベントを見る", "u": "https://asana.com/ja/events"}, {"n": "222", "c": "link", "p": "detail_link", "e": 1, "t": "今すぐ始める", "u": "/ja/create-account"}, {"n": "235", "c": "link", "p": "detail_link", "e": 1, "t": "ゴール機能について詳しく見る", "u": "/ja/features/goals-reporting/goals"}, {"n": "243", "c": "link", "p": "detail_link", "e": 1, "t": "Asana AI について詳しく見る", "u": "/ja/product/ai"}, {"n": "269", "c": "link", "p": "detail_link", "e": 1, "t": "目標管理の詳細を見る", "u": "/ja/uses/goal-management"}]}]}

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
Generate a QA suite for site 'asana' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

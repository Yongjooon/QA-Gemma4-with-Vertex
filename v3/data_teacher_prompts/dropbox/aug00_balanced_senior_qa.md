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
{"site": {"name": "dropbox.com", "rootHost": "www.dropbox.com", "analyzedPageCount": 37, "briefedPageCount": 37}, "pageGroups": [{"group": "misc", "count": 34, "examples": ["/sign", "/dropbox", "/replay"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "press", "count": 1, "examples": ["/business/solutions/media"]}, {"group": "support", "count": 1, "examples": ["/contact-sales"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home", "press", "support"], "representativePaths": ["/sign", "/", "/business/solutions/media"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/sign", "/replay", "/business/solutions/sales"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "home", "press"], "representativePaths": ["/sign", "/", "/business/solutions/media"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_multiple_page_briefs_then_compare", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc"], "representativePaths": ["/replay", "/business/solutions/sales", "/business/solutions/marketing"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc", "support"], "representativePaths": ["/replay", "/contact-sales", "/early-access"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/early-access", "/app-integrations/adobe", "/plus"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc"], "representativePaths": ["/product-updates"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["support"], "representativePaths": ["/contact-sales"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "deferredDynamicPatterns": ["tabs-and-accordions", "modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["global-navigation", "primary-cta", "modals", "search", "footer-navigation"]}, "assertionVocabulary": ["modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": [], "regression": ["tabs-and-accordions", "external-links", "detail-entry", "expand-more"], "e2e": ["detail-entry"], "deferredDynamic": ["tabs-and-accordions", "modals"], "authSensitive": [], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["global-navigation", "primary-cta", "modals", "search", "footer-navigation"]}}

[ANALYSIS-SUMMARY]
{"host": "www.dropbox.com", "n_total_pages": 37, "n_kept_pages": 15, "pages": [{"path": "/replay", "title": "Dropbox Replay로 동영상 승인과 검토 시간 단축 | Dropbox", "artifact": "p003_www_dropbox_com_replay", "cands": [{"n": "264", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox Plus 이상의 요금제로 업그레이드하지 않고도 Replay"}, {"n": "272", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Replay를 사용하여 동영상, 오디오, 이미지를 편집할 수 있나요?"}, {"n": "280", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "미디어 파일은 어디에 저장되나요?"}, {"n": "288", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Replay와 호환되는 미디어 파일 유형은 무엇인가요?"}, {"n": "296", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "웹 기반 애플리케이션인가요, 데스크톱 애플리케이션인가요? 또는 둘 다 인"}, {"n": "176", "c": "link", "p": "external_link", "e": 1, "t": "타사 도구 통합 자세히 알아보기", "u": "https://help.dropbox.com/integrations/dropbox-replay-integra"}, {"n": "229", "c": "link", "p": "external_link", "e": 1, "t": "자세히 알아보기", "u": "https://help.dropbox.com/installs/dropbox-replay-add-on"}, {"n": "328", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호로 검토 링크 보호"}, {"n": "513", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "438", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "247", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/plus", "title": "어디서든 파일에 액세스할 수 있는 2TB의 스토리지 - Dropbox Plus", "artifact": "p031_www_dropbox_com_plus", "cands": [{"n": "139", "c": "link", "p": "detail_link", "e": 1, "t": "클라우드 스토리지", "u": "/features/cloud-storage"}, {"n": "170", "c": "link", "p": "detail_link", "e": 1, "t": "공유 링크", "u": "/features/share"}, {"n": "171", "c": "link", "p": "detail_link", "e": 1, "t": "Dropbox Transfer", "u": "/features/share/file-transfer"}, {"n": "217", "c": "link", "p": "detail_link", "e": 1, "t": "전송", "u": "/features/share/file-transfer"}, {"n": "199", "c": "link", "p": "external_link", "e": 1, "t": "원격 삭제", "u": "https://help.dropbox.com/delete-restore/delete-dropbox-devic"}, {"n": "198", "c": "login", "p": "auth_entry", "i": "high", "t": "2단계 인증", "u": "https://help.dropbox.com/account-access/enable-2-factor-auth"}, {"n": "291", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "28", "c": "button", "p": "section_nav", "i": "high"}, {"n": "35", "c": "button", "p": "section_nav", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}]}, {"path": "/business/solutions/sales", "title": "영업팀을 위한 Dropbox - Dropbox", "artifact": "p007_www_dropbox_com_business_solutions_sales", "cands": [{"n": "419", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "간편하게 기업과 정부의 요구 사항 충족"}, {"n": "428", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "믿을 수 있는 콘텐츠 보안"}, {"n": "437", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "파일을 각종 사고로부터 보호"}, {"n": "635", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox는 어떤 CRM 도구와 통합되나요?"}, {"n": "643", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox 요금제를 사용하면 어떤 이점을 얻을 수 있나요?"}, {"n": "408", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호", "u": "https://www.dropbox.com/features/share/password-protection"}, {"n": "751", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "533", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "173", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/business/solutions/marketing", "title": "마케팅팀을 위한 Dropbox - Dropbox", "artifact": "p008_www_dropbox_com_business_solutions_marketing", "cands": [{"n": "449", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "빠른 업무 복귀를 지원하는 백업 기능"}, {"n": "458", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "무단 액세스 차단"}, {"n": "467", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "암호화된 폴더"}, {"n": "665", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox 요금제를 사용하면 어떤 이점을 얻을 수 있나요?"}, {"n": "673", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox는 마케팅팀에 어떤 도구를 제공하나요?"}, {"n": "438", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호 설정", "u": "https://www.dropbox.com/features/security/passwords"}, {"n": "773", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "563", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "189", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/business/solutions/human-resources", "title": "HR팀을 위한 Dropbox - Dropbox", "artifact": "p009_www_dropbox_com_business_solutions_human_resources", "cands": [{"n": "448", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "콘텐츠와 회사 평판 보호"}, {"n": "457", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "민감한 정보 보안 유지"}, {"n": "466", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "무단 액세스 차단"}, {"n": "664", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox 요금제를 사용하면 어떤 이점을 얻을 수 있나요?"}, {"n": "672", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox는 HR팀과 이들이 지원하는 직원들에게 어떤 도구를 제공하나"}, {"n": "756", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "562", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "173", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "34", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/business/solutions/it", "title": "IT 전문가를 위한 Dropbox - Dropbox", "artifact": "p010_www_dropbox_com_business_solutions_it", "cands": [{"n": "440", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "콘텐츠, 명성, 시간 보호"}, {"n": "449", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "더 간편한 요구 사항 준수"}, {"n": "458", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "파일 공유, 내가 원할 때만"}, {"n": "656", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox는 어떤 방식으로 회사 파일과 데이터를 보호하나요?"}, {"n": "664", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox 요금제는 우리 회사에 어떤 이점을 제공하나요?"}, {"n": "748", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "554", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "195", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "34", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/templates", "title": "Easy-To-Customize Legal Document Templates – Dropbox", "artifact": "p029_www_dropbox_com_templates", "cands": [{"n": "627", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What is a legal document template?"}, {"n": "635", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Why should I use a legal document templa"}, {"n": "643", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What types of legal documents can be fou"}, {"n": "651", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "What is Formswift?"}, {"n": "659", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Can I edit a legal document template fro"}, {"n": "731", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "34", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "u": "/enterprise"}]}, {"path": "/product-updates", "title": "Dropbox 제품 업데이트", "artifact": "p036_www_dropbox_com_product_updates", "cands": [{"n": "160", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "188", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "292", "c": "link", "p": "external_link", "e": 1, "t": "시행", "u": "https://help.dropbox.com/security/two-step-verification"}, {"n": "293", "c": "link", "p": "external_link", "e": 1, "t": "세부적인 액세스 제어", "u": "https://help.dropbox.com/organize/manage-team-space"}, {"n": "490", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "28", "c": "button", "p": "section_nav", "i": "high"}, {"n": "35", "c": "button", "p": "section_nav", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/sign", "title": "Dropbox Sign - Dropbox", "artifact": "p004_www_dropbox_com_sign", "cands": [{"n": "205", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "간편한 온보딩으로 직원 만족도 향상"}, {"n": "214", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "비즈니스와 지식 재산 보호"}, {"n": "223", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "부동산 계약 간소화"}, {"n": "232", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "재정 보호와 비즈니스 성장"}, {"n": "332", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "277", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "28", "c": "button", "p": "section_nav", "i": "high"}, {"n": "35", "c": "button", "p": "section_nav", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/business/solutions/creatives", "title": "크리에이티브 작업을 위한 Dropbox - Dropbox", "artifact": "p011_www_dropbox_com_business_solutions_creatives", "cands": [{"n": "484", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "필요 없는 사람의 액세스 제한"}, {"n": "493", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "파일을 손실할 일이 없는 작업 환경"}, {"n": "502", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "종단간 암호화로 보호되는 폴더"}, {"n": "699", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox 요금제를 사용하면 어떤 이점을 얻을 수 있나요?"}, {"n": "474", "c": "login", "p": "auth_entry", "i": "high", "t": "비밀번호와 만료일 설정", "u": "/features/share/password-protection"}, {"n": "807", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "598", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "285", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "91", "c": "login", "p": "auth_entry", "i": "high", "t": "끊임없이 피드백을 주고받아야 하고, 마구잡이식으로 프로세스가 진행되는 상"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/app-integrations/adobe", "title": "Adobe 통합 - Dropbox", "artifact": "p022_www_dropbox_com_app_integrations_adobe", "cands": [{"n": "249", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "모두가 항상 같은 내용 공유"}, {"n": "258", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "안전이 최우선"}, {"n": "127", "c": "link", "p": "detail_link", "e": 1, "t": "공유 링크", "u": "/features/share/link-sharing"}, {"n": "158", "c": "link", "p": "external_link", "e": 1, "t": "수백 개의 이미지, 동영상, 오디오, 기타 파일 형식의 미리 보기를 지원", "u": "https://help.dropbox.com/files-folders/sort-preview/file-typ"}, {"n": "329", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "28", "c": "button", "p": "section_nav", "i": "high"}, {"n": "35", "c": "button", "p": "section_nav", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}]}, {"path": "/features/cloud-storage", "title": "클라우드 스토리지 - 안전한 온라인 파일 스토리지 - Dropbox", "artifact": "p012_www_dropbox_com_features_cloud_storage", "cands": [{"n": "783", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "클라우드 스토리지란 무엇인가요?"}, {"n": "791", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "클라우드 스토리지는 어떤 경우에 사용하나요?"}, {"n": "799", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "클라우드 스토리지의 이점은 무엇인가요?"}, {"n": "807", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "클라우드 스토리지 서비스로 왜 Dropbox를 선택해야 하나요?"}, {"n": "149", "c": "login", "p": "auth_entry", "i": "high", "t": "아이디어 구상에서 완료까지, 모두 Dropbox에서"}, {"n": "1009", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "34", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "u": "/enterprise"}]}, {"path": "/features/productivity/electronic-signature", "title": "빠르고 안전하게 문서 전송 - Dropbox", "artifact": "p014_www_dropbox_com_features_productivity_electronic_signature", "cands": [{"n": "829", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox로 문서에 전자 서명을 하면 어떤 이점이 있나요?"}, {"n": "837", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox에서 전자 서명을 요청하는 방법은 무엇인가요?"}, {"n": "845", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "PDF 파일에는 어떻게 서명을 추가하나요?"}, {"n": "853", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "전자 서명과 수기 서명의 가장 큰 차이점은 무엇인가요?"}, {"n": "147", "c": "login", "p": "auth_entry", "i": "high", "t": "아이디어 구상에서 완료까지, 모두 Dropbox에서"}, {"n": "1128", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "34", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "u": "/enterprise"}]}, {"path": "/features", "title": "Dropbox란 무엇인가요? 보안 기능 개요 - Dropbox", "artifact": "p026_www_dropbox_com_features", "cands": [{"n": "395", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox는 어떤 기능을 제공하나요?"}, {"n": "403", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox는 어떤 용도로 활용할 수 있나요?"}, {"n": "411", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox의 작동 원리는 무엇인가요?"}, {"n": "419", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "Dropbox 계정은 어떻게 만드나요?"}, {"n": "620", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "378", "c": "modal", "p": "modal_open", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}, {"n": "26", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "27", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "34", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "41", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "42", "c": "nav", "p": "global_nav", "i": "medium", "u": "/enterprise"}]}, {"path": "/docsend", "title": "DocSend - Dropbox", "artifact": "p005_www_dropbox_com_docsend", "cands": [{"n": "158", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "문서와 동영상 분석"}, {"n": "167", "c": "tab", "p": "accordion_toggle", "i": "medium", "e": 1, "t": "고급 DocSend 기능"}, {"n": "184", "c": "link", "p": "external_link", "e": 1, "t": "후기 살펴보기", "u": "https://www.g2.com/products/dropbox-docsend/reviews"}, {"n": "341", "c": "login", "p": "auth_entry", "i": "high", "t": "Reclaim.ai", "u": "https://app.reclaim.ai/signup"}, {"n": "272", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "28", "c": "button", "p": "section_nav", "i": "high"}, {"n": "35", "c": "button", "p": "section_nav", "i": "high"}, {"n": "51", "c": "button", "p": "section_nav", "i": "high"}, {"n": "62", "c": "button", "p": "section_nav", "i": "high"}, {"n": "69", "c": "login", "p": "auth_entry", "i": "high", "u": "/register"}, {"n": "73", "c": "login", "p": "auth_entry", "i": "high", "u": "/login"}, {"n": "97", "c": "login", "p": "auth_entry", "i": "high", "u": "https://docsend.com/signup"}, {"n": "284", "c": "login", "p": "auth_entry", "i": "high", "u": "https://docsend.com/signup"}, {"n": "6", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "8", "c": "nav", "p": "global_nav", "i": "medium", "u": "/"}]}]}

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
Generate a QA suite for site 'dropbox' with augmentation: mix=balanced, persona=senior_qa, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

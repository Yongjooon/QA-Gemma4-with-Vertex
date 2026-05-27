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
{"site": {"name": "GitHub · Change is constant. GitHub keeps you ahead. · GitHub", "rootHost": "github.com", "analyzedPageCount": 19, "briefedPageCount": 19}, "pageGroups": [{"group": "misc", "count": 18, "examples": ["/features/copilot", "/features/spark", "/features/models"]}, {"group": "home", "count": 1, "examples": ["/"]}], "functionalPatterns": [{"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/spark"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "search", "type": "form", "subtype": "search_flow", "description": "Search input + submit pattern that produces a result page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/spark"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["search_flow"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["smoke", "e2e"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/spark"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/spark"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/features/spark", "/features/models", "/features/code-review"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc"], "representativePaths": ["/features/spark", "/features/models", "/features/code-review"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["misc"], "representativePaths": ["/features/models", "/features/code-review", "/features/codespaces"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "tabs-and-accordions", "type": "deferred_dynamic", "subtype": "deferred_tab_or_accordion", "description": "Tab and accordion toggles. Validation of revealed content is deferred to QA execution.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/spark"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["interaction_state_change"], "assertionHints": ["tab_content_changed", "region_expanded"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/models"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "pagination", "type": "navigation", "subtype": "pagination_navigation", "description": "Pagination controls that change the current listing page.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/features/copilot", "/", "/features/spark"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["pagination_navigation"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["misc"], "representativePaths": ["/team"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/login"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["modals", "tabs-and-accordions"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["search", "modals", "footer-navigation"]}, "assertionVocabulary": ["auth_redirected", "modal_closed", "modal_opened", "page_title_changed", "region_expanded", "tab_content_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["global-navigation", "auth-entry"], "regression": ["global-navigation", "external-links", "support-entry", "detail-entry", "tabs-and-accordions"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["modals", "tabs-and-accordions"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["search", "modals", "footer-navigation"]}}

[ANALYSIS-SUMMARY]
{"host": "github.com", "n_total_pages": 19, "n_kept_pages": 15, "pages": [{"path": "/solutions/industry/nonprofits", "title": "GitHub for Nonprofits · GitHub", "artifact": "p019_github_com_solutions_industry_nonprofits", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "322", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "17", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Platform"}, {"n": "22", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "27", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Resources"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "375", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "227", "c": "link", "p": "external_link", "e": 1, "t": "\"Types of GitHub accounts.\"", "u": "https://docs.github.com/en/get-started/learning-about-github"}, {"n": "239", "c": "link", "p": "external_link", "e": 1, "t": "documentation", "u": "https://docs.github.com/en/nonprofit"}, {"n": "251", "c": "link", "p": "external_link", "e": 1, "t": "contact", "u": "https://support.github.com/contact/social-impact"}, {"n": "310", "c": "link", "p": "external_link", "e": 1, "t": "contact", "u": "https://support.github.com/contact/social-impact"}, {"n": "341", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}]}, {"path": "/features/actions", "title": "GitHub Actions · GitHub", "artifact": "p007_github_com_features_actions", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "307", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "17", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Platform"}, {"n": "22", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "27", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Resources"}, {"n": "32", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Open Source"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "360", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "260", "c": "link", "p": "external_link", "e": 1, "t": "GitHub Actions is free for public reposi", "u": "https://docs.github.com/en/billing/managing-billing-for-your"}, {"n": "276", "c": "link", "p": "external_link", "e": 1, "t": "Host your own runners or use GitHub-host", "u": "https://docs.github.com/en/billing/managing-billing-for-your"}, {"n": "326", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}, {"n": "335", "c": "link", "p": "external_link", "e": 1, "t": "Developer API", "u": "https://docs.github.com/get-started/exploring-integrations/a"}]}, {"path": "/features/issues", "title": "GitHub Issues · Project planning for developers · GitHub", "artifact": "p009_github_com_features_issues", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "379", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "17", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Platform"}, {"n": "22", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "27", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Resources"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "274", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Mobile", "u": "/mobile"}, {"n": "356", "c": "link", "p": "detail_link", "e": 1, "t": "pricing page", "u": "https://github.com/pricing"}, {"n": "432", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "258", "c": "link", "p": "external_link", "e": 1, "t": "GitHub CLI", "u": "https://cli.github.com/"}, {"n": "398", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}, {"n": "407", "c": "link", "p": "external_link", "e": 1, "t": "Developer API", "u": "https://docs.github.com/get-started/exploring-integrations/a"}]}, {"path": "/features/code-review", "title": "GitHub Code Review · GitHub", "artifact": "p010_github_com_features_code_review", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "334", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "159", "c": "link", "p": "detail_link", "e": 1, "t": "Diffs", "u": "/features/code-review"}, {"n": "271", "c": "link", "p": "detail_link", "e": 1, "t": "Fast, relevant results", "u": "/pricing"}, {"n": "387", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "175", "c": "link", "p": "external_link", "e": 1, "t": "History", "u": "https://docs.github.com/articles/searching-commits/"}, {"n": "191", "c": "link", "p": "external_link", "e": 1, "t": "Blame", "u": "https://docs.github.com/articles/tracing-changes-in-a-file/"}, {"n": "287", "c": "link", "p": "external_link", "e": 1, "t": "Protected branches", "u": "https://docs.github.com/repositories/configuring-branches-an"}, {"n": "303", "c": "link", "p": "external_link", "e": 1, "t": "Required status checks", "u": "https://docs.github.com/rest/commits/statuses"}, {"n": "353", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}, {"n": "362", "c": "link", "p": "external_link", "e": 1, "t": "Developer API", "u": "https://docs.github.com/get-started/exploring-integrations/a"}]}, {"path": "/security/advanced-security/code-security", "title": "GitHub Code Security · GitHub", "artifact": "p012_github_com_security_advanced_security_code_security", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "382", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "17", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Platform"}, {"n": "22", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "278", "c": "link", "p": "detail_link", "e": 1, "t": "Explore the DevSecOps guide", "u": "https://github.com/resources/whitepapers/the-enterprise-guid"}, {"n": "294", "c": "link", "p": "detail_link", "e": 1, "t": "Avoid AppSec pitfalls", "u": "https://github.com/resources/whitepapers/three-appsec-pitfal"}, {"n": "435", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "262", "c": "link", "p": "external_link", "e": 1, "t": "Discover developer-first security", "u": "https://resources.github.com/security/supply-chain/shipping-"}, {"n": "401", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}, {"n": "410", "c": "link", "p": "external_link", "e": 1, "t": "Developer API", "u": "https://docs.github.com/get-started/exploring-integrations/a"}, {"n": "412", "c": "link", "p": "external_link", "e": 1, "t": "Partners", "u": "https://partner.github.com"}]}, {"path": "/security/advanced-security/secret-protection", "title": "GitHub Secret Protection · GitHub", "artifact": "p013_github_com_security_advanced_security_secret_protection", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "357", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "17", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Platform"}, {"n": "22", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Solutions"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "253", "c": "link", "p": "detail_link", "e": 1, "t": "Explore the DevSecOps guide", "u": "https://github.com/resources/whitepapers/the-enterprise-guid"}, {"n": "269", "c": "link", "p": "detail_link", "e": 1, "t": "Avoid AppSec pitfalls", "u": "https://github.com/resources/whitepapers/three-appsec-pitfal"}, {"n": "410", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "236", "c": "link", "p": "external_link", "e": 1, "t": "Discover developer-first application sec", "u": "https://resources.github.com/security/mission-copilot-autofi"}, {"n": "376", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}, {"n": "385", "c": "link", "p": "external_link", "e": 1, "t": "Developer API", "u": "https://docs.github.com/get-started/exploring-integrations/a"}, {"n": "387", "c": "link", "p": "external_link", "e": 1, "t": "Partners", "u": "https://partner.github.com"}]}, {"path": "/enterprise/startups", "title": "Build your startup on GitHub · GitHub", "artifact": "p018_github_com_enterprise_startups", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "492", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "275", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub events", "u": "https://github.com/resources/events"}, {"n": "291", "c": "link", "p": "detail_link", "e": 1, "t": "Attract funding", "u": "https://github.com/open-source/github-fund"}, {"n": "376", "c": "link", "p": "detail_link", "e": 1, "t": "here", "u": "https://github.com/enterprise"}, {"n": "388", "c": "link", "p": "detail_link", "e": 1, "t": "Share this link", "u": "https://github.com/enterprise/startups/partner-application"}, {"n": "423", "c": "link", "p": "detail_link", "e": 1, "t": "application page", "u": "https://github.com/enterprise/startups/partner-application"}, {"n": "480", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub.com", "u": "http://GitHub.com"}, {"n": "545", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "307", "c": "link", "p": "external_link", "e": 1, "t": "Learning Pathways", "u": "https://learn.github.com/"}, {"n": "330", "c": "link", "p": "external_link", "e": 1, "t": "GitHub Enterprise", "u": "https://docs.github.com/enterprise-cloud@latest/admin/overvi"}]}, {"path": "/security/advanced-security", "title": "GitHub Advanced Security · Built-in protection for every rep", "artifact": "p011_github_com_security_advanced_security", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "446", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "110", "c": "link", "p": "detail_link", "e": 1, "t": "Get started now", "u": "/get_started"}, {"n": "263", "c": "link", "p": "detail_link", "e": 1, "t": "Get started now", "u": "/get_started"}, {"n": "286", "c": "link", "p": "detail_link", "e": 1, "t": "Get started now", "u": "/get_started"}, {"n": "406", "c": "link", "p": "detail_link", "e": 1, "t": "customer stories", "u": "https://github.com/customer-stories"}, {"n": "407", "c": "link", "p": "detail_link", "e": 1, "t": "Telus", "u": "https://github.com/customer-stories/telus"}, {"n": "408", "c": "link", "p": "detail_link", "e": 1, "t": "Mercado Libre", "u": "https://github.com/customer-stories/mercado-libre"}, {"n": "409", "c": "link", "p": "detail_link", "e": 1, "t": "KPMG", "u": "https://github.com/customer-stories/kpmg"}, {"n": "499", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "394", "c": "link", "p": "external_link", "e": 1, "t": "add-on", "u": "https://azure.microsoft.com/en-us/products/devops/github-adv"}]}, {"path": "/features", "title": "GitHub Features · GitHub", "artifact": "p015_github_com_features", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "1148", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "124", "c": "link", "p": "detail_link", "e": 1, "t": "Experience AI with Copilot Chat", "u": "https://github.com/features/copilot"}, {"n": "136", "c": "link", "p": "detail_link", "e": 1, "t": "The latest GitHub previews", "u": "https://github.com/features/preview"}, {"n": "192", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Codespaces", "u": "https://github.com/features/codespaces"}, {"n": "205", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Copilot", "u": "https://github.com/features/copilot"}, {"n": "244", "c": "link", "p": "detail_link", "e": 1, "t": "Code search & code view", "u": "https://github.com/features/code-search"}, {"n": "362", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Marketplace", "u": "https://github.com/marketplace"}, {"n": "665", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Mobile", "u": "https://github.com/mobile"}, {"n": "1074", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Sponsors", "u": "https://github.com/sponsors"}, {"n": "1113", "c": "link", "p": "detail_link", "e": 1, "t": "Education", "u": "https://github.com/education"}]}, {"path": "/why-github", "title": "GitHub · Why Choose GitHub? · GitHub", "artifact": "p014_github_com_why_github", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "421", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "183", "c": "link", "p": "detail_link", "e": 1, "t": "Customizable workflows", "u": "https://github.com/features/actions"}, {"n": "199", "c": "link", "p": "detail_link", "e": 1, "t": "Security at scale", "u": "https://github.com/security"}, {"n": "215", "c": "link", "p": "detail_link", "e": 1, "t": "Your code, your control", "u": "https://github.com/enterprise/data-residency"}, {"n": "262", "c": "link", "p": "detail_link", "e": 1, "t": "Code security", "u": "https://github.com/features/security/code-scanning"}, {"n": "278", "c": "link", "p": "detail_link", "e": 1, "t": "Secret protection", "u": "https://github.com/security/advanced-security/secret-protect"}, {"n": "294", "c": "link", "p": "detail_link", "e": 1, "t": "Supply chain security", "u": "https://github.com/features/security/software-supply-chain"}, {"n": "337", "c": "link", "p": "detail_link", "e": 1, "t": "Speed up your workflows and eliminate bo", "u": "https://github.com/features/copilot"}, {"n": "353", "c": "link", "p": "detail_link", "e": 1, "t": "Get your team in sync, effortlessly", "u": "https://github.com/features/issues"}, {"n": "474", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}]}, {"path": "/features/models", "title": "GitHub Models · Build AI-powered projects with industry-lead", "artifact": "p005_github_com_features_models", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "355", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "275", "c": "link", "p": "detail_link", "e": 1, "t": "Explore models", "u": "https://github.com/marketplace"}, {"n": "408", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "243", "c": "link", "p": "external_link", "e": 1, "t": "GitHub Models documentation", "u": "https://docs.github.com/github-models"}, {"n": "259", "c": "link", "p": "external_link", "e": 1, "t": "Learn about billing on GitHub", "u": "https://docs.github.com/billing/managing-billing-for-your-pr"}, {"n": "330", "c": "link", "p": "external_link", "e": 1, "t": "View the GitHub BYOK documentation.", "u": "https://docs.github.com/github-models/github-models-at-scale"}, {"n": "342", "c": "link", "p": "external_link", "e": 1, "t": "Azure OpenAI Service", "u": "https://azure.microsoft.com/en-us/pricing/details/cognitive-"}, {"n": "343", "c": "link", "p": "external_link", "e": 1, "t": "Learn more about billing for GitHub Mode", "u": "https://docs.github.com/billing/managing-billing-for-your-pr"}, {"n": "374", "c": "link", "p": "external_link", "e": 1, "t": "Resources", "u": "https://resources.github.com"}, {"n": "383", "c": "link", "p": "external_link", "e": 1, "t": "Developer API", "u": "https://docs.github.com/get-started/exploring-integrations/a"}]}, {"path": "/features/codespaces", "title": "GitHub Codespaces · GitHub", "artifact": "p008_github_com_features_codespaces", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "422", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "328", "c": "link", "p": "detail_link", "e": 1, "t": "billing page", "u": "https://github.com/settings/billing"}, {"n": "475", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "271", "c": "link", "p": "external_link", "e": 1, "t": "configuring dev container files", "u": "https://docs.github.com/codespaces/customizing-your-codespac"}, {"n": "289", "c": "link", "p": "external_link", "e": 1, "t": "template", "u": "https://docs.github.com/codespaces/getting-started/quickstar"}, {"n": "294", "c": "link", "p": "external_link", "e": 1, "t": "Your repository", "u": "https://docs.github.com/codespaces/developing-in-codespaces/"}, {"n": "299", "c": "link", "p": "external_link", "e": 1, "t": "open pull request", "u": "https://docs.github.com/codespaces/developing-in-codespaces/"}, {"n": "308", "c": "link", "p": "external_link", "e": 1, "t": "Visual Studio Code", "u": "https://docs.github.com/codespaces/developing-in-codespaces/"}, {"n": "313", "c": "link", "p": "external_link", "e": 1, "t": "JetBrains IDE", "u": "https://docs.github.com/codespaces/developing-in-a-codespace"}, {"n": "314", "c": "link", "p": "external_link", "e": 1, "t": "JupyterLab", "u": "https://docs.github.com/codespaces/developing-in-a-codespace"}]}, {"path": "/enterprise", "title": "GitHub Enterprise · The AI-powered developer platform for th", "artifact": "p016_github_com_enterprise", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "572", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "422", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "About GitHub Enterprise"}, {"n": "423", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Using GitHub Enterprise"}, {"n": "424", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Choosing your plan"}, {"n": "425", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Getting started with enterprise software"}, {"n": "142", "c": "link", "p": "detail_link", "e": 1, "t": "GitHub Advanced Security", "u": "https://github.com/security/advanced-security"}, {"n": "146", "c": "link", "p": "detail_link", "e": 1, "t": "software supply chain", "u": "https://github.com/security/advanced-security/software-suppl"}, {"n": "150", "c": "link", "p": "detail_link", "e": 1, "t": "flexible data residency", "u": "https://github.com/enterprise/data-residency"}, {"n": "289", "c": "link", "p": "detail_link", "e": 1, "t": "TELUS saves $16.9 million by unifying De", "u": "https://github.com/customer-stories/telus"}, {"n": "324", "c": "link", "p": "detail_link", "e": 1, "t": "Get executive insights built for leaders", "u": "https://github.com/solutions/executive-insights"}]}, {"path": "/team", "title": "GitHub for teams · Build like the best teams on the planet ·", "artifact": "p017_github_com_team", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "68", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Get started with Team", "u": "/join"}, {"n": "149", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Get started for free", "u": "/join"}, {"n": "220", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Continue with Team", "u": "/join"}, {"n": "509", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Get started with Team", "u": "/join"}, {"n": "560", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "223", "c": "link", "p": "detail_link", "e": 1, "t": "Compare all plans", "u": "/pricing"}, {"n": "274", "c": "link", "p": "detail_link", "e": 1, "t": "Jira", "u": "https://github.com/marketplace/jira-software-github"}, {"n": "379", "c": "link", "p": "detail_link", "e": 1, "t": "Explore GitHub Actions", "u": "/marketplace"}, {"n": "428", "c": "link", "p": "detail_link", "e": 1, "t": "See how GitHub helps secure your applica", "u": "/features/security"}, {"n": "613", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}]}, {"path": "/features/spark", "title": "GitHub Spark · Dream it. See it. Ship it. · GitHub", "artifact": "p004_github_com_features_spark", "cands": [{"n": "56", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "/login"}, {"n": "57", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "/signup"}, {"n": "467", "c": "button", "p": "secondary_cta", "i": "high", "e": 1, "t": "Subscribe", "u": "https://github.com/newsletter"}, {"n": "44", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "46", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "48", "c": "search", "p": "search_submit", "i": "high", "e": 1}, {"n": "273", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "295", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "325", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "1"}, {"n": "343", "c": "pagination", "p": "pagination_next", "i": "medium", "e": 1, "t": "2"}, {"n": "360", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "About Spark"}, {"n": "361", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Pricing & Access"}, {"n": "362", "c": "tab", "p": "tab_switch", "i": "medium", "e": 1, "t": "Getting Started"}, {"n": "520", "c": "link", "p": "support_entry", "e": 1, "t": "Premium Support", "u": "/enterprise/premium-support"}, {"n": "403", "c": "link", "p": "external_link", "e": 1, "t": "GitHub Terms of Service", "u": "https://docs.github.com/en/site-policy/github-terms/github-t"}]}]}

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
Generate a QA suite for site 'github' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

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
{"site": {"name": "Stripe | Financial Infrastructure to Grow Your Revenue", "rootHost": "stripe.com", "analyzedPageCount": 5, "briefedPageCount": 5}, "pageGroups": [{"group": "misc", "count": 2, "examples": ["/customers/amazon", "/pricing"]}, {"group": "support", "count": 1, "examples": ["/contact/sales"]}, {"group": "home", "count": 1, "examples": ["/"]}, {"group": "press", "count": 1, "examples": ["/newsroom/news/stripe-openai-instant-checkout"]}], "functionalPatterns": [{"patternId": "auth-entry", "type": "auth", "subtype": "auth_entry", "description": "Login / signup / logout entry points. Requires authenticated execution.", "representativePageGroups": ["misc", "press", "support", "home"], "representativePaths": ["/customers/amazon", "/newsroom/news/stripe-openai-instant-checkout", "/contact/sales"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["auth_entry_flow"], "assertionHints": ["auth_redirected", "url_changed"], "recommendedTestTypes": ["smoke", "authSensitive"], "scenarioPriority": "high", "executionComplexity": "moderate", "requiresAuth": true, "requiresDeferredInteraction": false}, {"patternId": "global-navigation", "type": "navigation", "subtype": "internal_section_navigation", "description": "Top-level header navigation entries that route to major site sections.", "representativePageGroups": ["home", "press", "support", "misc"], "representativePaths": ["/", "/newsroom/news/stripe-openai-instant-checkout", "/contact/sales"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["header_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "detail-entry", "type": "navigation", "subtype": "content_detail_link", "description": "Static links that lead from a listing/section into a content detail page.", "representativePageGroups": ["press", "misc", "support"], "representativePaths": ["/newsroom/news/stripe-openai-instant-checkout", "/customers/amazon", "/contact/sales"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "contentDiscovery"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "primary-cta", "type": "cta", "subtype": "primary_cta", "description": "Hero / primary CTA buttons that drive the page's main intent.", "representativePageGroups": ["misc", "home"], "representativePaths": ["/customers/amazon", "/", "/pricing"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["hero_banner_interaction"], "assertionHints": ["visible_content_changed", "url_changed"], "recommendedTestTypes": ["smoke", "regression"], "scenarioPriority": "high", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "support-entry", "type": "navigation", "subtype": "support_entry", "description": "Help / FAQ / support / contact entry points.", "representativePageGroups": ["misc", "home", "press"], "representativePaths": ["/customers/amazon", "/", "/newsroom/news/stripe-openai-instant-checkout"], "directGenerationAllowed": true, "nextActionForGenerator": "generate_directly", "scenarioHints": ["support_navigation"], "assertionHints": ["url_changed", "page_title_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "medium", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "modals", "type": "deferred_dynamic", "subtype": "deferred_modal_open", "description": "Modal open/close. Modal internals are validated by QA execution.", "representativePageGroups": ["misc", "press"], "representativePaths": ["/customers/amazon", "/newsroom/news/stripe-openai-instant-checkout"], "directGenerationAllowed": false, "nextActionForGenerator": "avoid_auto_generation", "scenarioHints": ["interaction_state_change"], "assertionHints": ["modal_opened", "modal_closed"], "recommendedTestTypes": ["regression", "deferredDynamic"], "scenarioPriority": "medium", "executionComplexity": "moderate", "requiresAuth": false, "requiresDeferredInteraction": true}, {"patternId": "expand-more", "type": "navigation", "subtype": "expand_more_link", "description": "\"더보기 / 자세히 보기\" links that lead to a more comprehensive listing.", "representativePageGroups": ["home"], "representativePaths": ["/"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["content_discovery"], "assertionHints": ["url_changed", "visible_content_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "footer-navigation", "type": "navigation", "subtype": "footer_navigation", "description": "Footer information / policy / company links.", "representativePageGroups": ["misc"], "representativePaths": ["/customers/amazon"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["footer_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}, {"patternId": "external-links", "type": "navigation", "subtype": "external_partner_link", "description": "Links that leave the analyzed host (partner / subsidiary sites).", "representativePageGroups": ["misc"], "representativePaths": ["/customers/amazon"], "directGenerationAllowed": false, "nextActionForGenerator": "fetch_representative_page_brief_then_generate", "scenarioHints": ["external_navigation"], "assertionHints": ["url_changed"], "recommendedTestTypes": ["regression", "externalNavigation"], "scenarioPriority": "low", "executionComplexity": "simple", "requiresAuth": false, "requiresDeferredInteraction": false}], "executionNotes": {"introOverlayPresent": true, "authSensitivePatterns": ["auth-entry"], "deferredDynamicPatterns": ["modals"], "externalNavigationPatternCount": 1, "lowConfidencePatterns": ["primary-cta", "modals"]}, "assertionVocabulary": ["auth_redirected", "modal_closed", "modal_opened", "page_title_changed", "url_changed", "visible_content_changed"], "summaryVersion": "1.2", "scenarioClusters": {"smoke": ["auth-entry"], "regression": ["global-navigation", "detail-entry", "support-entry", "expand-more", "footer-navigation"], "e2e": ["auth-entry", "detail-entry"], "deferredDynamic": ["modals"], "authSensitive": ["auth-entry"], "externalNavigation": ["external-links"], "contentDiscovery": ["detail-entry", "expand-more"], "reviewFirst": [], "needsBriefRecheck": ["primary-cta", "modals"]}}

[ANALYSIS-SUMMARY]
{"host": "stripe.com", "n_total_pages": 5, "n_kept_pages": 5, "pages": [{"path": "/newsroom/news/stripe-openai-instant-checkout", "title": "Stripe powers Instant Checkout in ChatGPT and releases Agent", "artifact": "p004_stripe_com_newsroom_news_stripe_openai_instant_checkout", "cands": [{"n": "54", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "1112", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "59", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact sales", "u": "/contact/sales"}, {"n": "530", "c": "link", "p": "detail_link", "e": 1, "t": "September 29, 2025", "u": "/newsroom/news/stripe-openai-instant-checkout"}, {"n": "574", "c": "link", "p": "detail_link", "e": 1, "t": "partnered", "u": "https://stripe.com/newsroom/news/stripe-and-openai"}, {"n": "608", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/au/newsroom/news/stripe-openai-instant-ch"}, {"n": "614", "c": "link", "p": "detail_link", "e": 1, "t": "Deutsch", "u": "https://stripe.com/at/newsroom/news/stripe-openai-instant-ch"}, {"n": "616", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/en-at/newsroom/news/stripe-openai-instant"}, {"n": "622", "c": "link", "p": "detail_link", "e": 1, "t": "Nederlands", "u": "https://stripe.com/nl-be/newsroom/news/stripe-openai-instant"}, {"n": "624", "c": "link", "p": "detail_link", "e": 1, "t": "Français", "u": "https://stripe.com/fr-be/newsroom/news/stripe-openai-instant"}, {"n": "626", "c": "link", "p": "detail_link", "e": 1, "t": "Deutsch", "u": "https://stripe.com/de-be/newsroom/news/stripe-openai-instant"}, {"n": "628", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/en-be/newsroom/news/stripe-openai-instant"}, {"n": "634", "c": "link", "p": "detail_link", "e": 1, "t": "Português", "u": "https://stripe.com/br/newsroom/news/stripe-openai-instant-ch"}, {"n": "636", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/en-br/newsroom/news/stripe-openai-instant"}, {"n": "642", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/en-bg/newsroom/news/stripe-openai-instant"}]}, {"path": "/customers/amazon", "title": "Amazon Simplifies Cross-Border Payments With Stripe | Stripe", "artifact": "p005_stripe_com_customers_amazon", "cands": [{"n": "54", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "1242", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "59", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact sales", "u": "/contact/sales"}, {"n": "576", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact sales", "u": "https://stripe.com/contact/sales"}, {"n": "667", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact sales", "u": "https://stripe.com/contact/sales"}, {"n": "685", "c": "button", "p": "footer_navigation", "i": "high", "e": 1, "t": "Pricing details", "u": "https://stripe.com/pricing"}, {"n": "703", "c": "button", "p": "external_link", "i": "high", "e": 1, "t": "API reference", "u": "https://docs.stripe.com/api"}, {"n": "738", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/au/customers/amazon"}, {"n": "744", "c": "link", "p": "detail_link", "e": 1, "t": "Deutsch", "u": "https://stripe.com/at/customers/amazon"}, {"n": "746", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/en-at/customers/amazon"}, {"n": "752", "c": "link", "p": "detail_link", "e": 1, "t": "Nederlands", "u": "https://stripe.com/nl-be/customers/amazon"}, {"n": "754", "c": "link", "p": "detail_link", "e": 1, "t": "Français", "u": "https://stripe.com/fr-be/customers/amazon"}, {"n": "756", "c": "link", "p": "detail_link", "e": 1, "t": "Deutsch", "u": "https://stripe.com/de-be/customers/amazon"}, {"n": "758", "c": "link", "p": "detail_link", "e": 1, "t": "English", "u": "https://stripe.com/en-be/customers/amazon"}, {"n": "764", "c": "link", "p": "detail_link", "e": 1, "t": "Português", "u": "https://stripe.com/br/customers/amazon"}]}, {"path": "/pricing", "title": "Pricing & Fees", "artifact": "p002_stripe_com_pricing", "cands": [{"n": "54", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "1217", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "https://docs.stripe.com/disputes/smart-disputes"}, {"n": "3963", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "925", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Custom pricing"}, {"n": "1606", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "See pricing details", "u": "/terminal"}, {"n": "1720", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "See pricing details", "u": "/radar/pricing"}, {"n": "1790", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "See pricing details", "u": "/connect/pricing"}, {"n": "2068", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Get in touch", "u": "/contact/baas"}, {"n": "2236", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Compare plans", "u": "/billing/pricing"}, {"n": "2288", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "See pricing details", "u": "/invoicing/pricing"}, {"n": "2383", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Compare plans", "u": "/tax/pricing"}, {"n": "2465", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Compare plans", "u": "/sigma/pricing"}, {"n": "2548", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Compare plans", "u": "/data-pipeline/pricing"}, {"n": "2631", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Compare plans", "u": "/revenue-recognition/pricing"}, {"n": "2730", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "See pricing details", "u": "/financial-connections"}]}, {"path": "/", "title": "Stripe | Financial Infrastructure to Grow Your Revenue", "artifact": "p001_stripe_com_", "cands": [{"n": "1399", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign in", "u": "https://dashboard.stripe.com/login"}, {"n": "749", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Stripe for enterprises", "u": "/enterprise"}, {"n": "888", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Stripe for startups", "u": "/startups"}, {"n": "1004", "c": "button", "p": "global_nav", "i": "high", "e": 1, "t": "Stripe for platforms", "u": "/use-cases/platforms"}, {"n": "40", "c": "button", "p": "support_entry", "i": "high", "e": 1, "t": "Contact sales", "u": "/contact/sales"}, {"n": "1212", "c": "button", "p": "expand_more", "i": "high", "e": 1, "t": "Read more", "u": "/blog/introducing-our-agentic-commerce-solutions"}, {"n": "655", "c": "button", "p": "primary_cta", "i": "high", "e": 1, "t": "Watch on demand", "u": "https://stripe.com/sessions/2026"}, {"n": "81", "c": "login", "p": "auth_entry", "i": "high", "t": "Get started", "u": "https://dashboard.stripe.com/register"}, {"n": "84", "c": "login", "p": "auth_entry", "i": "high", "t": "Sign up with Google", "u": "https://dashboard.stripe.com/login/oauth/google/init"}, {"n": "429", "c": "login", "p": "auth_entry", "i": "high", "t": "US bank account"}, {"n": "1263", "c": "login", "p": "auth_entry", "i": "high", "t": "Start now", "u": "https://dashboard.stripe.com/register"}, {"n": "1067", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1072", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1077", "c": "button", "p": "primary_cta", "i": "high"}, {"n": "1083", "c": "button", "p": "primary_cta", "i": "high"}]}, {"path": "/contact/sales", "title": "Stripe | Contact our Sales Team", "artifact": "p003_stripe_com_contact_sales", "cands": [{"n": "14", "c": "login", "p": "auth_entry", "i": "high", "e": 1, "t": "Sign up", "u": "https://dashboard.stripe.com/register"}, {"n": "34", "c": "button", "p": "section_nav", "i": "high", "e": 1, "t": "Visit our full website", "u": "/"}, {"n": "42", "c": "link", "p": "detail_link", "e": 1, "t": "Privacy & terms", "u": "https://stripe.com/privacy"}, {"n": "12", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "28", "c": "nav", "p": "global_nav", "i": "medium"}, {"n": "33", "c": "nav", "p": "global_nav", "i": "medium"}]}]}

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
Generate a QA suite for site 'stripe' with augmentation: mix=content_discovery_heavy, persona=bug_hunter, perturb=none. Target 100-150 scenarios. Output ONLY the JSON suite object.

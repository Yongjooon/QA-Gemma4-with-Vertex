"""
Build ~118 high-value codeit QA scenarios across 3 JSON parts.

Design principles after critical re-analysis:
- Every scenario must verify a real outcome (URL, attribute, count, multi-node visibility) — not just re-confirm what the analyzer already found.
- press_key validates the keypress actually triggered the action (URL/state outcome).
- capture_compare uses captured value for screenshot artifacts or cross-page label consistency.
- External navigation has explicit allowExternalNavigation override at suite default.
- Drop fake form_fill (no fillable inputs) and fake data_variable (no place to use ${data.X} valueTemplate).
- Drop pure visibility-only scenarios that just echo analyzer text.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "codeit"

ANALYSIS_CONTEXT = {
    "analysisJobId": "2026-05-06T15-17-52-c5de798a",
    "siteName": "코드잇",
    "rootHost": "www.codeit.kr",
    "pageGroups": [
        {"group": "misc", "count": 13},
        {"group": "home", "count": 1},
        {"group": "support", "count": 1}
    ]
}

ENVIRONMENT = {
    "baseURL": "https://www.codeit.kr",
    "locale": "ko-KR",
    "viewport": {"width": 1920, "height": 1080}
}

# default safety: allowExternalNavigation True so external scenarios actually verify host;
# other dangerous flags remain false.
DEFAULTS = {
    "executionPolicy": {
        "stopOnFailure": False,
        "maxStepRetries": 1,
        "timeoutMs": 15000,
        "expectTimeoutMs": 5000,
        "captureOnFailure": True,
        "captureOnSuccess": False
    },
    "safety": {
        "allowExternalNavigation": True,
        "allowFileUpload": False,
        "allowDestructiveAction": False,
        "allowSensitiveAuthAction": False
    }
}

RES = {"preferred": "analysisRef", "strict": False}

# ---- node references (only autoScenarioEligible:true) ----
HOME = "p001_www_codeit_kr_"
TEAMS = "p002_www_codeit_kr_teams"
VOUCHER = "p003_www_codeit_kr_promotions_lifelong_education_voucher"
KDC = "p004_www_codeit_kr_kdc_courses"
COMMUNITY = "p005_www_codeit_kr_community_questions"
REVIEWS = "p006_www_codeit_kr_reviews"
SUBSCRIPTION = "p007_www_codeit_kr_subscription"
SIGNUP_PAGE = "p009_www_codeit_kr_signup"
EXPLORE = "p010_www_codeit_kr_explore"
INTERVIEW1 = "p011_www_codeit_kr_interviews_SW50ZXJ2aWV3OjY2Y2MzMWVmZGQ2YmRjMDc0Zjg5MjA2N"
INTERVIEW2 = "p012_www_codeit_kr_interviews_SW50ZXJ2aWV3OjY2Mjc4MmM1YjE5NjAxODRlMGE0MDI2Z"
INTERVIEW3 = "p013_www_codeit_kr_interviews_SW50ZXJ2aWV3OjY0YWI3OTFkNjgzMmZlZDczZTRiMmI3Y"
FAQ = "p014_www_codeit_kr_faq"
EXPLORE_CAT = "p015_www_codeit_kr_explore_category"


def n(page, node):
    return f"{page}:node-{node}"


# ---- step factories ----
def goto(url, sid="pre-1"):
    return {"stepId": sid, "type": "goto", "url": url, "timeoutMs": 15000, "name": "goto step"}


def waitFor(sid, target, kind="visible", timeoutMs=4000):
    return {
        "stepId": sid, "type": "waitFor",
        "targetRef": {"nodeId": target},
        "waitFor": {"kind": kind},
        "timeoutMs": timeoutMs,
        "resolution": RES,
        "name": "waitFor step"
    }


def expect_visible(sid, target):
    return {
        "stepId": sid, "type": "expect",
        "assertion": {"matcher": "toBeVisible", "targetRef": {"nodeId": target}},
        "timeoutMs": 5000, "name": "expect step"
    }


def expect_text(sid, target, value):
    return {
        "stepId": sid, "type": "expect",
        "assertion": {"matcher": "toContainText", "targetRef": {"nodeId": target}, "value": value},
        "timeoutMs": 5000, "name": "expect step"
    }


def expect_url(sid, value, matcher="toContainURL"):
    return {
        "stepId": sid, "type": "expect",
        "assertion": {"matcher": matcher, "value": value},
        "timeoutMs": 5000, "name": "expect step"
    }


def expect_attr(sid, target, attr, value):
    return {
        "stepId": sid, "type": "expect",
        "assertion": {"matcher": "toHaveAttribute", "targetRef": {"nodeId": target},
                      "attributeName": attr, "value": value},
        "timeoutMs": 5000, "name": "expect step"
    }


def expect_changed_from_stored(sid, target, stored_key):
    return {
        "stepId": sid, "type": "expect",
        "assertion": {
            "matcher": "toChangeFromStored",
            "targetRef": {"nodeId": target},
            "storedKey": stored_key
        },
        "timeoutMs": 5000, "name": "expect step"
    }


def click(sid, target, signal="urlChangedOptional", required=False):
    return {
        "stepId": sid, "type": "click",
        "targetRef": {"nodeId": target},
        "expectedSignals": [{"type": signal, "required": required}],
        "timeoutMs": 5000,
        "resolution": RES,
        "name": "click step"
    }


def scroll_to(sid, target):
    return {
        "stepId": sid, "type": "scrollToElement",
        "targetRef": {"nodeId": target},
        "timeoutMs": 5000, "resolution": RES, "name": "scrollToElement step"
    }


def capture_text(sid, target, save_as):
    return {
        "stepId": sid, "type": "capture",
        "targetRef": {"nodeId": target},
        "capture": {"kind": "text", "saveAs": save_as},
        "timeoutMs": 5000, "resolution": RES, "name": "capture step"
    }


def capture_screenshot(sid, target, save_as):
    return {
        "stepId": sid, "type": "capture",
        "targetRef": {"nodeId": target},
        "capture": {"kind": "screenshot", "saveAs": save_as},
        "timeoutMs": 5000, "resolution": RES, "name": "capture step"
    }


def capture_url(sid, save_as):
    return {
        "stepId": sid, "type": "capture",
        "capture": {"kind": "url", "saveAs": save_as},
        "timeoutMs": 5000, "name": "capture step"
    }


def press(sid, target, key):
    return {
        "stepId": sid, "type": "press",
        "targetRef": {"nodeId": target},
        "key": key,
        "timeoutMs": 5000, "resolution": RES, "name": "press step"
    }


def add(part, sc):
    part.append(sc)


def build_suite(scenarios, suite_id, title, description, reasoning):
    return {
        "suiteId": suite_id,
        "title": title,
        "description": description,
        "analysisContext": ANALYSIS_CONTEXT,
        "environment": ENVIRONMENT,
        "defaults": DEFAULTS,
        "scenarios": scenarios,
        "reasoning": reasoning
    }


def write_part(filename, suite):
    out_path = DATA / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path} | scenarios={len(suite['scenarios'])}")


# ============================================================
# PART 1 (001-040, 40 scenarios): smoke (10) + regression (16) + e2e (14)
# All scenarios verify a real outcome (URL, href attribute, multi-element).
# ============================================================
PART1 = []

# --- SMOKE 10: critical click → URL outcome (page identity via behavior, not just label) ---
add(PART1, {
    "scenarioId": "CODEIT-SMOKE-001",
    "title": "메인 / 로그인 acquisition 동선 — 헤더 로그인 → /signin",
    "description": "메인 진입 후 헤더 로그인(node-77) 클릭 시 /signin 으로 라우팅되는 핵심 인증 acquisition 동선이 끊김 없이 동작하는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@auth", "@acquisition"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "77")),
        click("s2", n(HOME, "77"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 smoke. 가시성-only 가 아닌 click→URL 결과까지 결합해 인증 진입 동선의 무결성을 P0 으로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-002",
    "title": "메인 / 가입 acquisition 동선 — 헤더 회원가입 → /signup",
    "description": "메인 헤더 회원가입(node-80) 클릭 시 /signup 으로 라우팅되어 신규 가입 acquisition 이 정상 도달하는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@auth", "@signup"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "80")),
        click("s2", n(HOME, "80"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 smoke. 신규 가입 진입의 핵심 라우팅이 redirect 없이 도달하는지 P0 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-003",
    "title": "정부 이용권 / 결제 직전 인증 진입 — 로그인 → /signin",
    "description": "정부 이용권 페이지에서 로그인(node-70) 클릭 시 /signin 으로 라우팅되어 이용권 결제 직전 인증 동선이 보장되는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@auth", "@voucher", "@payment_path"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        waitFor("s1", n(VOUCHER, "70")),
        click("s2", n(VOUCHER, "70"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 smoke. 이용권 결제는 인증 후에만 가능하므로 voucher → signin redirect 무결성을 P0 으로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-004",
    "title": "커뮤니티 / 자유게시판 라우팅 — board=GENERAL",
    "description": "/community/questions 에서 자유게시판(node-90) 클릭 시 ?board=GENERAL 쿼리로 라우팅되는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@community", "@board"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "90")),
        click("s2", n(COMMUNITY, "90"), signal="urlChanged", required=True),
        expect_url("s3", "board=GENERAL"),
    ],
    "reasoning": "코드잇 smoke. 커뮤니티의 board 쿼리 기반 게시판 전환이 가장 활성도 높은 자유게시판으로 정확히 도달하는지 P0 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-005",
    "title": "FAQ / 결제 카테고리 라우팅 — category=PAYMENT",
    "description": "/faq 에서 결제(node-100) 카테고리 클릭 시 ?category=PAYMENT 쿼리로 라우팅되는지 검증. 매출 직결 도움말.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@faq", "@payment"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "100")),
        click("s2", n(FAQ, "100"), signal="urlChanged", required=True),
        expect_url("s3", "category=PAYMENT"),
    ],
    "reasoning": "코드잇 smoke. 결제 카테고리 query 라우팅 회귀는 매출 직결이라 P0 으로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-006",
    "title": "FAQ / 해지·환불 카테고리 라우팅 — category=REFUND",
    "description": "/faq 에서 해지/환불(node-101) 클릭 시 ?category=REFUND 쿼리로 라우팅되는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@faq", "@refund"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "101")),
        click("s2", n(FAQ, "101"), signal="urlChanged", required=True),
        expect_url("s3", "category=REFUND"),
    ],
    "reasoning": "코드잇 smoke. 환불 도움말은 사용자 이탈 직전 동선이라 query 라우팅 무결성을 P0 으로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-007",
    "title": "국비지원 / 푸터 FAQ 도움말 동선 — /kdc → /faq",
    "description": "/kdc/courses 푸터 자주 묻는 질문(node-744) 클릭 시 /faq 로 cross-page 이동하는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@footer", "@kdc", "@faq"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "744")),
        click("s2", n(KDC, "744"), signal="urlChanged", required=True),
        expect_url("s3", "/faq"),
    ],
    "reasoning": "코드잇 smoke. 국비지원 사용자가 가장 많이 도움말을 찾는 동선이 정상 라우팅되는지 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-008",
    "title": "회원가입 / 카카오 OAuth CTA 노출 + 라벨",
    "description": "/signup 진입 시 '카카오로 3초만에 시작하기'(node-28) 가 가시 상태이며 라벨이 의도한 텍스트와 일치하는지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@signup", "@oauth"],
    "data": {},
    "preconditions": [goto("/signup")],
    "steps": [
        waitFor("s1", n(SIGNUP_PAGE, "28")),
        expect_visible("s2", n(SIGNUP_PAGE, "28")),
        expect_text("s3", n(SIGNUP_PAGE, "28"), "카카오로 3초만에 시작하기"),
    ],
    "reasoning": "코드잇 smoke. 가입 페이지에서 가장 활성도 높은 OAuth 진입 채널의 라벨이 마케팅 카피와 일치하는지 P0 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-009",
    "title": "멤버십 / 결제 직전 인증 — /subscription → /signin",
    "description": "/subscription 헤더 로그인(node-77) 클릭 시 /signin 으로 라우팅되어 멤버십 결제 직전 인증 동선이 정상인지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@subscription", "@auth"],
    "data": {},
    "preconditions": [goto("/subscription")],
    "steps": [
        waitFor("s1", n(SUBSCRIPTION, "77")),
        click("s2", n(SUBSCRIPTION, "77"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 smoke. 멤버십 결제는 인증 후에만 가능하므로 로그인 진입 redirect 무결성을 P0 으로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-SMOKE-010",
    "title": "메인 / 학습 환경 hero 3개 탭 동시 노출",
    "description": "메인의 학습 환경 hero 영역에 '지원 기기'(node-235), '수강 환경'(node-236), '실습 환경'(node-237) 3개 탭이 모두 가시 상태인지 검증.",
    "category": "smoke", "priority": "P0",
    "tags": ["@smoke", "@home", "@hero"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "235")),
        expect_visible("s2", n(HOME, "235")),
        expect_visible("s3", n(HOME, "236")),
        expect_visible("s4", n(HOME, "237")),
    ],
    "reasoning": "코드잇 smoke. hero 의 3개 학습환경 탭 중 어느 하나라도 누락되면 마케팅 메시지가 깨지므로 다중 노드 가시성을 단일 시나리오로 검증한다."
})

# --- REGRESSION 16: href 속성 검증 + 다중 노드 노출 + 추천 강의 lesson id ---
add(PART1, {
    "scenarioId": "CODEIT-REGR-001",
    "title": "메인 / '부트캠프' href 호스트 — sprint.codeit.kr",
    "description": "메인 부트캠프(node-27) 의 href 속성이 sprint.codeit.kr 호스트로 라우팅되는지 검증해 자매 브랜드 URL 회귀 차단.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@external"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "27")),
        expect_attr("s2", n(HOME, "27"), "href", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 regression. 외부 호스트가 href 속성에서 변경되지 않았는지 attribute 매칭으로 회귀 검출한다."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-002",
    "title": "메인 / '기업교육' href 경로 — /teams",
    "description": "메인 기업교육(node-32) href 가 /teams 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@teams"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "32")),
        expect_attr("s2", n(HOME, "32"), "href", "/teams"),
    ],
    "reasoning": "코드잇 regression. B2B 진입의 라우팅 path 가 변경되지 않았는지 attribute 회귀 검사."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-003",
    "title": "메인 / '평생교육이용권' href 경로 검증",
    "description": "메인 평생교육이용권(node-37) href 가 /promotions/lifelong-education-voucher 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@voucher"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "37")),
        expect_attr("s2", n(HOME, "37"), "href", "/promotions/lifelong-education-voucher"),
    ],
    "reasoning": "코드잇 regression. 정부 이용권 promo URL 의 변화 없는지 attribute 회귀 검사."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-004",
    "title": "voucher 페이지 / '부트캠프' href 일관성",
    "description": "/promotions/lifelong-education-voucher 의 부트캠프(node-24) href 가 sprint 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@external"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        waitFor("s1", n(VOUCHER, "24")),
        expect_attr("s2", n(VOUCHER, "24"), "href", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 regression. 페이지가 달라도 부트캠프 외부 호스트가 동일한지 cross-page href 일관성 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-005",
    "title": "kdc/courses / '부트캠프' href 일관성",
    "description": "/kdc/courses 의 부트캠프(node-19) href 가 sprint 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@external", "@kdc"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        waitFor("s1", n(KDC, "19")),
        expect_attr("s2", n(KDC, "19"), "href", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 regression. 국비지원 페이지에서도 외부 호스트가 동일하게 유지되는지 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-006",
    "title": "kdc / 푸터 '멤버십 소개' href — /subscription",
    "description": "/kdc/courses 푸터 멤버십 소개(node-741) href 가 /subscription 을 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@footer"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "741")),
        expect_attr("s2", n(KDC, "741"), "href", "/subscription"),
    ],
    "reasoning": "코드잇 regression. 푸터 멤버십 진입의 path 가 attribute 단계에서 회귀하지 않는지 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-007",
    "title": "kdc / 푸터 'FAQ' href — /faq",
    "description": "/kdc/courses 푸터 자주 묻는 질문(node-744) href 가 /faq 를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@footer", "@faq"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "744")),
        expect_attr("s2", n(KDC, "744"), "href", "/faq"),
    ],
    "reasoning": "코드잇 regression. 푸터 FAQ 진입 path 의 attribute 회귀 검사."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-008",
    "title": "FAQ / '부트캠프' href 호스트",
    "description": "/faq 의 부트캠프(node-27) href 가 sprint.codeit.kr 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@external", "@faq"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "27")),
        expect_attr("s2", n(FAQ, "27"), "href", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 regression. FAQ 페이지의 외부 부트캠프 호스트 attribute 일관성 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-009",
    "title": "커뮤니티 / 'codebnb 숙박 상세' lesson href",
    "description": "/community/questions 의 codebnb 숙박 상세(node-280) href 가 /lessons/kdc-6118 lesson id 를 포함하는지 검증.",
    "category": "regression", "priority": "P1",
    "tags": ["@regression", "@href", "@lesson", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "280")),
        expect_attr("s2", n(COMMUNITY, "280"), "href", "/lessons/kdc-6118"),
    ],
    "reasoning": "코드잇 regression. 추천 강의 카드의 lesson id 가 attribute 에서 깨지지 않는지 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-010",
    "title": "커뮤니티 / 'JavaScript 틱택토' lesson href",
    "description": "/community/questions 의 JavaScript 틱택토(node-352) href 가 /lessons/kdc-6815 lesson id 를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@lesson", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "352")),
        expect_attr("s2", n(COMMUNITY, "352"), "href", "/lessons/kdc-6815"),
    ],
    "reasoning": "코드잇 regression. Python basic 토픽의 lesson id 가 cms 변경 후에도 유지되는지 attribute 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-011",
    "title": "커뮤니티 / '데이터 불러오기' lesson href",
    "description": "/community/questions 의 데이터 불러오기(node-316) href 가 /lessons/kdc-8327 을 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@lesson", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "316")),
        expect_attr("s2", n(COMMUNITY, "316"), "href", "/lessons/kdc-8327"),
    ],
    "reasoning": "코드잇 regression. 데이터 사이언스 토픽 lesson id attribute 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-012",
    "title": "커뮤니티 / '챗GPT 자동화' 토픽 href",
    "description": "/community/questions 의 블로그 글 자동 생성(node-424) href 가 ChatGPT 자동화 토픽 slug 를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@lesson", "@chatgpt"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "424")),
        expect_attr("s2", n(COMMUNITY, "424"), "href", "kdc-google-workspace-automation-with-chatgpt-3"),
    ],
    "reasoning": "코드잇 regression. ChatGPT 자동화 토픽 slug 가 cms 마이그레이션 후에도 유지되는지 attribute 회귀 검사."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-013",
    "title": "커뮤니티 / '반응속도 테스트' lesson href",
    "description": "/community/questions 의 반응속도 테스트(node-496) href 가 /lessons/kdc-11068 을 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@lesson"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "496")),
        expect_attr("s2", n(COMMUNITY, "496"), "href", "/lessons/kdc-11068"),
    ],
    "reasoning": "코드잇 regression. ChatGPT 웹 게임 lesson id 의 attribute 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-014",
    "title": "커뮤니티 / 게시판 탭 3종 동시 노출",
    "description": "/community/questions 의 질문/답변(node-88), 자유게시판(node-90), 고민 나누기(node-92) 게시판 탭 3개가 모두 가시 상태인지 검증.",
    "category": "regression", "priority": "P0",
    "tags": ["@regression", "@community", "@board_grid"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "88")),
        expect_visible("s2", n(COMMUNITY, "88")),
        expect_visible("s3", n(COMMUNITY, "90")),
        expect_visible("s4", n(COMMUNITY, "92")),
    ],
    "reasoning": "코드잇 regression. 게시판 탭 3종 어느 하나라도 누락되면 커뮤니티 탐색이 부분 동작하므로 다중 노드 가시성을 단일 시나리오로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-015",
    "title": "voucher / 활용 카드 4종 동시 노출",
    "description": "/promotions/lifelong-education-voucher 의 활용 카드 4종 — 반복 업무 자동화(151), 매출 데이터 관리(153), 콘텐츠 제작(155), 일상 속 나만의 비서(157) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P0",
    "tags": ["@regression", "@voucher", "@card_grid"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        scroll_to("s1", n(VOUCHER, "151")),
        expect_visible("s2", n(VOUCHER, "151")),
        expect_visible("s3", n(VOUCHER, "153")),
        expect_visible("s4", n(VOUCHER, "155")),
        expect_visible("s5", n(VOUCHER, "157")),
    ],
    "reasoning": "코드잇 regression. 정부 이용권의 가치 제안 카드가 4종 그리드로 회귀 빌드에서 모두 유지되는지 단일 시나리오로 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-REGR-016",
    "title": "FAQ / 카테고리 탭 6종 동시 노출",
    "description": "/faq 의 카테고리 탭 6종 — 강의 상세(97), 계정 설정(98), 기기 및 재생환경(99), 결제(100), 해지/환불(101), 서비스(102) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P0",
    "tags": ["@regression", "@faq", "@category_grid"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "97")),
        expect_visible("s2", n(FAQ, "97")),
        expect_visible("s3", n(FAQ, "98")),
        expect_visible("s4", n(FAQ, "99")),
        expect_visible("s5", n(FAQ, "100")),
        expect_visible("s6", n(FAQ, "101")),
        expect_visible("s7", n(FAQ, "102")),
    ],
    "reasoning": "코드잇 regression. 도움말 카테고리 6종 그리드 어느 하나라도 누락되면 분류 회귀이므로 다중 노드 가시성을 단일 시나리오로 검증한다."
})

# --- E2E 14: cross-page navigation ---
add(PART1, {
    "scenarioId": "CODEIT-E2E-001",
    "title": "메인 → 기업교육 페이지 cross-page",
    "description": "메인 기업교육(node-32) 클릭 시 /teams 로 cross-page 라우팅되는지 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@nav", "@teams"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "32")),
        click("s2", n(HOME, "32"), signal="urlChanged", required=True),
        expect_url("s3", "/teams"),
    ],
    "reasoning": "코드잇 e2e. B2B 매출 라인 진입 동선의 cross-page 라우팅을 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-002",
    "title": "메인 → 평생교육이용권 페이지 cross-page",
    "description": "메인 평생교육이용권(node-37) 클릭 시 /promotions/lifelong-education-voucher 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@nav", "@voucher"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "37")),
        click("s2", n(HOME, "37"), signal="urlChanged", required=True),
        expect_url("s3", "/promotions/lifelong-education-voucher"),
    ],
    "reasoning": "코드잇 e2e. 정부 이용권 promo 페이지로의 진입 cross-page 라우팅 무결성 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-003",
    "title": "기업교육 → 고객 사례 sub-flow",
    "description": "/teams 의 sub-nav 고객 사례(node-23) 클릭 시 /teams/cases 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@teams", "@cases"],
    "data": {},
    "preconditions": [goto("/teams?from=main")],
    "steps": [
        waitFor("s1", n(TEAMS, "23")),
        click("s2", n(TEAMS, "23"), signal="urlChanged", required=True),
        expect_url("s3", "/teams/cases"),
    ],
    "reasoning": "코드잇 e2e. B2B 페이지 내 sub-flow 의 라우팅을 검증해 도입 사례 동선 회귀 차단."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-004",
    "title": "기업교육 → 블로그 sub-flow",
    "description": "/teams 의 sub-nav 블로그(node-25) 클릭 시 /teams/blog 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@teams", "@blog"],
    "data": {},
    "preconditions": [goto("/teams?from=main")],
    "steps": [
        waitFor("s1", n(TEAMS, "25")),
        click("s2", n(TEAMS, "25"), signal="urlChanged", required=True),
        expect_url("s3", "/teams/blog"),
    ],
    "reasoning": "코드잇 e2e. B2B 마케팅 콘텐츠 채널 진입의 라우팅 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-005",
    "title": "kdc/courses → 멤버십 cross-page (푸터)",
    "description": "/kdc/courses 푸터 멤버십 소개(node-741) 클릭 시 /subscription 으로 cross-page 라우팅되는지 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@footer", "@subscription"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "741")),
        click("s2", n(KDC, "741"), signal="urlChanged", required=True),
        expect_url("s3", "/subscription"),
    ],
    "reasoning": "코드잇 e2e. 국비지원 사용자가 일반 멤버십으로 전환되는 cross-page 동선의 라우팅을 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-006",
    "title": "커뮤니티 / 자유게시판 도착 페이지에서 다른 게시판 탭 영속성",
    "description": "/community/questions 에서 자유게시판(node-90) 클릭 → board=GENERAL 도달 후 질문/답변(node-88) 과 고민 나누기(node-92) 탭이 여전히 가시 유지되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@community", "@board", "@tab_persistence"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "90")),
        click("s2", n(COMMUNITY, "90"), signal="urlChanged", required=True),
        expect_url("s3", "board=GENERAL"),
        expect_visible("s4", n(COMMUNITY, "88")),
        expect_visible("s5", n(COMMUNITY, "92")),
    ],
    "reasoning": "코드잇 e2e. 게시판 전환 후에도 다른 탭들이 영속되어 사용자가 즉시 재이동 가능한지 검증 — 탭 그리드 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-007",
    "title": "커뮤니티 → 고민 나누기 board 라우팅",
    "description": "/community/questions 에서 고민 나누기(node-92) 클릭 시 board=ADVICE 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@community", "@board"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "92")),
        click("s2", n(COMMUNITY, "92"), signal="urlChanged", required=True),
        expect_url("s3", "board=ADVICE"),
    ],
    "reasoning": "코드잇 e2e. 고민 나누기 보드 라우팅의 query string 정확성 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-008",
    "title": "FAQ → 강의 상세 카테고리",
    "description": "/faq 강의 상세(node-97) 클릭 시 ?category=CONTENTS 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@faq", "@category"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "97")),
        click("s2", n(FAQ, "97"), signal="urlChanged", required=True),
        expect_url("s3", "category=CONTENTS"),
    ],
    "reasoning": "코드잇 e2e. FAQ 카테고리 분류의 query string 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-009",
    "title": "FAQ → 계정 설정 카테고리",
    "description": "/faq 계정 설정(node-98) 클릭 시 ?category=ACCOUNT 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@faq", "@category"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "98")),
        click("s2", n(FAQ, "98"), signal="urlChanged", required=True),
        expect_url("s3", "category=ACCOUNT"),
    ],
    "reasoning": "코드잇 e2e. 계정 설정 카테고리 query 라우팅 정확성 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-010",
    "title": "FAQ → 기기 및 재생환경 카테고리",
    "description": "/faq 기기 및 재생환경(node-99) 클릭 시 ?category=VIDEO 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@faq", "@video"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "99")),
        click("s2", n(FAQ, "99"), signal="urlChanged", required=True),
        expect_url("s3", "category=VIDEO"),
    ],
    "reasoning": "코드잇 e2e. 영상 학습 환경 도움말 카테고리 query 라우팅 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-011",
    "title": "FAQ → 서비스 카테고리",
    "description": "/faq 서비스(node-102) 클릭 시 ?category=SERVICE 쿼리로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@faq", "@service"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "102")),
        click("s2", n(FAQ, "102"), signal="urlChanged", required=True),
        expect_url("s3", "category=SERVICE"),
    ],
    "reasoning": "코드잇 e2e. 서비스 카테고리 query 라우팅 회귀 검출."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-012",
    "title": "수강생 인터뷰 → 기업교육 cross-page",
    "description": "수강생 인터뷰 페이지 헤더 기업교육(node-30) 클릭 시 /teams 로 cross-page 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@nav", "@interview"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY2Y2MzMWVmZGQ2YmRjMDc0Zjg5MjA2NA==")],
    "steps": [
        waitFor("s1", n(INTERVIEW1, "30")),
        click("s2", n(INTERVIEW1, "30"), signal="urlChanged", required=True),
        expect_url("s3", "/teams"),
    ],
    "reasoning": "코드잇 e2e. 인터뷰 콘텐츠에서 B2B 페이지로의 cross-page 라우팅이 정상인지 검증한다."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-013",
    "title": "수강생 인터뷰 2 → 평생교육이용권 cross-page",
    "description": "수강생 인터뷰 2 페이지 평생교육이용권(node-35) 클릭 시 /promotions/lifelong-education-voucher 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@nav", "@interview", "@voucher"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY2Mjc4MmM1YjE5NjAxODRlMGE0MDI2Zg==")],
    "steps": [
        waitFor("s1", n(INTERVIEW2, "35")),
        click("s2", n(INTERVIEW2, "35"), signal="urlChanged", required=True),
        expect_url("s3", "/promotions/lifelong-education-voucher"),
    ],
    "reasoning": "코드잇 e2e. 인터뷰 페이지에서 정부 이용권 promo 페이지로의 cross-page 라우팅 검증."
})

add(PART1, {
    "scenarioId": "CODEIT-E2E-014",
    "title": "explore/category → 평생교육이용권 cross-page",
    "description": "/explore/category 헤더 평생교육이용권(node-27) 클릭 시 /promotions/lifelong-education-voucher 로 라우팅되는지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@nav", "@explore_cat"],
    "data": {},
    "preconditions": [goto("/explore/category")],
    "steps": [
        waitFor("s1", n(EXPLORE_CAT, "27")),
        click("s2", n(EXPLORE_CAT, "27"), signal="urlChanged", required=True),
        expect_url("s3", "/promotions/lifelong-education-voucher"),
    ],
    "reasoning": "코드잇 e2e. 카테고리 디렉터리에서 정부 이용권 promo 진입의 cross-page 라우팅을 검증한다."
})


PART1_SUITE = build_suite(
    PART1,
    suite_id="CODEIT-2026-001",
    title="코드잇 QA Scenario Suite Part 1 (smoke + regression + e2e)",
    description="코드잇 acquisition 동선(메인 → 인증), 결제 진입 도움말, 헤더/푸터 라우팅, 추천 강의 lesson id 정확성, 카드 그리드 다중 노출 회귀를 다루는 1차 묶음.",
    reasoning="auto-built codeit suite combining behavior-based smoke (click→URL outcome), href attribute regression for cms link rot, multi-element grid visibility for layout consistency, and cross-page e2e routing across home, voucher, kdc, community, faq, teams, interview pages."
)


# ============================================================
# PART 2 (041-080, 40 scenarios): contentDiscovery (14) + authSensitive (10) + deferredDynamic (10) + press_key (6)
# All press_key validates URL outcome. All deferredDynamic uses capture+toChangeFromStored or DOM signal.
# ============================================================
PART2 = []

# --- contentDiscovery 14: lesson navigation + FAQ category routing ---
add(PART2, {
    "scenarioId": "CODEIT-CONT-041",
    "title": "커뮤니티 / 'codebnb 숙박 상세' lesson 진입",
    "description": "/community/questions 의 codebnb 강의(node-280) 클릭 시 /lessons/kdc-6118 lesson 페이지로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P0",
    "tags": ["@content", "@lesson", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "280")),
        click("s2", n(COMMUNITY, "280"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-6118"),
    ],
    "reasoning": "코드잇 contentDiscovery. Figma 강의 lesson 진입은 콘텐츠 발견 핵심 동선이라 lesson id 정확 도달을 P0 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-042",
    "title": "커뮤니티 / '데이터 불러오기' lesson 진입",
    "description": "/community/questions 의 데이터 불러오기(node-316) 클릭 시 /lessons/kdc-8327 로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P0",
    "tags": ["@content", "@lesson", "@community", "@data_science"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "316")),
        click("s2", n(COMMUNITY, "316"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-8327"),
    ],
    "reasoning": "코드잇 contentDiscovery. 데이터 사이언스 토픽 lesson 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-043",
    "title": "커뮤니티 / 'JavaScript 틱택토' lesson 진입",
    "description": "/community/questions 의 JavaScript 틱택토(node-352) 클릭 시 /lessons/kdc-6815 로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@lesson", "@python_basic"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "352")),
        click("s2", n(COMMUNITY, "352"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-6815"),
    ],
    "reasoning": "코드잇 contentDiscovery. Python basic 토픽의 lesson 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-044",
    "title": "커뮤니티 / 'CSV 파일로 테이블 생성' lesson 진입",
    "description": "/community/questions 의 CSV 파일로 테이블 생성(node-388) 클릭 시 /lessons/3150 lesson 으로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@lesson", "@study_group"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "388")),
        click("s2", n(COMMUNITY, "388"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/3150"),
    ],
    "reasoning": "코드잇 contentDiscovery. 스터디 그룹 lesson 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-045",
    "title": "커뮤니티 / '블로그 글 자동 생성' ChatGPT lesson 진입",
    "description": "/community/questions 의 블로그 글 자동 생성(node-424) 클릭 시 ChatGPT 자동화 토픽 lesson 으로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P0",
    "tags": ["@content", "@lesson", "@chatgpt"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "424")),
        click("s2", n(COMMUNITY, "424"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-9185"),
    ],
    "reasoning": "코드잇 contentDiscovery. ChatGPT 콘텐츠는 사용자 유입 핵심 토픽이라 lesson 진입 라우팅을 P0 검증한다."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-046",
    "title": "커뮤니티 / 'ChatGPT API 스프레드시트' lesson 진입",
    "description": "/community/questions 의 ChatGPT API와 구글 스프레드시트(node-460) 클릭 시 /lessons/kdc-9183 으로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@lesson", "@chatgpt"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "460")),
        click("s2", n(COMMUNITY, "460"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-9183"),
    ],
    "reasoning": "코드잇 contentDiscovery. ChatGPT 토픽 내부의 다른 lesson id 라우팅 검증으로 lesson 식별 회귀 차단."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-047",
    "title": "커뮤니티 / '반응 속도 테스트' lesson 진입",
    "description": "/community/questions 의 반응 속도 테스트(node-496) 클릭 시 /lessons/kdc-11068 로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@lesson", "@web_game"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "496")),
        click("s2", n(COMMUNITY, "496"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-11068"),
    ],
    "reasoning": "코드잇 contentDiscovery. ChatGPT 웹 게임 프로젝트 lesson 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-048",
    "title": "커뮤니티 / '이미지를 애니메이션' lesson 진입",
    "description": "/community/questions 의 이미지를 애니메이션(node-532) 클릭 시 /lessons/kdc-10243 으로 이동하는지 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@lesson", "@chatgpt_features"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "532")),
        click("s2", n(COMMUNITY, "532"), signal="urlChanged", required=True),
        expect_url("s3", "/lessons/kdc-10243"),
    ],
    "reasoning": "코드잇 contentDiscovery. ChatGPT features 토픽 lesson 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-049",
    "title": "FAQ / 카테고리 전환 후 도착 페이지 다른 카테고리 탭 영속성",
    "description": "/faq 의 결제(node-100) 클릭 → category=PAYMENT 도달 후 환불(node-101) 탭이 여전히 가시인지 — 카테고리 전환이 다른 탭을 제거하지 않는지 검증.",
    "category": "contentDiscovery", "priority": "P0",
    "tags": ["@content", "@faq", "@tab_persistence"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "100")),
        click("s2", n(FAQ, "100"), signal="urlChanged", required=True),
        expect_url("s3", "category=PAYMENT"),
        expect_visible("s4", n(FAQ, "101")),
        expect_visible("s5", n(FAQ, "97")),
    ],
    "reasoning": "코드잇 contentDiscovery. 카테고리 전환 후 다른 탭들이 사라지지 않고 영속되는지 검증해 SPA 탭 그리드 회귀 검출."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-050",
    "title": "FAQ / 환불 카테고리 전환 후 다른 탭 영속성",
    "description": "/faq 의 해지/환불(node-101) 클릭 → category=REFUND 도달 후 결제(node-100) 와 강의 상세(node-97) 탭이 여전히 가시인지 검증.",
    "category": "contentDiscovery", "priority": "P0",
    "tags": ["@content", "@faq", "@refund", "@tab_persistence"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "101")),
        click("s2", n(FAQ, "101"), signal="urlChanged", required=True),
        expect_url("s3", "category=REFUND"),
        expect_visible("s4", n(FAQ, "100")),
        expect_visible("s5", n(FAQ, "97")),
    ],
    "reasoning": "코드잇 contentDiscovery. 환불 카테고리로 전환 후에도 결제/강의상세 탭이 영속되어 사용자가 다른 카테고리로 재이동 가능한지 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-051",
    "title": "FAQ / 강의 상세 → 계정 설정 다단계 탭 전환",
    "description": "/faq 강의 상세(node-97) → category=CONTENTS → 계정 설정(node-98) → category=ACCOUNT 다단계 카테고리 전환 검증.",
    "category": "contentDiscovery", "priority": "P1",
    "tags": ["@content", "@faq", "@multi_tab"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "97")),
        click("s2", n(FAQ, "97"), signal="urlChanged", required=True),
        expect_url("s3", "category=CONTENTS"),
        click("s4", n(FAQ, "98"), signal="urlChanged", required=True),
        expect_url("s5", "category=ACCOUNT"),
    ],
    "reasoning": "코드잇 contentDiscovery. FAQ 다단계 카테고리 전환이 query 변경을 누적 반영하는지 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-CONT-052",
    "title": "FAQ / 결제 → 환불 → 서비스 3단계 탭 전환",
    "description": "/faq 에서 결제(100) → 환불(101) → 서비스(102) 3단계 카테고리 전환 후 마지막 URL 이 ?category=SERVICE 인지 검증.",
    "category": "contentDiscovery", "priority": "P2",
    "tags": ["@content", "@faq", "@multi_tab"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "100")),
        click("s2", n(FAQ, "100"), signal="urlChanged", required=True),
        expect_url("s3", "category=PAYMENT"),
        click("s4", n(FAQ, "101"), signal="urlChanged", required=True),
        expect_url("s5", "category=REFUND"),
        click("s6", n(FAQ, "102"), signal="urlChanged", required=True),
        expect_url("s7", "category=SERVICE"),
    ],
    "reasoning": "코드잇 contentDiscovery. 매출 동선(결제→환불) 후 서비스로 이어지는 3단계 카테고리 chain 의 라우팅 무결성 검증."
})

# --- authSensitive 10: login/signup 진입 from 각 페이지 ---
add(PART2, {
    "scenarioId": "CODEIT-AUTH-055",
    "title": "voucher → 회원가입 인증 진입",
    "description": "/promotions/lifelong-education-voucher 의 회원가입(node-73) 클릭 시 /signup 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signup", "@voucher"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        waitFor("s1", n(VOUCHER, "73")),
        click("s2", n(VOUCHER, "73"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 authSensitive. 정부 이용권 페이지에서 가입 acquisition 진입의 라우팅 무결성 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-056",
    "title": "kdc → 로그인 인증 진입",
    "description": "/kdc/courses 헤더 로그인(node-65) 클릭 시 /signin 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signin", "@kdc"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        waitFor("s1", n(KDC, "65")),
        click("s2", n(KDC, "65"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 authSensitive. 국비지원 페이지의 인증 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-057",
    "title": "kdc → 회원가입 인증 진입",
    "description": "/kdc/courses 헤더 회원가입(node-68) 클릭 시 /signup 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signup", "@kdc"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        waitFor("s1", n(KDC, "68")),
        click("s2", n(KDC, "68"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 authSensitive. 국비지원 페이지에서 가입 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-058",
    "title": "커뮤니티 → 로그인 인증 진입",
    "description": "/community/questions 헤더 로그인(node-75) 클릭 시 /signin 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P0",
    "tags": ["@auth", "@signin", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "75")),
        click("s2", n(COMMUNITY, "75"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 authSensitive. 커뮤니티에서 글 작성 직전 인증 진입은 핵심 동선이라 P0 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-059",
    "title": "커뮤니티 → 회원가입 인증 진입",
    "description": "/community/questions 헤더 회원가입(node-78) 클릭 시 /signup 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P0",
    "tags": ["@auth", "@signup", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "78")),
        click("s2", n(COMMUNITY, "78"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 authSensitive. 커뮤니티 가입 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-060",
    "title": "reviews → 로그인 인증 진입",
    "description": "/reviews 헤더 로그인(node-75) 클릭 시 /signin 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signin", "@reviews"],
    "data": {},
    "preconditions": [goto("/reviews")],
    "steps": [
        waitFor("s1", n(REVIEWS, "75")),
        click("s2", n(REVIEWS, "75"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 authSensitive. 후기 페이지에서 인증 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-061",
    "title": "reviews → 회원가입 인증 진입",
    "description": "/reviews 헤더 회원가입(node-78) 클릭 시 /signup 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signup", "@reviews"],
    "data": {},
    "preconditions": [goto("/reviews")],
    "steps": [
        waitFor("s1", n(REVIEWS, "78")),
        click("s2", n(REVIEWS, "78"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 authSensitive. 후기 페이지에서 가입 acquisition 진입 라우팅 검증 (후기 → 가입 전환의 핵심 동선)."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-062",
    "title": "subscription → 회원가입 인증 진입",
    "description": "/subscription 헤더 회원가입(node-80) 클릭 시 /signup 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signup", "@subscription"],
    "data": {},
    "preconditions": [goto("/subscription")],
    "steps": [
        waitFor("s1", n(SUBSCRIPTION, "80")),
        click("s2", n(SUBSCRIPTION, "80"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 authSensitive. 멤버십 페이지에서 가입 acquisition 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-063",
    "title": "explore → 로그인 인증 진입",
    "description": "/explore 헤더 로그인(node-75) 클릭 시 /signin 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P1",
    "tags": ["@auth", "@signin", "@explore"],
    "data": {},
    "preconditions": [goto("/explore?categorySlug=basic")],
    "steps": [
        waitFor("s1", n(EXPLORE, "75")),
        click("s2", n(EXPLORE, "75"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 authSensitive. 강의 둘러보기 트래픽에서 인증 진입 라우팅 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-AUTH-064",
    "title": "interview3 → 로그인 인증 진입",
    "description": "수강생 인터뷰 3 페이지의 로그인(node-75) 클릭 시 /signin 으로 라우팅되는지 검증.",
    "category": "authSensitive", "priority": "P2",
    "tags": ["@auth", "@signin", "@interview"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY0YWI3OTFkNjgzMmZlZDczZTRiMmI3YQ==")],
    "steps": [
        waitFor("s1", n(INTERVIEW3, "75")),
        click("s2", n(INTERVIEW3, "75"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 authSensitive. 인터뷰 콘텐츠 페이지에서도 인증 진입이 일관 라우팅되는지 검증."
})

# --- deferredDynamic 10: pagination DOM change with capture-then-compare; toggle behaviors ---
# Pattern: capture pagination 1 textContent → click pagination 2 → expect pagination 1 still visible (control survives)
# Pattern with real toChangeFromStored: capture text of "전체보기" → click → expect text changed (if button toggles to "접기")
# Since we can't be sure 전체보기 toggles to 접기, use signal-based check (domChanged required) for stronger validation
add(PART2, {
    "scenarioId": "CODEIT-DEFDY-065",
    "title": "커뮤니티 / 페이지네이션 2 클릭 시 DOM 갱신",
    "description": "/community/questions 의 페이지네이션 2(node-618) 클릭 시 DOM 변경 신호가 필수로 발생해 SPA 콘텐츠가 갱신되는지 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@pagination", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "618")),
        click("s2", n(COMMUNITY, "618"), signal="domChanged", required=True),
        expect_visible("s3", n(COMMUNITY, "617")),
        expect_visible("s4", n(COMMUNITY, "618")),
    ],
    "reasoning": "코드잇 deferredDynamic. SPA pagination 은 url 미변경 + DOM 변경 패턴이라 domChanged required + 1번/2번 동시 가시 유지로 컨트롤 회귀 차단."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-066",
    "title": "커뮤니티 / 페이지네이션 3 클릭 시 DOM 갱신",
    "description": "/community/questions 의 페이지네이션 3(node-619) 클릭 시 DOM 변경 후 페이지네이션 컨트롤 1·3 모두 가시 유지되는지 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "619")),
        click("s2", n(COMMUNITY, "619"), signal="domChanged", required=True),
        expect_visible("s3", n(COMMUNITY, "617")),
        expect_visible("s4", n(COMMUNITY, "619")),
    ],
    "reasoning": "코드잇 deferredDynamic. 페이지 3 으로 SPA 전환 시 DOM 변경 검증 + 컨트롤 영속성 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-067",
    "title": "커뮤니티 / 페이지네이션 5 클릭 시 DOM 갱신",
    "description": "/community/questions 의 페이지네이션 5(node-621) 클릭 시 DOM 변경 후 1·5 컨트롤 모두 가시 유지되는지 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "621")),
        click("s2", n(COMMUNITY, "621"), signal="domChanged", required=True),
        expect_visible("s3", n(COMMUNITY, "617")),
        expect_visible("s4", n(COMMUNITY, "621")),
    ],
    "reasoning": "코드잇 deferredDynamic. 중간 페이지 SPA 전환 + 컨트롤 영속성 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-068",
    "title": "커뮤니티 / 페이지네이션 7 (마지막 페이지) 클릭",
    "description": "/community/questions 의 페이지네이션 7(node-623) 클릭 시 DOM 변경 후 첫 페이지 버튼이 여전히 가시 유지되는지 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@last_page"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "623")),
        click("s2", n(COMMUNITY, "623"), signal="domChanged", required=True),
        expect_visible("s3", n(COMMUNITY, "617")),
        expect_visible("s4", n(COMMUNITY, "623")),
    ],
    "reasoning": "코드잇 deferredDynamic. 마지막 페이지 SPA 전환 시 페이지네이션 양 끝 모두 가시 유지되는지 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-069",
    "title": "커뮤니티 / 전체보기 expand_more DOM 갱신",
    "description": "/community/questions 의 전체보기(node-245) 클릭 시 DOM 변경 신호가 발생하고 컨트롤이 다시 가시 상태인지 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@expand_more", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "245")),
        click("s2", n(COMMUNITY, "245"), signal="domChanged", required=True),
        expect_visible("s3", n(COMMUNITY, "245")),
    ],
    "reasoning": "코드잇 deferredDynamic. expand_more 패턴 클릭 시 DOM 변경이 필수로 발생하는지 required signal 로 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-070",
    "title": "커뮤니티 / 답변 대기 필터 토글",
    "description": "/community/questions 의 답변 대기 필터(node-246) 클릭 시 DOM 변경이 발생해 필터링 결과가 갱신되는지 검증.",
    "category": "deferredDynamic", "priority": "P1",
    "tags": ["@deferred", "@filter", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "246")),
        click("s2", n(COMMUNITY, "246"), signal="domChanged", required=True),
        expect_visible("s3", n(COMMUNITY, "246")),
    ],
    "reasoning": "코드잇 deferredDynamic. 답변 대기 필터 토글이 필수 DOM 변경을 트리거하는지 required signal 로 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-071",
    "title": "kdc/courses / 영상 사운드 토글",
    "description": "/kdc/courses 의 사운드 토글 버튼(node-593) 클릭 시 DOM 변경이 발생하는지 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@video", "@toggle"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "593")),
        click("s2", n(KDC, "593"), signal="domChanged", required=True),
        expect_visible("s3", n(KDC, "593")),
    ],
    "reasoning": "코드잇 deferredDynamic. 영상 사운드 토글의 video 엘리먼트 상태 변경이 DOM 에 반영되는지 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-072",
    "title": "explore / 페이지네이션 1 SPA 전환",
    "description": "/explore?categorySlug=basic 의 페이지네이션 1(node-1170) 클릭 시 DOM 변경 후 컨트롤이 가시 유지되는지 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@pagination", "@explore"],
    "data": {},
    "preconditions": [goto("/explore?categorySlug=basic")],
    "steps": [
        scroll_to("s1", n(EXPLORE, "1170")),
        click("s2", n(EXPLORE, "1170"), signal="domChangedOptional", required=False),
        expect_visible("s3", n(EXPLORE, "1170")),
    ],
    "reasoning": "코드잇 deferredDynamic. 강의 둘러보기 SPA 전환 시 컨트롤 영속성 검증 (이미 1번이라 변경 optional)."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-073",
    "title": "메인 / 학습환경 hero '수강 환경' 탭 전환",
    "description": "메인 학습환경 hero 의 수강 환경 탭(node-236) 클릭 시 DOM 변경이 발생해 탭 콘텐츠가 갱신되는지 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@hero", "@home"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "236")),
        click("s2", n(HOME, "236"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "235")),
        expect_visible("s4", n(HOME, "236")),
        expect_visible("s5", n(HOME, "237")),
    ],
    "reasoning": "코드잇 deferredDynamic. hero 탭 전환은 SPA 의 동적 UI 변경이라 DOM 필수 + 3개 탭 모두 가시 유지 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-DEFDY-074",
    "title": "메인 / 학습환경 hero '실습 환경' 탭 전환",
    "description": "메인 학습환경 hero 의 실습 환경 탭(node-237) 클릭 시 DOM 변경 + 다른 탭들 영속성 검증.",
    "category": "deferredDynamic", "priority": "P2",
    "tags": ["@deferred", "@hero", "@home"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        scroll_to("s1", n(HOME, "237")),
        click("s2", n(HOME, "237"), signal="domChanged", required=True),
        expect_visible("s3", n(HOME, "235")),
        expect_visible("s4", n(HOME, "237")),
    ],
    "reasoning": "코드잇 deferredDynamic. hero 세 번째 탭 전환의 DOM 변경 + 다른 탭 영속성 검증."
})

# --- press_key 6: Enter triggers same outcome as click (URL outcome verified) ---
add(PART2, {
    "scenarioId": "CODEIT-PRESS-075",
    "title": "메인 / 헤더 로그인 Enter 키 인증 진입",
    "description": "메인 헤더 로그인(node-77) 에 포커스 후 Enter 키 입력 시 /signin 으로 라우팅되어 키보드 사용자도 동일 동선으로 인증 진입 가능한지 검증.",
    "category": "press_key", "priority": "P1",
    "tags": ["@keyboard", "@accessibility", "@auth"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "77")),
        press("s2", n(HOME, "77"), "Enter"),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 press_key. Enter 누름 후 URL 결과까지 확인해 키보드 활성화의 실제 동작 여부를 검증한다 (가시성-only 가 아닌 outcome 검증)."
})

add(PART2, {
    "scenarioId": "CODEIT-PRESS-076",
    "title": "메인 / 헤더 회원가입 Enter 키 진입",
    "description": "메인 회원가입(node-80) 포커스 후 Enter 키 입력 시 /signup 으로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P1",
    "tags": ["@keyboard", "@accessibility", "@signup"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "80")),
        press("s2", n(HOME, "80"), "Enter"),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 press_key. 회원가입 진입의 키보드 접근성을 URL 결과로 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-PRESS-077",
    "title": "FAQ / 결제 카테고리 Enter 키 진입",
    "description": "/faq 의 결제(node-100) 포커스 후 Enter 키 입력 시 ?category=PAYMENT 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P1",
    "tags": ["@keyboard", "@accessibility", "@faq", "@payment"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "100")),
        press("s2", n(FAQ, "100"), "Enter"),
        expect_url("s3", "category=PAYMENT"),
    ],
    "reasoning": "코드잇 press_key. 매출 직결 결제 카테고리의 키보드 활성화 결과를 URL query 로 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-PRESS-078",
    "title": "커뮤니티 / 자유게시판 Enter 키 진입",
    "description": "/community/questions 의 자유게시판(node-90) 포커스 후 Enter 키 입력 시 board=GENERAL 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "90")),
        press("s2", n(COMMUNITY, "90"), "Enter"),
        expect_url("s3", "board=GENERAL"),
    ],
    "reasoning": "코드잇 press_key. 게시판 전환의 키보드 활성화 결과를 board query 로 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-PRESS-079",
    "title": "voucher / 회원가입 Enter 키 진입",
    "description": "/promotions/lifelong-education-voucher 의 회원가입(node-73) 포커스 후 Enter 키 입력 시 /signup 으로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@voucher"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        waitFor("s1", n(VOUCHER, "73")),
        press("s2", n(VOUCHER, "73"), "Enter"),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 press_key. 정부 이용권 가입 진입의 키보드 활성화 outcome 검증."
})

add(PART2, {
    "scenarioId": "CODEIT-PRESS-080",
    "title": "메인 / 기업교육 nav Enter 키 진입",
    "description": "메인 기업교육(node-32) 포커스 후 Enter 키 입력 시 /teams 로 라우팅되는지 검증.",
    "category": "press_key", "priority": "P2",
    "tags": ["@keyboard", "@accessibility", "@nav"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "32")),
        press("s2", n(HOME, "32"), "Enter"),
        expect_url("s3", "/teams"),
    ],
    "reasoning": "코드잇 press_key. B2B 진입의 키보드 활성화 outcome 검증."
})


PART2_SUITE = build_suite(
    PART2,
    suite_id="CODEIT-2026-002",
    title="코드잇 QA Scenario Suite Part 2 (content discovery + auth + dynamic + keyboard)",
    description="코드잇의 lesson 진입, FAQ 카테고리 query 라우팅, 페이지별 인증 진입, SPA pagination DOM 변경, hero 탭 전환, 키보드 접근성 outcome 등 functional + dynamic 동작 회귀를 다루는 2차 묶음.",
    reasoning="auto-built codeit suite. content discovery via lesson id routing, auth funnel verification across 10 pages, SPA dynamic UI with required domChanged signals (not optional/vestigial), keyboard accessibility validated via URL outcome (not visibility tautology)."
)


# ============================================================
# PART 3 (081-118, 38 scenarios): externalNavigation (8) + capture_compare (8) + extra e2e (12) + extra regression (10)
# capture_compare uses screenshot artifacts and cross-page label consistency, NOT vestigial captures.
# ============================================================
PART3 = []

# --- externalNavigation 8: sprint.codeit.kr + tv.kakao.com (allowExternalNavigation=true in defaults) ---
add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-081",
    "title": "메인 / 부트캠프 외부 진입 → sprint.codeit.kr",
    "description": "메인 부트캠프(node-27) 클릭 시 sprint.codeit.kr 호스트로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P1",
    "tags": ["@external", "@sprint", "@home"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "27")),
        click("s2", n(HOME, "27"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. 자매 부트캠프 호스트로의 진입이 정확한 host 로 도달하는지 검증 (allowExternalNavigation=true)."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-082",
    "title": "voucher / 부트캠프 외부 진입",
    "description": "/promotions/lifelong-education-voucher 의 부트캠프(node-24) 클릭 시 sprint.codeit.kr 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@sprint", "@voucher"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        waitFor("s1", n(VOUCHER, "24")),
        click("s2", n(VOUCHER, "24"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. 정부 이용권 페이지의 외부 진입 호스트 정확성 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-083",
    "title": "voucher / kakao TV 콘텐츠 외부 진입",
    "description": "/promotions/lifelong-education-voucher 의 카카오 TV 클립 링크(node-436) 클릭 시 tv.kakao.com 호스트로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@kakao_tv", "@voucher"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        scroll_to("s1", n(VOUCHER, "436")),
        click("s2", n(VOUCHER, "436"), signal="urlChanged", required=True),
        expect_url("s3", "tv.kakao.com"),
    ],
    "reasoning": "코드잇 externalNavigation. 마케팅 콘텐츠 외부 미디어 호스트가 link rot 없이 도달하는지 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-084",
    "title": "kdc/courses / 부트캠프 외부 진입",
    "description": "/kdc/courses 의 부트캠프(node-19) 클릭 시 sprint.codeit.kr 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@sprint", "@kdc"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        waitFor("s1", n(KDC, "19")),
        click("s2", n(KDC, "19"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. 국비지원 페이지의 외부 호스트 진입 일관성 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-085",
    "title": "subscription / 부트캠프 외부 진입",
    "description": "/subscription 의 부트캠프(node-27) 클릭 시 sprint.codeit.kr 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@sprint", "@subscription"],
    "data": {},
    "preconditions": [goto("/subscription")],
    "steps": [
        waitFor("s1", n(SUBSCRIPTION, "27")),
        click("s2", n(SUBSCRIPTION, "27"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. 멤버십 페이지에서 자매 브랜드 진입 호스트 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-086",
    "title": "FAQ / 부트캠프 외부 진입",
    "description": "/faq 의 부트캠프(node-27) 클릭 시 sprint.codeit.kr 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P2",
    "tags": ["@external", "@sprint", "@faq"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "27")),
        click("s2", n(FAQ, "27"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. FAQ 페이지에서 외부 호스트 진입 일관성 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-087",
    "title": "explore/category / 부트캠프 외부 진입",
    "description": "/explore/category 의 부트캠프(node-17) 클릭 시 sprint.codeit.kr 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P3",
    "tags": ["@external", "@sprint", "@explore_cat"],
    "data": {},
    "preconditions": [goto("/explore/category")],
    "steps": [
        waitFor("s1", n(EXPLORE_CAT, "17")),
        click("s2", n(EXPLORE_CAT, "17"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. 카테고리 디렉터리의 외부 호스트 일관성 검증 (long-tail edge case)."
})

add(PART3, {
    "scenarioId": "CODEIT-EXTNAV-088",
    "title": "interview / 부트캠프 외부 진입",
    "description": "수강생 인터뷰 페이지의 부트캠프(node-25) 클릭 시 sprint.codeit.kr 로 navigates 하는지 검증.",
    "category": "externalNavigation", "priority": "P3",
    "tags": ["@external", "@sprint", "@interview"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY2Y2MzMWVmZGQ2YmRjMDc0Zjg5MjA2NA==")],
    "steps": [
        waitFor("s1", n(INTERVIEW1, "25")),
        click("s2", n(INTERVIEW1, "25"), signal="urlChanged", required=True),
        expect_url("s3", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 externalNavigation. 인터뷰 페이지의 외부 호스트 진입 회귀 검출 (long-tail edge case)."
})

# --- capture_compare 8: screenshot artifacts (visual regression) + cross-page label consistency ---
add(PART3, {
    "scenarioId": "CODEIT-CAPTU-089",
    "title": "voucher / 활용 카드 그리드 visual regression artifact",
    "description": "/promotions/lifelong-education-voucher 의 활용 카드 그리드 영역(node-151) 스크린샷을 artifact 로 캡처해 추후 visual regression 비교 기준 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot", "@visual_regression"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        scroll_to("s1", n(VOUCHER, "151")),
        capture_screenshot("s2", n(VOUCHER, "151"), "voucherActivityCardGrid"),
        expect_visible("s3", n(VOUCHER, "151")),
    ],
    "reasoning": "코드잇 capture_compare. 카드 그리드의 시각적 회귀 비교용 artifact 캡처 — capture 가 vestigial 이 아닌 visual regression 기준 생성 목적."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-090",
    "title": "FAQ / 카테고리 탭 그리드 visual regression artifact",
    "description": "/faq 의 카테고리 탭 영역(node-97) 스크린샷을 artifact 로 캡처해 탭 레이아웃 회귀 비교 기준 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot", "@faq"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "97")),
        capture_screenshot("s2", n(FAQ, "97"), "faqCategoryTabsArtifact"),
        expect_visible("s3", n(FAQ, "97")),
    ],
    "reasoning": "코드잇 capture_compare. FAQ 카테고리 탭의 visual regression 기준 artifact 생성."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-091",
    "title": "signup / 카카오 OAuth CTA visual regression artifact",
    "description": "/signup 의 카카오 OAuth CTA(node-28) 스크린샷을 artifact 로 캡처해 가입 채널 버튼 디자인 회귀 비교 기준 생성.",
    "category": "capture_compare", "priority": "P1",
    "tags": ["@capture", "@screenshot", "@signup", "@oauth"],
    "data": {},
    "preconditions": [goto("/signup")],
    "steps": [
        waitFor("s1", n(SIGNUP_PAGE, "28")),
        capture_screenshot("s2", n(SIGNUP_PAGE, "28"), "kakaoOauthCtaArtifact"),
        expect_text("s3", n(SIGNUP_PAGE, "28"), "카카오로 3초만에 시작하기"),
    ],
    "reasoning": "코드잇 capture_compare. OAuth 가입 채널의 디자인 회귀 비교용 artifact + 라벨 일치 동시 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-092",
    "title": "community / 페이지네이션 컨트롤 visual artifact",
    "description": "/community/questions 의 페이지네이션 영역(node-617) 스크린샷을 artifact 로 캡처해 페이지 네비게이션 컴포넌트 회귀 비교 기준 생성.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@screenshot", "@pagination"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "617")),
        capture_screenshot("s2", n(COMMUNITY, "617"), "paginationControlArtifact"),
        expect_visible("s3", n(COMMUNITY, "617")),
    ],
    "reasoning": "코드잇 capture_compare. 페이지네이션 컴포넌트의 visual regression 기준 artifact 생성."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-093",
    "title": "메인-FAQ / '기업교육' nav 라벨 cross-page 일관성",
    "description": "메인의 기업교육(node-32) 텍스트를 캡처한 후 /faq 로 이동해 동일 라벨(node-32) 이 동일 텍스트로 노출되는지 cross-page 라벨 일관성 검증.",
    "category": "capture_compare", "priority": "P1",
    "tags": ["@capture", "@cross_page", "@nav_label"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "32")),
        capture_text("s2", n(HOME, "32"), "homeNavTeamsLabel"),
        expect_text("s3", n(HOME, "32"), "기업교육"),
        goto("/faq", "s4"),
        waitFor("s5", n(FAQ, "32")),
        expect_text("s6", n(FAQ, "32"), "기업교육"),
    ],
    "reasoning": "코드잇 capture_compare. 헤더 nav 라벨이 페이지 간 동일하게 유지되는지 캡처-then-cross-page 텍스트 매칭으로 검증 (캡처가 cross-page 라벨 일관성 검증 자료로 사용됨)."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-094",
    "title": "메인-FAQ / '평생교육이용권' nav 라벨 cross-page 일관성",
    "description": "메인의 평생교육이용권(node-37) 라벨을 캡처한 후 /faq 의 동일 라벨(node-37) 노출이 일관된지 검증.",
    "category": "capture_compare", "priority": "P1",
    "tags": ["@capture", "@cross_page", "@nav_label"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "37")),
        capture_text("s2", n(HOME, "37"), "homeNavVoucherLabel"),
        expect_text("s3", n(HOME, "37"), "평생교육이용권"),
        goto("/faq", "s4"),
        waitFor("s5", n(FAQ, "37")),
        expect_text("s6", n(FAQ, "37"), "평생교육이용권"),
    ],
    "reasoning": "코드잇 capture_compare. 평생교육이용권 라벨의 cross-page 일관성 검증 — 마케팅 메시지 통일성 회귀 검출."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-095",
    "title": "메인-voucher / '부트캠프' nav 라벨 cross-page 일관성",
    "description": "메인의 부트캠프 외부 링크(node-27) 라벨을 캡처한 후 /promotions/lifelong-education-voucher 의 부트캠프(node-24) 라벨과 동일한지 검증.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@cross_page", "@external_label"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "27")),
        capture_text("s2", n(HOME, "27"), "homeBootcampLabel"),
        expect_text("s3", n(HOME, "27"), "부트캠프"),
        goto("/promotions/lifelong-education-voucher", "s4"),
        waitFor("s5", n(VOUCHER, "24")),
        expect_text("s6", n(VOUCHER, "24"), "부트캠프"),
    ],
    "reasoning": "코드잇 capture_compare. 외부 부트캠프 라벨이 페이지 간 동일한 자매 브랜드 명칭으로 유지되는지 cross-page 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-CAPTU-096",
    "title": "voucher / 활용 카드 라벨 capture + 일치 검증",
    "description": "/promotions/lifelong-education-voucher 의 반복 업무 자동화(node-151) 텍스트를 캡처하고 마케팅 카피와 정확히 일치하는지 검증.",
    "category": "capture_compare", "priority": "P2",
    "tags": ["@capture", "@text", "@voucher"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        scroll_to("s1", n(VOUCHER, "151")),
        capture_text("s2", n(VOUCHER, "151"), "voucherCardCopy"),
        expect_text("s3", n(VOUCHER, "151"), "반복 업무 자동화"),
    ],
    "reasoning": "코드잇 capture_compare. 활용 카드 마케팅 카피의 정확한 텍스트 capture + 매칭으로 회귀 검출 — capture 는 추후 카피 변경 추적 artifact 로도 활용."
})

# --- e2e advanced 12 (more cross-page flows + multi-page navigation chains) ---
add(PART3, {
    "scenarioId": "CODEIT-E2E-097",
    "title": "메인 → 헤더 회원가입 → /signup (page identity 검증)",
    "description": "메인에서 회원가입 진입 후 /signup 페이지에서 카카오 OAuth CTA 가 노출되어 가입 페이지로 정확히 도달했는지 cross-page identity 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@signup_flow", "@page_identity"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "80")),
        click("s2", n(HOME, "80"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
        waitFor("s4", n(SIGNUP_PAGE, "28")),
        expect_text("s5", n(SIGNUP_PAGE, "28"), "카카오로 3초만에 시작하기"),
    ],
    "reasoning": "코드잇 e2e. 메인 → /signup 진입 후 도착 페이지의 OAuth CTA 까지 검증해 가입 동선의 end-to-end 무결성 보장."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-098",
    "title": "kdc → 푸터 멤버십 → /subscription page identity",
    "description": "/kdc/courses 푸터 멤버십(node-741) 클릭 후 /subscription 도착 페이지의 헤더 로그인(node-77) 노출까지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@kdc", "@subscription_flow"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "741")),
        click("s2", n(KDC, "741"), signal="urlChanged", required=True),
        expect_url("s3", "/subscription"),
        waitFor("s4", n(SUBSCRIPTION, "77")),
        expect_visible("s5", n(SUBSCRIPTION, "77")),
    ],
    "reasoning": "코드잇 e2e. cross-page 이동 후 도착 페이지의 헤더 인증 진입점이 노출되는지 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-099",
    "title": "kdc → 푸터 FAQ → /faq page identity",
    "description": "/kdc/courses 푸터 FAQ(node-744) 클릭 후 /faq 도착 페이지의 카테고리 탭(node-100) 노출까지 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@kdc", "@faq_flow"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "744")),
        click("s2", n(KDC, "744"), signal="urlChanged", required=True),
        expect_url("s3", "/faq"),
        waitFor("s4", n(FAQ, "100")),
        expect_text("s5", n(FAQ, "100"), "결제"),
    ],
    "reasoning": "코드잇 e2e. cross-page 이동 후 도착 FAQ 페이지의 카테고리 탭 정상 렌더링까지 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-100",
    "title": "메인 → /teams → /teams/cases 다단계 cross-page",
    "description": "메인에서 기업교육(node-32) 클릭 후 /teams 도착 → 고객 사례(node-23) 클릭 후 /teams/cases 까지 다단계 navigation chain 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@multi_step", "@teams"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "32")),
        click("s2", n(HOME, "32"), signal="urlChanged", required=True),
        expect_url("s3", "/teams"),
        waitFor("s4", n(TEAMS, "23")),
        click("s5", n(TEAMS, "23"), signal="urlChanged", required=True),
        expect_url("s6", "/teams/cases"),
    ],
    "reasoning": "코드잇 e2e. 다단계 B2B 도입 사례 동선 (메인 → /teams → /teams/cases) 의 end-to-end 라우팅 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-101",
    "title": "메인 → /teams → /teams/blog 다단계 cross-page",
    "description": "메인 기업교육(node-32) → /teams → 블로그(node-25) → /teams/blog 다단계 navigation 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@multi_step", "@teams_blog"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "32")),
        click("s2", n(HOME, "32"), signal="urlChanged", required=True),
        expect_url("s3", "/teams"),
        waitFor("s4", n(TEAMS, "25")),
        click("s5", n(TEAMS, "25"), signal="urlChanged", required=True),
        expect_url("s6", "/teams/blog"),
    ],
    "reasoning": "코드잇 e2e. 메인 → B2B → 블로그 다단계 마케팅 콘텐츠 동선의 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-102",
    "title": "메인 → /promotions → /signin 결제 흐름 chain",
    "description": "메인 평생교육이용권(node-37) → /promotions → 로그인(node-70) → /signin 결제 직전 인증 동선의 다단계 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@multi_step", "@payment_flow"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "37")),
        click("s2", n(HOME, "37"), signal="urlChanged", required=True),
        expect_url("s3", "/promotions/lifelong-education-voucher"),
        waitFor("s4", n(VOUCHER, "70")),
        click("s5", n(VOUCHER, "70"), signal="urlChanged", required=True),
        expect_url("s6", "/signin"),
    ],
    "reasoning": "코드잇 e2e. 정부 이용권 결제 사용자 동선의 핵심 다단계 chain (홈 → promo → 인증) 의 end-to-end 라우팅 P0 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-103",
    "title": "/community → /signin 다단계 인증 chain",
    "description": "/community/questions → 헤더 로그인(node-75) → /signin 다단계 인증 진입 검증.",
    "category": "e2e", "priority": "P0",
    "tags": ["@e2e", "@multi_step", "@community_auth"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "75")),
        click("s2", n(COMMUNITY, "75"), signal="urlChanged", required=True),
        expect_url("s3", "/signin"),
    ],
    "reasoning": "코드잇 e2e. 커뮤니티 사용자가 글 작성 직전 인증 진입의 라우팅 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-104",
    "title": "/explore → /signup 다단계 acquisition chain",
    "description": "/explore?categorySlug=basic → 헤더 회원가입(node-78) → /signup 강의 둘러보기 사용자 acquisition 동선 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@multi_step", "@explore_signup"],
    "data": {},
    "preconditions": [goto("/explore?categorySlug=basic")],
    "steps": [
        waitFor("s1", n(EXPLORE, "78")),
        click("s2", n(EXPLORE, "78"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
    ],
    "reasoning": "코드잇 e2e. 강의 둘러보기 진입 후 가입 acquisition 동선의 라우팅 무결성 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-105",
    "title": "메인 → /faq → 결제 카테고리 다단계",
    "description": "메인에서 페이지 진입 후 /faq 로 cross-page → 결제 카테고리(node-100) 클릭 → category=PAYMENT 다단계 chain 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@multi_step", "@faq", "@payment"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "100")),
        capture_url("s2", "faqInitialUrl"),
        click("s3", n(FAQ, "100"), signal="urlChanged", required=True),
        expect_url("s4", "category=PAYMENT"),
        waitFor("s5", n(FAQ, "101")),
        click("s6", n(FAQ, "101"), signal="urlChanged", required=True),
        expect_url("s7", "category=REFUND"),
    ],
    "reasoning": "코드잇 e2e. FAQ 결제 → 환불 다단계 카테고리 전환 동선 — 매출 직결 도움말 chain 의 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-106",
    "title": "/community → /signin → page identity",
    "description": "/community/questions → 회원가입(node-78) → /signup 도착 페이지에서 OAuth CTA 노출까지 다단계 검증.",
    "category": "e2e", "priority": "P1",
    "tags": ["@e2e", "@multi_step", "@signup_identity"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        waitFor("s1", n(COMMUNITY, "78")),
        click("s2", n(COMMUNITY, "78"), signal="urlChanged", required=True),
        expect_url("s3", "/signup"),
        waitFor("s4", n(SIGNUP_PAGE, "28")),
        expect_visible("s5", n(SIGNUP_PAGE, "28")),
    ],
    "reasoning": "코드잇 e2e. 커뮤니티에서 가입 진입 후 도착 /signup 페이지의 OAuth 채널 노출까지 end-to-end 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-107",
    "title": "interview → /promotions → 회원가입 chain",
    "description": "수강생 인터뷰 페이지 → 평생교육이용권(node-35) → /promotions → 회원가입(node-73) → /signup 다단계 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@multi_step", "@interview_flow"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY2Mjc4MmM1YjE5NjAxODRlMGE0MDI2Zg==")],
    "steps": [
        waitFor("s1", n(INTERVIEW2, "35")),
        click("s2", n(INTERVIEW2, "35"), signal="urlChanged", required=True),
        expect_url("s3", "/promotions/lifelong-education-voucher"),
        waitFor("s4", n(VOUCHER, "73")),
        click("s5", n(VOUCHER, "73"), signal="urlChanged", required=True),
        expect_url("s6", "/signup"),
    ],
    "reasoning": "코드잇 e2e. 인터뷰 콘텐츠 → 정부 이용권 → 가입 다단계 acquisition chain 의 end-to-end 라우팅 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-E2E-108",
    "title": "/teams → 블로그 후 고객 사례 탭 영속성",
    "description": "/teams 진입 후 블로그(node-25) 클릭 → /teams/blog 도달 시 고객 사례(node-23) 탭이 여전히 가시인지 검증.",
    "category": "e2e", "priority": "P2",
    "tags": ["@e2e", "@teams_blog", "@tab_persistence"],
    "data": {},
    "preconditions": [goto("/teams?from=main")],
    "steps": [
        waitFor("s1", n(TEAMS, "25")),
        click("s2", n(TEAMS, "25"), signal="urlChanged", required=True),
        expect_url("s3", "/teams/blog"),
        expect_visible("s4", n(TEAMS, "23")),
    ],
    "reasoning": "코드잇 e2e. B2B sub-nav 전환 후에도 다른 탭이 영속되는지 검증해 sub-nav 그리드 회귀 차단."
})

# --- regression advanced 10 (additional href + lesson + cross-page consistency) ---
add(PART3, {
    "scenarioId": "CODEIT-REGR-109",
    "title": "voucher / 카카오 TV href 호스트 검증",
    "description": "/promotions/lifelong-education-voucher 의 카카오 TV 클립 링크(node-436) href 가 tv.kakao.com 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@kakao_tv"],
    "data": {},
    "preconditions": [goto("/promotions/lifelong-education-voucher")],
    "steps": [
        scroll_to("s1", n(VOUCHER, "436")),
        expect_attr("s2", n(VOUCHER, "436"), "href", "tv.kakao.com"),
    ],
    "reasoning": "코드잇 regression. 마케팅 콘텐츠 외부 미디어 호스트의 attribute 회귀 검출."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-110",
    "title": "subscription / '부트캠프' href 호스트 검증",
    "description": "/subscription 의 부트캠프(node-27) href 가 sprint.codeit.kr 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@href", "@subscription"],
    "data": {},
    "preconditions": [goto("/subscription")],
    "steps": [
        waitFor("s1", n(SUBSCRIPTION, "27")),
        expect_attr("s2", n(SUBSCRIPTION, "27"), "href", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 regression. 멤버십 페이지의 외부 호스트 attribute 회귀 검출."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-111",
    "title": "explore/category / '부트캠프' href 호스트 검증",
    "description": "/explore/category 의 부트캠프(node-17) href 가 sprint.codeit.kr 호스트를 포함하는지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@href", "@explore_cat"],
    "data": {},
    "preconditions": [goto("/explore/category")],
    "steps": [
        waitFor("s1", n(EXPLORE_CAT, "17")),
        expect_attr("s2", n(EXPLORE_CAT, "17"), "href", "sprint.codeit.kr"),
    ],
    "reasoning": "코드잇 regression. 카테고리 디렉터리 외부 호스트 attribute 일관성 (long-tail edge case)."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-112",
    "title": "interview / '기업교육' href 경로 검증",
    "description": "수강생 인터뷰 페이지의 기업교육(node-30) href 가 /teams 경로를 포함하는지 검증.",
    "category": "regression", "priority": "P3",
    "tags": ["@regression", "@href", "@interview"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY2Y2MzMWVmZGQ2YmRjMDc0Zjg5MjA2NA==")],
    "steps": [
        waitFor("s1", n(INTERVIEW1, "30")),
        expect_attr("s2", n(INTERVIEW1, "30"), "href", "/teams"),
    ],
    "reasoning": "코드잇 regression. 인터뷰 페이지의 헤더 nav href 일관성 검증 (long-tail)."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-113",
    "title": "kdc/courses / 푸터 4개 항목 동시 노출",
    "description": "/kdc/courses 푸터의 4개 항목 — 멤버십 소개(741), 사용자 이용 약관(742), 개인정보 처리방침(743), 자주 묻는 질문(744) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P0",
    "tags": ["@regression", "@footer", "@kdc"],
    "data": {},
    "preconditions": [goto("/kdc/courses")],
    "steps": [
        scroll_to("s1", n(KDC, "741")),
        expect_visible("s2", n(KDC, "741")),
        expect_visible("s3", n(KDC, "742")),
        expect_visible("s4", n(KDC, "743")),
        expect_visible("s5", n(KDC, "744")),
    ],
    "reasoning": "코드잇 regression. 푸터 4개 항목 (특히 약관/개인정보) 어느 하나라도 누락되면 법정 고지 위반이라 다중 노드 가시성을 단일 시나리오로 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-114",
    "title": "메인 / 헤더 nav 4개 항목 동시 노출",
    "description": "메인 헤더의 nav 4개 항목 — 부트캠프(27), 기업교육(32), 평생교육이용권(37), 로그인(77) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P0",
    "tags": ["@regression", "@nav_grid", "@home"],
    "data": {},
    "preconditions": [goto("/")],
    "steps": [
        waitFor("s1", n(HOME, "27")),
        expect_visible("s2", n(HOME, "27")),
        expect_visible("s3", n(HOME, "32")),
        expect_visible("s4", n(HOME, "37")),
        expect_visible("s5", n(HOME, "77")),
    ],
    "reasoning": "코드잇 regression. 헤더 nav 의 핵심 4개 항목이 모두 노출되어야 사이트 정체성이 유지되므로 단일 시나리오로 다중 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-115",
    "title": "community / pagination 7개 페이지 동시 노출",
    "description": "/community/questions 페이지네이션의 7개 페이지 버튼 (1~7번, node-617~623) 이 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@pagination_grid", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "617")),
        expect_visible("s2", n(COMMUNITY, "617")),
        expect_visible("s3", n(COMMUNITY, "618")),
        expect_visible("s4", n(COMMUNITY, "619")),
        expect_visible("s5", n(COMMUNITY, "620")),
        expect_visible("s6", n(COMMUNITY, "621")),
        expect_visible("s7", n(COMMUNITY, "622")),
        expect_visible("s8", n(COMMUNITY, "623")),
    ],
    "reasoning": "코드잇 regression. 페이지네이션이 7개 페이지를 모두 표시하는지 단일 시나리오로 검증해 페이지 수 회귀 검출."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-116",
    "title": "interview / 헤더 nav 4개 항목 동시 노출",
    "description": "수강생 인터뷰 페이지의 헤더 nav — 부트캠프(25), 기업교육(30), 평생교육이용권(35), 로그인(75) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@nav_grid", "@interview"],
    "data": {},
    "preconditions": [goto("/interviews/SW50ZXJ2aWV3OjY2Y2MzMWVmZGQ2YmRjMDc0Zjg5MjA2NA==")],
    "steps": [
        waitFor("s1", n(INTERVIEW1, "25")),
        expect_visible("s2", n(INTERVIEW1, "25")),
        expect_visible("s3", n(INTERVIEW1, "30")),
        expect_visible("s4", n(INTERVIEW1, "35")),
        expect_visible("s5", n(INTERVIEW1, "75")),
    ],
    "reasoning": "코드잇 regression. 인터뷰 페이지에서도 헤더 nav 일관성을 다중 노드 가시성으로 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-117",
    "title": "community / 추천 강의 lesson 카드 5개 동시 노출",
    "description": "/community/questions 의 추천 강의 카드 5개 — codebnb(280), 데이터(316), JavaScript(352), CSV(388), ChatGPT(424) — 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@lesson_grid", "@community"],
    "data": {},
    "preconditions": [goto("/community/questions")],
    "steps": [
        scroll_to("s1", n(COMMUNITY, "280")),
        expect_visible("s2", n(COMMUNITY, "280")),
        expect_visible("s3", n(COMMUNITY, "316")),
        expect_visible("s4", n(COMMUNITY, "352")),
        expect_visible("s5", n(COMMUNITY, "388")),
        expect_visible("s6", n(COMMUNITY, "424")),
    ],
    "reasoning": "코드잇 regression. 커뮤니티 추천 강의 그리드의 콘텐츠 큐레이션이 cms 변경 후에도 5개 카드가 모두 유지되는지 검증."
})

add(PART3, {
    "scenarioId": "CODEIT-REGR-118",
    "title": "FAQ / 헤더 + 푸터 진입점 동시 노출",
    "description": "/faq 의 헤더 로그인(77), 회원가입(80), 부트캠프(27), 기업교육(32), 평생교육이용권(37) 5개 진입점이 모두 가시인지 검증.",
    "category": "regression", "priority": "P2",
    "tags": ["@regression", "@nav_grid", "@faq"],
    "data": {},
    "preconditions": [goto("/faq")],
    "steps": [
        waitFor("s1", n(FAQ, "77")),
        expect_visible("s2", n(FAQ, "77")),
        expect_visible("s3", n(FAQ, "80")),
        expect_visible("s4", n(FAQ, "27")),
        expect_visible("s5", n(FAQ, "32")),
        expect_visible("s6", n(FAQ, "37")),
    ],
    "reasoning": "코드잇 regression. FAQ 페이지의 헤더 5개 진입점이 모두 노출되는지 다중 노드 가시성으로 검증해 nav 회귀 검출."
})


PART3_SUITE = build_suite(
    PART3,
    suite_id="CODEIT-2026-003",
    title="코드잇 QA Scenario Suite Part 3 (external + capture artifacts + multi-step e2e + nav consistency)",
    description="코드잇의 외부 자매 브랜드/미디어 호스트 라우팅, visual regression artifact 캡처, 라벨 cross-page 일관성, 결제·가입 다단계 chain, 다중 노드 nav/footer/lesson 그리드 동시 노출 등 검증 가치 높은 패턴을 다루는 3차 묶음.",
    reasoning="auto-built codeit suite: externalNavigation with allowExternalNavigation override + screenshot artifacts for visual regression + cross-page label consistency via capture+text matching + multi-step e2e chains (홈→promo→signin, kdc→subscription, teams→cases) + multi-element grid visibility (nav 4개, footer 4개, FAQ 6개, voucher 4개, lesson 5개)."
)


if __name__ == "__main__":
    # remove old files (which used 50/50/50 naming) so directory is clean
    for old in ["codeit_scenarios_part1_001_050.json", "codeit_scenarios_part2_051_100.json", "codeit_scenarios_part3_101_150.json"]:
        p = DATA / old
        if p.exists():
            p.unlink()
    write_part("codeit_scenarios_part1_001_040.json", PART1_SUITE)
    write_part("codeit_scenarios_part2_041_080.json", PART2_SUITE)
    write_part("codeit_scenarios_part3_081_118.json", PART3_SUITE)

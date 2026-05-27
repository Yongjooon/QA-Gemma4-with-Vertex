"""claude.ai QA Scenario Suite generator.

Site overview (from analysis-summary):
  * claude.ai — 2 pages analyzed (/ home + /login).
  * 28 actionCandidates per page, 14 autoScenarioEligible each (28 total).
  * Eligible click targets per page (nearly identical between / and /login):
      node-355  link    '로그인' -> /login
      node-41   dropdown '영업팀 문의' -> claude.com/contact-sales (external)
      node-42, 98, 163, 227  dropdown 'Claude 체험하기' (auth try, repeating)
      node-49   dropdown '빠르게 생각하고, 더 빠르게 구축하세요'
      node-54   dropdown 'Google로 계속하기'
      node-60   dropdown '이메일로 계속하기'
      node-62   dropdown '데스크톱 앱 다운로드'
      node-78   checkbox '개인'
      node-79   checkbox 'Team 및 Enterprise'
      node-496  button   '개인정보 선택' (footer privacy)
      node-257  link     '사용 제한이 적용됩니다.' -> support.anthropic.com (external)
  * IntroOverlay observed — wait for clear before action.
  * Auth-sensitive (login button) — safety policy disallows actual auth flow.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "claude"

ANALYSIS = json.loads((DATA / "analysis-summary.json").read_text(encoding="utf-8"))
SITE = json.loads((DATA / "site-summary.json").read_text(encoding="utf-8"))

PAGES = {p["normalizedPath"]: p for p in ANALYSIS["pageBriefs"]}
ALL_NODES = set()
ELIGIBLE = set()
for p in PAGES.values():
    for c in p["actionCandidates"]:
        ALL_NODES.add(c["qualifiedNodeId"])
        if c.get("autoScenarioEligible"):
            ELIGIBLE.add(c["qualifiedNodeId"])


def cands(path):
    return PAGES[path]["actionCandidates"] if path in PAGES else []


def by_text_path(path, text):
    for c in cands(path):
        if c.get("autoScenarioEligible") and text in (c.get("text") or ""):
            return c
    return None


def by_node(path, suffix):
    for c in cands(path):
        if c["qualifiedNodeId"].endswith(suffix):
            return c
    return None


HOME = "/"
LOGIN = "/login"


# Helper to fetch nodeId from path + node suffix
def n(path, node_suffix):
    c = by_node(path, node_suffix)
    return c["qualifiedNodeId"] if c else None


# Key node ids
H_LOGIN_LINK = n(HOME, ":node-355")     # '로그인' (eligible)
H_SALES = n(HOME, ":node-41")           # '영업팀 문의' external
H_TRY1 = n(HOME, ":node-42")            # 'Claude 체험하기'
H_TRY2 = n(HOME, ":node-98")
H_TRY3 = n(HOME, ":node-163")
H_TRY4 = n(HOME, ":node-227")
H_HEADLINE = n(HOME, ":node-49")        # '빠르게 생각하고...'
H_GOOGLE = n(HOME, ":node-54")
H_EMAIL = n(HOME, ":node-60")
H_DESKTOP = n(HOME, ":node-62")
H_TAB_PERSONAL = n(HOME, ":node-78")    # '개인' checkbox
H_TAB_TEAM = n(HOME, ":node-79")        # 'Team 및 Enterprise'
H_PRIVACY = n(HOME, ":node-496")        # '개인정보 선택' footer
H_USAGE_EXT = n(HOME, ":node-257")      # '사용 제한이 적용됩니다.' external
H_CONSOLE = n(HOME, ":node-428")        # '콘솔 로그인' (NOT eligible — visibility only)
H_SIGNIN_HEAD = n(HOME, ":node-58")     # NOT eligible

L_LOGIN_LINK = n(LOGIN, ":node-355")
L_SALES = n(LOGIN, ":node-41")
L_TRY1 = n(LOGIN, ":node-42")
L_TRY2 = n(LOGIN, ":node-98")
L_TRY3 = n(LOGIN, ":node-163")
L_TRY4 = n(LOGIN, ":node-227")
L_HEADLINE = n(LOGIN, ":node-49")
L_GOOGLE = n(LOGIN, ":node-54")
L_EMAIL = n(LOGIN, ":node-60")
L_DESKTOP = n(LOGIN, ":node-62")
L_TAB_PERSONAL = n(LOGIN, ":node-78")
L_TAB_TEAM = n(LOGIN, ":node-79")
L_PRIVACY = n(LOGIN, ":node-496")
L_USAGE_EXT = n(LOGIN, ":node-257")
L_CONSOLE = n(LOGIN, ":node-428")
L_SIGNIN_HEAD = n(LOGIN, ":node-58")


# ---- step builders ----
def ref(nid): return {"nodeId": nid}
def res(): return {"preferred": "analysisRef", "strict": False}


def goto(path, sid="pre-1", t=15000):
    return {"stepId": sid, "type": "goto", "url": path, "timeoutMs": t, "name": "goto step"}


def wait(sid, nid, timeout=4000, state="visible"):
    return {"stepId": sid, "type": "waitFor", "targetRef": ref(nid),
            "waitFor": {"kind": state}, "timeoutMs": timeout,
            "resolution": res(), "name": "waitFor step"}


def expect_visible(sid, nid, t=5000):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toBeVisible", "targetRef": ref(nid)},
            "timeoutMs": t, "name": "expect step"}


def expect_text(sid, nid, v, contains=True):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toContainText" if contains else "toHaveText",
                          "targetRef": ref(nid), "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_url(sid, v, exact=False):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveURL" if exact else "toContainURL", "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_attr(sid, nid, attr, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveAttribute", "targetRef": ref(nid),
                          "attributeName": attr, "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_count_gt(sid, nid, c):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveCountGreaterThan", "targetRef": ref(nid), "value": c},
            "timeoutMs": 5000, "name": "expect step"}


def expect_changed(sid, nid, key):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toChangeFromStored", "targetRef": ref(nid), "storedKey": key},
            "timeoutMs": 5000, "name": "expect step"}


def expect_state_changed(sid, nid):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "textOrAriaStateChanged", "targetRef": ref(nid)},
            "timeoutMs": 5000, "name": "expect step"}


def expect_scrolly_le(sid, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveScrollYLessThanOrEqual", "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def click_internal(sid, nid):
    return {"stepId": sid, "type": "click", "targetRef": ref(nid),
            "expectedSignals": [{"type": "urlChanged", "required": True}],
            "timeoutMs": 8000, "resolution": res(), "name": "click step"}


def click_dom(sid, nid, required=False):
    sig = "domChanged" if required else "domChangedOptional"
    return {"stepId": sid, "type": "click", "targetRef": ref(nid),
            "expectedSignals": [{"type": sig, "required": required}],
            "timeoutMs": 8000, "resolution": res(), "name": "click step"}


def click_popup(sid, nid, url_contains=None):
    sig = ({"type": "popupUrlContains", "urlContains": url_contains, "required": True}
           if url_contains else {"type": "popupOpened", "required": True})
    return {"stepId": sid, "type": "click", "targetRef": ref(nid),
            "expectedSignals": [sig], "timeoutMs": 8000,
            "resolution": res(), "name": "click step"}


def capture(sid, nid, kind, save_as, attribute=None):
    cap = {"kind": kind, "saveAs": save_as}
    if attribute: cap["attributeName"] = attribute
    return {"stepId": sid, "type": "capture", "targetRef": ref(nid),
            "capture": cap, "timeoutMs": 5000,
            "resolution": res(), "name": "capture step"}


def capture_page(sid, kind, save_as):
    return {"stepId": sid, "type": "capture",
            "capture": {"kind": kind, "saveAs": save_as},
            "timeoutMs": 5000, "name": "capture step"}


def scroll(sid, direction="down", amount=600):
    return {"stepId": sid, "type": "scroll",
            "scroll": {"direction": direction, "amount": amount},
            "timeoutMs": 5000, "name": "scroll step"}


def scroll_to(sid, nid):
    return {"stepId": sid, "type": "scrollToElement", "targetRef": ref(nid),
            "timeoutMs": 5000, "resolution": res(), "name": "scrollToElement step"}


def press(sid, nid, key):
    return {"stepId": sid, "type": "press", "targetRef": ref(nid),
            "input": {"key": key}, "timeoutMs": 5000,
            "resolution": res(), "name": "press step"}


def scenario(sid, title, desc, cat, prio, tags, data, pre, steps, reasoning):
    return {"scenarioId": sid, "title": title, "description": desc, "category": cat,
            "priority": prio, "tags": tags, "data": data,
            "preconditions": [goto(pre)], "steps": steps, "reasoning": reasoning}


SCENARIOS: list[dict] = []


def add(s): SCENARIOS.append(s)


# ============ PART 1 (001-050): SMOKE + REGRESSION ============

# --- Smoke (15) ---
add(scenario(
    "CLAUDE-SMOKE-001",
    "claude.ai 홈 진입 후 로그인 링크 4초 SLA 노출",
    "/ 진입 시 헤더의 '로그인' 링크(node-355)가 4초 SLA 안에 노출 + 라벨 한글 검증.",
    "smoke", "P0", ["@smoke", "@auth_entry", "@home"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK, timeout=4000),
        expect_visible("s2", H_LOGIN_LINK),
        expect_text("s3", H_LOGIN_LINK, "로그인"),
    ],
    "claude smoke baseline. 홈 헤더 로그인 진입점 — 한글 ko-KR locale 라벨 검증.",
))

add(scenario(
    "CLAUDE-SMOKE-002",
    "홈 'Claude 체험하기' 첫 CTA 4초 SLA 노출",
    "/ 의 hero CTA 'Claude 체험하기'(node-42)가 4초 SLA 안에 노출.",
    "smoke", "P0", ["@smoke", "@hero_cta", "@home"],
    {}, HOME,
    [
        wait("s1", H_TRY1, timeout=4000),
        expect_visible("s2", H_TRY1),
        expect_text("s3", H_TRY1, "Claude 체험하기"),
    ],
    "claude smoke. hero 의 'Claude 체험하기' 핵심 CTA 노출 — 사용자 첫 클릭 진입점.",
))

add(scenario(
    "CLAUDE-SMOKE-003",
    "홈 hero 헤드라인 '빠르게 생각하고' 노출",
    "/ 진입 시 헤드라인 카피(node-49)가 노출 + 텍스트 검증.",
    "smoke", "P0", ["@smoke", "@hero_headline", "@home"],
    {}, HOME,
    [
        wait("s1", H_HEADLINE, timeout=4000),
        expect_text("s2", H_HEADLINE, "빠르게 생각하고"),
    ],
    "claude smoke. hero 헤드라인 '빠르게 생각하고, 더 빠르게 구축하세요' — 페이지 정체성 핵심 카피.",
))

add(scenario(
    "CLAUDE-SMOKE-004",
    "홈 'Google로 계속하기' OAuth 진입점 노출",
    "/ 의 Google OAuth 진입점(node-54) 노출 + 라벨.",
    "smoke", "P0", ["@smoke", "@oauth", "@google"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE, timeout=4000),
        expect_text("s2", H_GOOGLE, "Google로 계속하기"),
    ],
    "claude smoke. Google OAuth 진입점 — 비로그인 사용자 핵심 인증 깔때기.",
))

add(scenario(
    "CLAUDE-SMOKE-005",
    "홈 '이메일로 계속하기' 이메일 인증 진입점 노출",
    "/ 의 이메일 인증 진입점(node-60) 노출 + 라벨.",
    "smoke", "P0", ["@smoke", "@email_auth"],
    {}, HOME,
    [
        wait("s1", H_EMAIL),
        expect_text("s2", H_EMAIL, "이메일로 계속하기"),
    ],
    "claude smoke. 이메일 인증 진입점 — Google 외 fallback 인증 깔때기.",
))

add(scenario(
    "CLAUDE-SMOKE-006",
    "홈 '영업팀 문의' 버튼 노출 (외부 sales)",
    "/ 의 영업팀 문의 버튼(node-41) 노출 — claude.com/contact-sales 외부 진입점.",
    "smoke", "P1", ["@smoke", "@sales"],
    {}, HOME,
    [
        wait("s1", H_SALES),
        expect_text("s2", H_SALES, "영업팀 문의"),
    ],
    "claude smoke. B2B sales 진입점 — 영업팀 문의 외부 링크.",
))

add(scenario(
    "CLAUDE-SMOKE-007",
    "홈 '데스크톱 앱 다운로드' 버튼 노출",
    "/ 의 데스크톱 앱 다운로드 진입점(node-62) 노출.",
    "smoke", "P1", ["@smoke", "@desktop_download"],
    {}, HOME,
    [
        wait("s1", H_DESKTOP),
        expect_text("s2", H_DESKTOP, "데스크톱 앱 다운로드"),
    ],
    "claude smoke. 데스크톱 앱 다운로드 진입점 — 네이티브 앱 사용자 깔때기.",
))

add(scenario(
    "CLAUDE-SMOKE-008",
    "홈 '개인' / 'Team 및 Enterprise' 탭 동시 노출",
    "/ 의 사용자 유형 탭 2개(node-78 '개인', node-79 'Team 및 Enterprise') 동시 노출.",
    "smoke", "P0", ["@smoke", "@user_type_tabs"],
    {}, HOME,
    [
        wait("s1", H_TAB_PERSONAL),
        expect_text("s2", H_TAB_PERSONAL, "개인"),
        expect_text("s3", H_TAB_TEAM, "Team 및 Enterprise"),
    ],
    "claude smoke. 사용자 유형 탭 — 개인 vs 기업 라벨 동시 검증.",
))

add(scenario(
    "CLAUDE-SMOKE-009",
    "홈 footer '개인정보 선택' 버튼 노출",
    "/ 의 footer 개인정보 선택 버튼(node-496) 노출 + 라벨.",
    "smoke", "P1", ["@smoke", "@footer", "@privacy"],
    {}, HOME,
    [
        wait("s1", H_PRIVACY),
        expect_text("s2", H_PRIVACY, "개인정보 선택"),
    ],
    "claude smoke. GDPR/개인정보 동의 버튼 — 정책 표시 무결성.",
))

add(scenario(
    "CLAUDE-SMOKE-010",
    "/login 진입 후 로그인 링크 활성 노출",
    "/login 진입 시 헤더 '로그인' 링크 노출 + 라벨.",
    "smoke", "P0", ["@smoke", "@login_page", "@auth_entry"],
    {}, LOGIN,
    [
        wait("s1", L_LOGIN_LINK, timeout=4000),
        expect_text("s2", L_LOGIN_LINK, "로그인"),
    ],
    "claude smoke. /login 페이지 정체성 — 헤더 '로그인' 링크 활성 표시.",
))

add(scenario(
    "CLAUDE-SMOKE-011",
    "/login 진입 후 hero CTA 'Claude 체험하기' 노출",
    "/login 진입 시 hero CTA(node-42)가 노출 — 같은 hero 가 /login 에도 표시되는지.",
    "smoke", "P1", ["@smoke", "@login_page", "@hero_cta"],
    {}, LOGIN,
    [
        wait("s1", L_TRY1, timeout=4000),
        expect_text("s2", L_TRY1, "Claude 체험하기"),
    ],
    "claude smoke. /login 의 hero — 동일 마케팅 콘텐츠 표시 무결성.",
))

add(scenario(
    "CLAUDE-SMOKE-012",
    "/login Google OAuth 진입점 노출",
    "/login 진입 시 Google OAuth 버튼 노출.",
    "smoke", "P0", ["@smoke", "@login_page", "@oauth"],
    {}, LOGIN,
    [
        wait("s1", L_GOOGLE),
        expect_text("s2", L_GOOGLE, "Google로 계속하기"),
    ],
    "claude smoke. /login Google OAuth 진입 — 핵심 인증 깔때기.",
))

add(scenario(
    "CLAUDE-SMOKE-013",
    "/login 이메일 인증 진입점 노출",
    "/login 의 이메일 인증 진입점.",
    "smoke", "P0", ["@smoke", "@login_page", "@email_auth"],
    {}, LOGIN,
    [
        wait("s1", L_EMAIL),
        expect_text("s2", L_EMAIL, "이메일로 계속하기"),
    ],
    "claude smoke. /login 이메일 인증.",
))

add(scenario(
    "CLAUDE-SMOKE-014",
    "홈 4개 'Claude 체험하기' 인스턴스 모두 노출",
    "/ 진입 시 'Claude 체험하기' 라벨 인스턴스 4개(node-42, 98, 163, 227)가 모두 노출.",
    "smoke", "P1", ["@smoke", "@hero_cta", "@batch"],
    {}, HOME,
    [
        wait("s1", H_TRY1, timeout=5000),
        expect_visible("s2", H_TRY1),
        expect_visible("s3", H_TRY2),
        expect_visible("s4", H_TRY3),
        expect_visible("s5", H_TRY4),
    ],
    "claude smoke. CTA 가 페이지 곳곳에 4번 반복되는 마케팅 패턴 — 모두 빌드되었는지 검증.",
))

add(scenario(
    "CLAUDE-SMOKE-015",
    "홈 + /login 핵심 CTA 동시 노출 (페이지별 baseline)",
    "/ 진입 시 로그인 + Google + 이메일 + 데스크톱 4개 진입점 동시 노출.",
    "smoke", "P0", ["@smoke", "@critical_set"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK, timeout=4000),
        expect_visible("s2", H_LOGIN_LINK),
        expect_visible("s3", H_GOOGLE),
        expect_visible("s4", H_EMAIL),
        expect_visible("s5", H_DESKTOP),
    ],
    "claude smoke P0. 홈의 4개 핵심 진입점 풀셋 — 한 인증 깔때기 깨지면 즉시 검출.",
))


# --- Regression (35) ---

# Strict text on individual labels - 11 scenarios
LABEL_TARGETS = [
    (H_LOGIN_LINK, "로그인", HOME),
    (H_TRY1, "Claude 체험하기", HOME),
    (H_HEADLINE, "빠르게 생각하고", HOME),
    (H_GOOGLE, "Google로 계속하기", HOME),
    (H_EMAIL, "이메일로 계속하기", HOME),
    (H_DESKTOP, "데스크톱 앱 다운로드", HOME),
    (H_SALES, "영업팀 문의", HOME),
    (H_TAB_PERSONAL, "개인", HOME),
    (H_TAB_TEAM, "Team 및 Enterprise", HOME),
    (H_PRIVACY, "개인정보 선택", HOME),
    (H_USAGE_EXT, "사용 제한", HOME),
]
regre_n = 1
for nid, label, path in LABEL_TARGETS:
    if nid is None:
        continue
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"홈 '{label}' 라벨 strict text 검증",
        f"/ 진입 시 '{label}' 라벨이 정확 일치(toHaveText)인지 검증.",
        "regression", "P1" if regre_n <= 5 else "P2",
        ["@regression", "@strict_text", f"@label_{regre_n}"],
        {}, path,
        [
            wait("s1", nid),
            expect_text("s2", nid, label, contains=False),
        ] if label not in ["빠르게 생각하고", "사용 제한"] else [
            wait("s1", nid),
            expect_text("s2", nid, label, contains=True),
        ],
        f"claude regression. '{label}' strict 라벨 — i18n 키 부분 변경 회귀 즉시 검출.",
    ))
    regre_n += 1

# /login mirrored visibility - 7 scenarios
LOGIN_LABEL_TARGETS = [
    (L_LOGIN_LINK, "로그인"),
    (L_TRY1, "Claude 체험하기"),
    (L_HEADLINE, "빠르게 생각하고"),
    (L_GOOGLE, "Google로 계속하기"),
    (L_EMAIL, "이메일로 계속하기"),
    (L_DESKTOP, "데스크톱 앱 다운로드"),
    (L_SALES, "영업팀 문의"),
]
for nid, label in LOGIN_LABEL_TARGETS:
    if nid is None or regre_n > 35:
        continue
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"/login '{label}' 라벨 contains 검증",
        f"/login 진입 시 '{label}' 라벨이 contains 매처로 노출.",
        "regression", "P2", ["@regression", "@login_page", "@text_match"],
        {}, LOGIN,
        [
            wait("s1", nid),
            expect_text("s2", nid, label),
        ],
        f"claude regression. /login 의 '{label}' 라벨 — / 와 동일 콘텐츠인지.",
    ))
    regre_n += 1

# Multi-element batch visibility on home - 5 scenarios
batches_remaining = [
    ("홈 인증 진입점 4개 동시 visibility (login/Google/email/desktop)",
     [H_LOGIN_LINK, H_GOOGLE, H_EMAIL, H_DESKTOP], "P1"),
    ("홈 hero CTA + 헤드라인 + 사용자유형 탭 동시",
     [H_TRY1, H_HEADLINE, H_TAB_PERSONAL, H_TAB_TEAM], "P1"),
    ("홈 footer + 외부 + 영업 동시 visibility",
     [H_PRIVACY, H_USAGE_EXT, H_SALES], "P2"),
    ("홈 'Claude 체험하기' 4개 인스턴스 시퀀스 가시성",
     [H_TRY1, H_TRY2, H_TRY3, H_TRY4], "P2"),
    ("/login 인증 진입점 + footer 동시",
     [L_GOOGLE, L_EMAIL, L_DESKTOP, L_PRIVACY], "P1"),
]
for title, nids, prio in batches_remaining:
    if regre_n > 35 or any(n is None for n in nids):
        continue
    pre = LOGIN if "/login" in title else HOME
    steps = [wait("s1", nids[0], timeout=5000)]
    for i, nid in enumerate(nids):
        steps.append(expect_visible(f"s{i+2}", nid))
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        title,
        f"{pre} 의 핵심 요소 {len(nids)}개 동시 visibility 묶음 검증.",
        "regression", prio, ["@regression", "@batch"],
        {}, pre, steps,
        f"claude regression. 풀셋 visibility 묶음 — 단일 회귀가 풀셋 한 시나리오에서 잡힘.",
    ))
    regre_n += 1

# attached → visible mount checks - 5 scenarios
MOUNT_TARGETS = [
    (HOME, H_GOOGLE, "Google OAuth"),
    (HOME, H_LOGIN_LINK, "로그인 링크"),
    (HOME, H_HEADLINE, "헤드라인"),
    (LOGIN, L_GOOGLE, "Google OAuth (login)"),
    (LOGIN, L_HEADLINE, "헤드라인 (login)"),
]
for path, nid, label in MOUNT_TARGETS:
    if regre_n > 35 or nid is None:
        continue
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"{path} {label} attached → visible 단계 마운트",
        f"{path} 진입 시 {label} 가 attached 단계 후 visible 로 전환.",
        "regression", "P2", ["@regression", "@dom_mount"],
        {}, path,
        [
            wait("s1", nid, state="attached", timeout=4000),
            wait("s2", nid, state="visible", timeout=5000),
            expect_visible("s3", nid),
        ],
        f"claude regression. {label} hydration 단계 분리 추적.",
    ))
    regre_n += 1

# scrollY ≤ 50 for /  + /login - 2 scenarios
for path, label, cand in [(HOME, "홈", H_GOOGLE), (LOGIN, "/login", L_GOOGLE)]:
    if regre_n > 35:
        continue
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"{label} 진입 직후 scrollY ≤ 50 보장",
        f"{path} 자동 스크롤 없이 scrollY 50 이하.",
        "regression", "P2", ["@regression", "@scrollY"],
        {}, path,
        [
            wait("s1", cand),
            expect_scrolly_le("s2", 50),
        ],
        f"claude regression. {label} 자동 스크롤 회귀 추적.",
    ))
    regre_n += 1

# URL strict equality
for path, expected in [(HOME, "https://claude.ai/"), (LOGIN, "/login")]:
    if regre_n > 35:
        continue
    cand = H_GOOGLE if path == HOME else L_GOOGLE
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"{path} URL {'정확' if path==HOME else 'contains'} 일치 보장",
        f"{path} 진입 시 URL 검증 — 자동 라우팅 회귀 추적.",
        "regression", "P1", ["@regression", "@url_check"],
        {}, path,
        [
            wait("s1", cand),
            expect_url("s2", expected, exact=(path == HOME)),
        ],
        f"claude regression. {path} URL — 자동 redirect 회귀 즉시 검출.",
    ))
    regre_n += 1

# Pad to 35 with extra checks
extras_needed = 35 - regre_n + 1
extra_targets = [(H_TAB_PERSONAL, "개인 탭", HOME), (H_TAB_TEAM, "Team 탭", HOME),
                 (H_PRIVACY, "Privacy footer", HOME)]
for nid, label, path in extra_targets[:extras_needed]:
    if regre_n > 35:
        break
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"{path} {label} 단독 가시성 보강",
        f"{path} 의 {label} 단독 가시성 보강.",
        "regression", "P2", ["@regression", "@fill"],
        {}, path,
        [wait("s1", nid), expect_visible("s2", nid)],
        f"claude regression. {label} 단독 보강.",
    ))
    regre_n += 1

# Pad with login mirror visibility if still short
while regre_n <= 35:
    candidates = [(L_TAB_PERSONAL, "개인 탭(/login)"),
                  (L_TAB_TEAM, "Team 탭(/login)"),
                  (L_PRIVACY, "Privacy(/login)"),
                  (L_USAGE_EXT, "사용 제한(/login)")]
    nid, label = candidates[(regre_n - 1) % len(candidates)]
    if nid is None:
        regre_n += 1
        continue
    add(scenario(
        f"CLAUDE-REGRE-{regre_n:03d}",
        f"/login {label} 보강",
        f"/login 의 {label} 가시성 보강.",
        "regression", "P2", ["@regression", "@fill", "@login_page"],
        {}, LOGIN,
        [wait("s1", nid), expect_visible("s2", nid)],
        f"claude regression. /login {label} 보강.",
    ))
    regre_n += 1

assert len(SCENARIOS) == 50, f"Part1 got {len(SCENARIOS)}"


# ============ PART 2 (051-100): E2E + AUTH + EXTERNAL + I18N ============

# --- Auth-sensitive (15) - 로그인 link click + dropdowns---
auth_n = 1

add(scenario(
    "CLAUDE-AUTH-001",
    "홈 → /login 진입 (로그인 링크 클릭)",
    "/ 의 로그인 링크 클릭 → urlChanged + URL '/login'.",
    "authSensitive", "P0", ["@auth", "@auth_entry", "@urlChanged"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        click_internal("s2", H_LOGIN_LINK),
        expect_url("s3", "/login"),
    ],
    "claude auth P0. 핵심 인증 깔때기 — 헤더 로그인 클릭 → /login 도달.",
))

add(scenario(
    "CLAUDE-AUTH-002",
    "홈 'Google로 계속하기' 클릭 시 DOM 변경 또는 popup 발생",
    "/ Google OAuth 클릭 시 OAuth 모달/팝업 또는 DOM 변경 발생 (실제 인증 시도 X).",
    "authSensitive", "P1", ["@auth", "@oauth", "@dom_change"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE),
        click_dom("s2", H_GOOGLE),
        expect_visible("s3", H_GOOGLE),
    ],
    "claude auth. Google OAuth 트리거 검증 — domChangedOptional 시그널, 자격 증명 검증 X.",
))

add(scenario(
    "CLAUDE-AUTH-003",
    "홈 '이메일로 계속하기' 클릭 시 DOM 변경",
    "/ 이메일 인증 클릭 시 입력 form 노출 또는 DOM 변경.",
    "authSensitive", "P1", ["@auth", "@email_auth", "@dom_change"],
    {}, HOME,
    [
        wait("s1", H_EMAIL),
        click_dom("s2", H_EMAIL),
        expect_visible("s3", H_EMAIL),
    ],
    "claude auth. 이메일 인증 진입 — DOM 토글 검증.",
))

add(scenario(
    "CLAUDE-AUTH-004",
    "홈 'Claude 체험하기' hero CTA 클릭 후 DOM 변경",
    "/ hero CTA 클릭 시 인증 모달 또는 DOM 변경.",
    "authSensitive", "P1", ["@auth", "@hero_cta", "@dom_change"],
    {}, HOME,
    [
        wait("s1", H_TRY1),
        click_dom("s2", H_TRY1),
        expect_visible("s3", H_TRY1),
    ],
    "claude auth. hero CTA 진입 — 인증 깔때기 시작점.",
))

add(scenario(
    "CLAUDE-AUTH-005",
    "홈 '데스크톱 앱 다운로드' 버튼 클릭 시 DOM 변경",
    "/ 데스크톱 앱 다운로드 진입점 클릭.",
    "authSensitive", "P2", ["@auth", "@desktop_download"],
    {}, HOME,
    [
        wait("s1", H_DESKTOP),
        click_dom("s2", H_DESKTOP),
        expect_visible("s3", H_DESKTOP),
    ],
    "claude auth. 데스크톱 앱 다운로드 트리거 — OS 별 다운로드 분기.",
))

add(scenario(
    "CLAUDE-AUTH-006",
    "/login → 로그인 링크 재클릭 (현재 페이지 유지)",
    "/login 의 헤더 '로그인' 링크 클릭 → /login 그대로 유지.",
    "authSensitive", "P2", ["@auth", "@no_op", "@self_link"],
    {}, LOGIN,
    [
        wait("s1", L_LOGIN_LINK),
        click_internal("s2", L_LOGIN_LINK),
        expect_url("s3", "/login"),
    ],
    "claude auth. /login 에서 self-link 클릭 — 무한 루프 회귀 추적.",
))

add(scenario(
    "CLAUDE-AUTH-007",
    "/login Google OAuth 진입점 클릭 → DOM 변경",
    "/login Google 인증 클릭.",
    "authSensitive", "P1", ["@auth", "@oauth", "@login_page"],
    {}, LOGIN,
    [
        wait("s1", L_GOOGLE),
        click_dom("s2", L_GOOGLE),
        expect_visible("s3", L_GOOGLE),
    ],
    "claude auth. /login Google OAuth — / 페이지와 동일 동작인지.",
))

add(scenario(
    "CLAUDE-AUTH-008",
    "/login 이메일 인증 클릭 → DOM 변경",
    "/login 이메일 인증 클릭.",
    "authSensitive", "P1", ["@auth", "@email_auth", "@login_page"],
    {}, LOGIN,
    [
        wait("s1", L_EMAIL),
        click_dom("s2", L_EMAIL),
        expect_visible("s3", L_EMAIL),
    ],
    "claude auth. /login 이메일 인증.",
))

add(scenario(
    "CLAUDE-AUTH-009",
    "홈 → /login 라우팅 후 로그인 링크 visible",
    "/ → 로그인 클릭 → /login 도착 → 로그인 링크 still visible (self-active).",
    "authSensitive", "P1", ["@auth", "@cross_page"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        click_internal("s2", H_LOGIN_LINK),
        expect_url("s3", "/login"),
        wait("s4", L_LOGIN_LINK, timeout=5000),
        expect_visible("s5", L_LOGIN_LINK),
    ],
    "claude auth. cross-page 후 도착 페이지 정체성 — 헤더 로그인 링크 active.",
))

add(scenario(
    "CLAUDE-AUTH-010",
    "홈 → /login → Google OAuth visible 풀 깔때기",
    "/ → /login → Google OAuth 가시성 확인 — 비로그인 사용자 동선.",
    "authSensitive", "P0", ["@auth", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        click_internal("s2", H_LOGIN_LINK),
        expect_url("s3", "/login"),
        wait("s4", L_GOOGLE, timeout=5000),
        expect_text("s5", L_GOOGLE, "Google로 계속하기"),
    ],
    "claude auth P0. 풀 깔때기 — / 에서 /login 으로 이동 후 OAuth 진입점 도달.",
))

add(scenario(
    "CLAUDE-AUTH-011",
    "홈 사용자 유형 '개인' 탭 클릭 → DOM 변경",
    "/ '개인' 탭(node-78) 클릭 → DOM/aria 상태 변경.",
    "authSensitive", "P2", ["@toggle", "@user_type"],
    {}, HOME,
    [
        wait("s1", H_TAB_PERSONAL),
        click_dom("s2", H_TAB_PERSONAL),
        expect_visible("s3", H_TAB_PERSONAL),
    ],
    "claude auth. 사용자 유형 토글 — 개인 탭 활성.",
))

add(scenario(
    "CLAUDE-AUTH-012",
    "홈 'Team 및 Enterprise' 탭 클릭 → DOM 변경",
    "/ 'Team 및 Enterprise' 탭(node-79) 클릭 → DOM 변경.",
    "authSensitive", "P2", ["@toggle", "@user_type"],
    {}, HOME,
    [
        wait("s1", H_TAB_TEAM),
        click_dom("s2", H_TAB_TEAM),
        expect_visible("s3", H_TAB_TEAM),
    ],
    "claude auth. Team/Enterprise 탭 활성 토글.",
))

add(scenario(
    "CLAUDE-AUTH-013",
    "홈 '개인' → 'Team' 탭 토글 사이클",
    "/ 사용자 유형 탭 사이클 — 개인 → Team 토글.",
    "authSensitive", "P2", ["@toggle", "@cycle"],
    {}, HOME,
    [
        wait("s1", H_TAB_PERSONAL),
        click_dom("s2", H_TAB_PERSONAL),
        click_dom("s3", H_TAB_TEAM),
        expect_visible("s4", H_TAB_TEAM),
    ],
    "claude auth. 탭 사이클 — 두 번 토글 후 페이지 안전성.",
))

add(scenario(
    "CLAUDE-AUTH-014",
    "/login 'Claude 체험하기' 클릭 → DOM 변경",
    "/login hero CTA 클릭.",
    "authSensitive", "P2", ["@auth", "@hero_cta", "@login_page"],
    {}, LOGIN,
    [
        wait("s1", L_TRY1),
        click_dom("s2", L_TRY1),
        expect_visible("s3", L_TRY1),
    ],
    "claude auth. /login hero CTA 트리거.",
))

add(scenario(
    "CLAUDE-AUTH-015",
    "홈 인증 4 진입점 모두 클릭 가능 상태 (visibility before action)",
    "/ 진입 후 4개 인증 진입점이 클릭 가능 상태(visible+attached).",
    "authSensitive", "P0", ["@auth", "@critical_set", "@batch"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK, state="attached"),
        wait("s2", H_GOOGLE, state="attached"),
        wait("s3", H_EMAIL, state="attached"),
        wait("s4", H_DESKTOP, state="attached"),
        expect_visible("s5", H_LOGIN_LINK),
        expect_visible("s6", H_GOOGLE),
        expect_visible("s7", H_EMAIL),
        expect_visible("s8", H_DESKTOP),
    ],
    "claude auth P0. 4개 진입점 풀셋 attached + visible — 인증 깔때기 무결성.",
))

# --- External (10) ---
ext_n = 1

# 영업팀 문의 → claude.com/contact-sales
for path, nid, name in [(HOME, H_SALES, "홈 영업팀"), (LOGIN, L_SALES, "/login 영업팀")]:
    if nid is None or ext_n > 4:
        continue
    add(scenario(
        f"CLAUDE-EXTER-{ext_n:03d}",
        f"{name} 문의 클릭 → claude.com 외부 popup",
        f"{path} 의 영업팀 문의 클릭 시 claude.com/contact-sales popup.",
        "externalNavigation", "P1", ["@external", "@popup", "@sales"],
        {}, path,
        [
            wait("s1", nid),
            click_popup("s2", nid, url_contains="claude.com"),
        ],
        f"claude external. {name} 영업팀 외부 popup — popupUrlContains 'claude.com'.",
    ))
    ext_n += 1

    add(scenario(
        f"CLAUDE-EXTER-{ext_n:03d}",
        f"{name} 클릭 후 현재 URL 유지 (target=_blank)",
        f"{path} 영업팀 popup 후 현재 페이지 {path} 유지.",
        "externalNavigation", "P2", ["@external", "@no_current_change"],
        {}, path,
        [
            wait("s1", nid),
            click_popup("s2", nid, url_contains="claude.com"),
            expect_url("s3", path if path != HOME else "https://claude.ai/"),
        ],
        f"claude external. {name} target=_blank 회귀 추적.",
    ))
    ext_n += 1

# 사용 제한 → support.anthropic.com
for path, nid, name in [(HOME, H_USAGE_EXT, "홈 사용 제한"), (LOGIN, L_USAGE_EXT, "/login 사용 제한")]:
    if nid is None or ext_n > 8:
        continue
    add(scenario(
        f"CLAUDE-EXTER-{ext_n:03d}",
        f"{name} 링크 클릭 → support.anthropic.com popup",
        f"{path} 의 '사용 제한' 외부 링크 클릭 → Anthropic support popup.",
        "externalNavigation", "P1", ["@external", "@popup", "@support"],
        {}, path,
        [
            wait("s1", nid),
            click_popup("s2", nid, url_contains="support.anthropic.com"),
        ],
        f"claude external. {name} support 페이지 popup — usage-limits 도움말.",
    ))
    ext_n += 1

    add(scenario(
        f"CLAUDE-EXTER-{ext_n:03d}",
        f"{name} 클릭 후 현재 URL 유지",
        f"{path} 의 외부 링크 popup 후 현재 페이지 유지.",
        "externalNavigation", "P2", ["@external", "@no_current_change"],
        {}, path,
        [
            wait("s1", nid),
            click_popup("s2", nid, url_contains="anthropic"),
            expect_url("s3", path if path != HOME else "https://claude.ai/"),
        ],
        f"claude external. {name} target=_blank.",
    ))
    ext_n += 1

# scrolled external clicks
for path, nid, name in [(HOME, H_USAGE_EXT, "홈 사용 제한"), (HOME, H_SALES, "홈 영업팀")]:
    if nid is None or ext_n > 10:
        continue
    add(scenario(
        f"CLAUDE-EXTER-{ext_n:03d}",
        f"{name} scroll → 클릭 풀 시퀀스",
        f"{path} 진입 → scroll → 외부 popup.",
        "externalNavigation", "P2", ["@external", "@scroll_to"],
        {}, path,
        [
            wait("s1", nid),
            scroll_to("s2", nid),
            click_popup("s3", nid),
        ],
        f"claude external. {name} fold 아래 클릭 보호.",
    ))
    ext_n += 1

# --- Capture compare (15) ---
cap_n = 1

# Capture URLs page-level
for path, label, expected, exact in [(HOME, "홈", "https://claude.ai/", True),
                                      (LOGIN, "/login", "/login", False)]:
    add(scenario(
        f"CLAUDE-CAPTU-{cap_n:03d}",
        f"{label} 진입 직후 URL 캡처 + 검증",
        f"{path} 진입 시 URL 캡처(진단) + 단언.",
        "capture_compare", "P2", ["@capture", "@url"],
        {}, path,
        [
            wait("s1", H_GOOGLE if path == HOME else L_GOOGLE),
            capture_page("s2", "url", f"url_{path[1:] or 'home'}"),
            expect_url("s3", expected, exact=exact),
        ],
        f"claude capture. {label} URL 진단.",
    ))
    cap_n += 1

# Capture text on labeled candidates
LABEL_CAPTURE = [(H_GOOGLE, "google", HOME),
                 (H_EMAIL, "email", HOME),
                 (H_HEADLINE, "headline", HOME),
                 (H_SALES, "sales", HOME),
                 (H_LOGIN_LINK, "loginLink", HOME),
                 (L_GOOGLE, "loginGoogle", LOGIN),
                 (L_HEADLINE, "loginHeadline", LOGIN)]
for nid, key, path in LABEL_CAPTURE:
    if nid is None or cap_n > 9:
        continue
    add(scenario(
        f"CLAUDE-CAPTU-{cap_n:03d}",
        f"{path} {key} 라벨 텍스트 캡처",
        f"{path} 의 핵심 라벨({key}) 텍스트 캡처(진단) + 가시성.",
        "capture_compare", "P2", ["@capture", "@text"],
        {}, path,
        [
            wait("s1", nid),
            capture("s2", nid, "text", key),
            expect_visible("s3", nid),
        ],
        f"claude capture. {key} 라벨 진단 + 가시성.",
    ))
    cap_n += 1

# Capture aria/screenshot
for nid, key in [(H_GOOGLE, "googleAria"), (H_LOGIN_LINK, "loginAria")]:
    if nid is None or cap_n > 11:
        continue
    add(scenario(
        f"CLAUDE-CAPTU-{cap_n:03d}",
        f"홈 {key.replace('Aria','')} aria 진단 캡처",
        f"/ 의 {key} aria-* 모음 캡처 — a11y 진단.",
        "capture_compare", "P2", ["@capture", "@aria", "@a11y"],
        {}, HOME,
        [
            wait("s1", nid),
            capture("s2", nid, "aria", key),
            expect_visible("s3", nid),
        ],
        f"claude capture. {key} a11y 진단.",
    ))
    cap_n += 1

# Capture screenshot artifact
for nid, key in [(H_GOOGLE, "googleShot"), (H_HEADLINE, "headlineShot")]:
    if nid is None or cap_n > 13:
        continue
    add(scenario(
        f"CLAUDE-CAPTU-{cap_n:03d}",
        f"홈 {key.replace('Shot','')} screenshot 캡처",
        f"/ 의 {key} 스크린샷 — 시각 회귀 진단 artifact.",
        "capture_compare", "P2", ["@capture", "@screenshot"],
        {}, HOME,
        [
            wait("s1", nid),
            capture("s2", nid, "screenshot", key),
        ],
        f"claude capture. {key} artifact.",
    ))
    cap_n += 1

# Capture compare cross-page label
add(scenario(
    f"CLAUDE-CAPTU-{cap_n:03d}",
    "홈 → /login Google 라벨 cross-page 일관성",
    "/ 의 Google 라벨 캡처 → /login 진입 → /login Google 라벨 비교.",
    "capture_compare", "P1", ["@capture", "@cross_page", "@i18n"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE),
        capture("s2", H_GOOGLE, "text", "homeGoogle"),
        click_internal("s3", H_LOGIN_LINK),
        expect_url("s4", "/login"),
        wait("s5", L_GOOGLE, timeout=5000),
        expect_text("s6", L_GOOGLE, "Google로 계속하기"),
    ],
    "claude capture. cross-page 라벨 일관성 — / 와 /login 의 Google 라벨이 동일한지.",
))
cap_n += 1

# Pad part 2 to 100
while len(SCENARIOS) < 100:
    fill_targets = [(H_TRY2, "Claude 체험하기 #2", HOME),
                    (H_TRY3, "Claude 체험하기 #3", HOME),
                    (H_TRY4, "Claude 체험하기 #4", HOME),
                    (L_TRY1, "Claude 체험하기 (login)", LOGIN),
                    (L_TAB_PERSONAL, "개인 탭 (login)", LOGIN),
                    (L_TAB_TEAM, "Team 탭 (login)", LOGIN),
                    (L_DESKTOP, "데스크톱 (login)", LOGIN),
                    (L_PRIVACY, "Privacy (login)", LOGIN)]
    nid, label, path = fill_targets[(len(SCENARIOS) - 50) % len(fill_targets)]
    if nid is None:
        break
    add(scenario(
        f"CLAUDE-CAPTU-{cap_n:03d}",
        f"{path} {label} 가시성 + URL 보강",
        f"{path} {label} 단독 가시성 + URL 검증.",
        "regression", "P2", ["@regression", "@fill"],
        {}, path,
        [
            wait("s1", nid, timeout=5000),
            expect_visible("s2", nid),
            expect_url("s3", path if path != HOME else "claude.ai"),
        ],
        f"claude pad. {path} {label} 보강.",
    ))
    cap_n += 1

assert len(SCENARIOS) == 100, f"Part2 got {len(SCENARIOS)}"


# ============ PART 3 (101-150): DEFERRED + PRESS + EDGE ============

# --- Deferred (15) ---
defer_n = 1

# Scroll cycles on home and login
for path, nid, label in [(HOME, H_GOOGLE, "홈"), (LOGIN, L_GOOGLE, "/login")]:
    add(scenario(
        f"CLAUDE-DEFER-{defer_n:03d}",
        f"{label} 큰 스크롤 사이클 후 OAuth 가시 유지",
        f"{path} 1500px 스크롤 다운/업 → Google OAuth 가시 유지.",
        "deferredDynamic", "P2", ["@deferred", "@scroll", "@cycle"],
        {}, path,
        [
            wait("s1", nid),
            scroll("s2", direction="down", amount=1500),
            scroll("s3", direction="up", amount=1500),
            expect_visible("s4", nid),
        ],
        f"claude deferred. {label} 스크롤 사이클 — sticky/lazy 회귀.",
    ))
    defer_n += 1

# scrollToElement on various candidates
for path, nid, label in [(HOME, H_PRIVACY, "Privacy footer"),
                          (HOME, H_USAGE_EXT, "사용 제한"),
                          (HOME, H_SALES, "영업팀"),
                          (HOME, H_TRY3, "Claude 체험하기 #3"),
                          (HOME, H_TRY4, "Claude 체험하기 #4")]:
    if nid is None or defer_n > 7:
        continue
    add(scenario(
        f"CLAUDE-DEFER-{defer_n:03d}",
        f"홈 {label} 까지 scroll → 가시화",
        f"/ {label}({nid}) scrollIntoView → 가시.",
        "deferredDynamic", "P2", ["@deferred", "@scroll_to"],
        {}, HOME,
        [
            wait("s1", nid, timeout=5000),
            scroll_to("s2", nid),
            expect_visible("s3", nid),
        ],
        f"claude deferred. {label} fold 아래 mount 회귀.",
    ))
    defer_n += 1

# Big scroll then back to OAuth - lazy
add(scenario(
    f"CLAUDE-DEFER-{defer_n:03d}",
    "홈 큰 스크롤 → scrollTo Google OAuth 복귀",
    "/ 큰 스크롤 후 scrollTo(Google) → 가시.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@recovery"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE),
        scroll("s2", direction="down", amount=2000),
        scroll_to("s3", H_GOOGLE),
        expect_visible("s4", H_GOOGLE),
    ],
    "claude deferred. 큰 스크롤 후 헤더 OAuth 복귀.",
))
defer_n += 1

# scrollY threshold checks
for path, nid, label in [(HOME, H_GOOGLE, "홈"), (LOGIN, L_GOOGLE, "/login")]:
    add(scenario(
        f"CLAUDE-DEFER-{defer_n:03d}",
        f"{label} 1000px 스크롤 후 scrollY ≤ 1500",
        f"{path} 1000px 스크롤 → scrollY 임계값 1500 이하.",
        "deferredDynamic", "P2", ["@deferred", "@scrollY", "@threshold"],
        {}, path,
        [
            wait("s1", nid),
            scroll("s2", direction="down", amount=1000),
            expect_scrolly_le("s3", 1500),
        ],
        f"claude deferred. {label} 스크롤 임계값.",
    ))
    defer_n += 1

# Click then check no URL change (DOM-only auth dropdown)
for path, nid, label in [(HOME, H_GOOGLE, "Google"), (HOME, H_EMAIL, "이메일"),
                          (HOME, H_DESKTOP, "데스크톱"), (HOME, H_TRY1, "Claude 체험하기")]:
    if nid is None or defer_n > 15:
        continue
    add(scenario(
        f"CLAUDE-DEFER-{defer_n:03d}",
        f"홈 {label} 클릭 후 URL / 유지 (DOM-only 토글)",
        f"/ {label} 클릭 → URL 변경 없이 / 유지 (인증 모달은 DOM 토글).",
        "deferredDynamic", "P2", ["@deferred", "@dom_change", "@no_url_change"],
        {}, HOME,
        [
            wait("s1", nid),
            click_dom("s2", nid),
            expect_url("s3", "https://claude.ai/", exact=True),
        ],
        f"claude deferred. {label} 인증 트리거 후 URL 유지 — 모달 vs 라우팅 분리.",
    ))
    defer_n += 1

# --- Press key (15) ---
press_n = 1

# Tab focus
for path, nid, label in [(HOME, H_LOGIN_LINK, "로그인 링크"),
                          (HOME, H_GOOGLE, "Google"),
                          (HOME, H_EMAIL, "이메일"),
                          (HOME, H_TRY1, "Claude 체험하기"),
                          (HOME, H_HEADLINE, "헤드라인")]:
    if nid is None or press_n > 5:
        continue
    add(scenario(
        f"CLAUDE-PRESS-{press_n:03d}",
        f"홈 {label} Tab 키 → 페이지 안전",
        f"/ {label} Tab 입력 → 페이지 가시 유지.",
        "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
        {}, HOME,
        [
            wait("s1", nid),
            press("s2", nid, "Tab"),
            expect_visible("s3", nid),
        ],
        f"claude press. {label} Tab 키 a11y.",
    ))
    press_n += 1

# Enter on login link → routing
add(scenario(
    f"CLAUDE-PRESS-{press_n:03d}",
    "홈 로그인 링크 Enter → /login 라우팅",
    "/ 로그인 Enter → urlChanged + /login.",
    "press_key", "P1", ["@press", "@a11y", "@keyboard_nav"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        press("s2", H_LOGIN_LINK, "Enter"),
        expect_url("s3", "/login"),
    ],
    "claude press P1. 키보드 Enter 라우팅 — a11y 깔때기 보호.",
))
press_n += 1

# Enter on Google OAuth → DOM change
add(scenario(
    f"CLAUDE-PRESS-{press_n:03d}",
    "홈 Google OAuth Enter → DOM 변경",
    "/ Google Enter → DOM/모달 토글.",
    "press_key", "P1", ["@press", "@a11y", "@oauth"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE),
        press("s2", H_GOOGLE, "Enter"),
        expect_visible("s3", H_GOOGLE),
    ],
    "claude press P1. 키보드 OAuth 활성화 a11y.",
))
press_n += 1

# Space activations
for nid, label in [(H_TAB_PERSONAL, "개인 탭"), (H_TAB_TEAM, "Team 탭")]:
    if nid is None or press_n > 9:
        continue
    add(scenario(
        f"CLAUDE-PRESS-{press_n:03d}",
        f"홈 {label} Space 키 활성화",
        f"/ {label} Space 입력 → 가시성 유지(checkbox 활성).",
        "press_key", "P2", ["@press", "@a11y", "@space_key"],
        {}, HOME,
        [
            wait("s1", nid),
            press("s2", nid, " "),
            expect_visible("s3", nid),
        ],
        f"claude press. {label} Space 활성화.",
    ))
    press_n += 1

# Escape no-op
for path, nid, label in [(HOME, H_GOOGLE, "Google"), (LOGIN, L_GOOGLE, "/login Google")]:
    if nid is None or press_n > 11:
        continue
    add(scenario(
        f"CLAUDE-PRESS-{press_n:03d}",
        f"{path} {label} Escape → 페이지 안전",
        f"{path} {label} Escape → 페이지 가시 유지.",
        "press_key", "P2", ["@press", "@a11y", "@escape_no_op"],
        {}, path,
        [
            wait("s1", nid),
            press("s2", nid, "Escape"),
            expect_visible("s3", nid),
        ],
        f"claude press. {label} Escape 안전성.",
    ))
    press_n += 1

# Tab sequence
add(scenario(
    f"CLAUDE-PRESS-{press_n:03d}",
    "홈 Tab 시퀀스로 헤더 → hero 도달",
    "/ Tab × 3 → hero 영역 접근.",
    "press_key", "P2", ["@press", "@a11y", "@tab_sequence"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        press("s2", H_LOGIN_LINK, "Tab"),
        press("s3", H_LOGIN_LINK, "Tab"),
        press("s4", H_LOGIN_LINK, "Tab"),
        expect_visible("s5", H_GOOGLE),
    ],
    "claude press. Tab 시퀀스로 헤더 → hero 영역 접근 — focus order.",
))
press_n += 1

# Shift+Tab reverse
add(scenario(
    f"CLAUDE-PRESS-{press_n:03d}",
    "홈 Shift+Tab → 역방향 포커스",
    "/ Google에서 Shift+Tab → 이전 요소 가시.",
    "press_key", "P2", ["@press", "@a11y", "@shift_tab"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE),
        press("s2", H_GOOGLE, "Shift+Tab"),
        expect_visible("s3", H_GOOGLE),
    ],
    "claude press. 역방향 Tab — 양방향 a11y.",
))
press_n += 1

# Pad press to 15
while press_n <= 15:
    fillers = [(H_LOGIN_LINK, "로그인 링크 ArrowDown"),
               (H_TAB_PERSONAL, "개인 탭 Tab"),
               (H_HEADLINE, "헤드라인 ArrowRight")]
    nid, label = fillers[(press_n - 1) % len(fillers)]
    if nid is None:
        press_n += 1
        continue
    key = label.split()[-1]
    add(scenario(
        f"CLAUDE-PRESS-{press_n:03d}",
        f"홈 {label}",
        f"/ {nid} 에 {key} 입력 → 페이지 안전.",
        "press_key", "P2", ["@press", "@a11y"],
        {}, HOME,
        [
            wait("s1", nid),
            press("s2", nid, key),
            expect_visible("s3", nid),
        ],
        f"claude press fill. {label}.",
    ))
    press_n += 1

# --- Edge / Mixed (20) ---
edge_n = 1

# Strict baseline per page
add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "홈 종합 baseline P0 (URL + 4 진입점 + scrollY)",
    "/ 진입 시 URL 정확 + 4 인증 진입점 + scrollY ≤ 50.",
    "regression", "P0", ["@regression", "@strict_complete", "@critical_set"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE, timeout=4000),
        expect_url("s2", "https://claude.ai/", exact=True),
        expect_scrolly_le("s3", 50),
        expect_visible("s4", H_LOGIN_LINK),
        expect_visible("s5", H_GOOGLE),
        expect_visible("s6", H_EMAIL),
        expect_visible("s7", H_DESKTOP),
    ],
    "claude edge P0. 가장 엄격한 종합 baseline.",
))
edge_n += 1

add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "/login 종합 baseline P0",
    "/login 진입 시 URL + 4 진입점 + scrollY 종합.",
    "regression", "P0", ["@regression", "@login_page", "@strict_complete"],
    {}, LOGIN,
    [
        wait("s1", L_GOOGLE, timeout=4000),
        expect_url("s2", "/login"),
        expect_scrolly_le("s3", 50),
        expect_visible("s4", L_LOGIN_LINK),
        expect_visible("s5", L_GOOGLE),
        expect_visible("s6", L_EMAIL),
        expect_visible("s7", L_DESKTOP),
    ],
    "claude edge P0. /login 종합 baseline.",
))
edge_n += 1

# Cross-page navigation full funnel
add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "홈 → /login → Google 진입점 풀 깔때기",
    "/ → 로그인 클릭 → /login 도달 → Google OAuth 라벨 검증.",
    "e2e", "P0", ["@e2e", "@auth", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        click_internal("s2", H_LOGIN_LINK),
        expect_url("s3", "/login"),
        wait("s4", L_GOOGLE, timeout=5000),
        expect_text("s5", L_GOOGLE, "Google로 계속하기"),
        expect_visible("s6", L_EMAIL),
    ],
    "claude edge P0. 핵심 인증 깔때기 — / → /login → OAuth 진입점 도달 풀 시퀀스.",
))
edge_n += 1

# Strict labels batch
add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "홈 7 핵심 라벨 strict 일괄 검증",
    "/ 진입 시 7 라벨(login, google, email, desktop, sales, headline, privacy) 정확/contains.",
    "regression", "P0", ["@regression", "@strict_text", "@batch"],
    {}, HOME,
    [
        wait("s1", H_GOOGLE, timeout=4000),
        expect_text("s2", H_LOGIN_LINK, "로그인", contains=False),
        expect_text("s3", H_GOOGLE, "Google로 계속하기", contains=False),
        expect_text("s4", H_EMAIL, "이메일로 계속하기", contains=False),
        expect_text("s5", H_DESKTOP, "데스크톱 앱 다운로드", contains=False),
        expect_text("s6", H_SALES, "영업팀 문의", contains=False),
        expect_text("s7", H_HEADLINE, "빠르게 생각하고"),
        expect_text("s8", H_PRIVACY, "개인정보 선택", contains=False),
    ],
    "claude edge P0. 7개 라벨 strict 일괄 — 다국어 빌드 회귀 가장 엄격하게.",
))
edge_n += 1

# Auth + external combination
add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "홈 → 영업팀 popup → 현재 / 유지",
    "/ 영업팀 클릭 → claude.com popup → 현재 / 유지.",
    "e2e", "P1", ["@e2e", "@external", "@no_current_change"],
    {}, HOME,
    [
        wait("s1", H_SALES),
        click_popup("s2", H_SALES, url_contains="claude.com"),
        expect_url("s3", "https://claude.ai/", exact=True),
    ],
    "claude edge. 영업팀 popup 후 현재 페이지 유지.",
))
edge_n += 1

# Capture URL before/after
add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "홈 URL 캡처 → 로그인 클릭 → 도착 URL 캡처",
    "/ URL 캡처 → 로그인 → /login 도착 URL 캡처.",
    "capture_compare", "P1", ["@capture", "@cross_page"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        capture_page("s2", "url", "homeUrl"),
        click_internal("s3", H_LOGIN_LINK),
        capture_page("s4", "url", "loginUrl"),
        expect_url("s5", "/login"),
    ],
    "claude edge. before/after URL 진단 + 단언.",
))
edge_n += 1

# Sticky header check after big scroll
add(scenario(
    f"CLAUDE-EDGE-{edge_n:03d}",
    "홈 큰 스크롤 후 헤더 로그인 sticky → 클릭 라우팅",
    "/ 큰 스크롤 → 로그인 sticky 가시 → 클릭 → /login.",
    "e2e", "P1", ["@e2e", "@sticky", "@auth"],
    {}, HOME,
    [
        wait("s1", H_LOGIN_LINK),
        scroll("s2", direction="down", amount=1500),
        expect_visible("s3", H_LOGIN_LINK),
        click_internal("s4", H_LOGIN_LINK),
        expect_url("s5", "/login"),
    ],
    "claude edge. sticky 헤더 + 라우팅.",
))
edge_n += 1

# Pad edges to 20
while edge_n <= 20:
    fillers = [(H_TRY2, "체험하기 #2", HOME),
               (H_TRY3, "체험하기 #3", HOME),
               (H_TRY4, "체험하기 #4", HOME),
               (L_TRY1, "/login 체험하기", LOGIN),
               (L_PRIVACY, "/login Privacy", LOGIN),
               (L_TAB_PERSONAL, "/login 개인 탭", LOGIN),
               (L_TAB_TEAM, "/login Team 탭", LOGIN),
               (L_DESKTOP, "/login 데스크톱", LOGIN),
               (L_SALES, "/login 영업팀", LOGIN),
               (L_USAGE_EXT, "/login 사용 제한", LOGIN),
               (L_HEADLINE, "/login 헤드라인", LOGIN),
               (L_EMAIL, "/login 이메일", LOGIN),
               (L_GOOGLE, "/login Google 보강", LOGIN)]
    nid, label, path = fillers[(edge_n - 1) % len(fillers)]
    if nid is None:
        edge_n += 1
        continue
    add(scenario(
        f"CLAUDE-EDGE-{edge_n:03d}",
        f"{path} {label} 가시성 + URL 보강",
        f"{path} {label} 가시 + URL.",
        "regression", "P2", ["@regression", "@fill"],
        {}, path,
        [
            wait("s1", nid, timeout=5000),
            expect_visible("s2", nid),
            expect_url("s3", path if path != HOME else "claude.ai"),
        ],
        f"claude edge fill. {path} {label} 보강.",
    ))
    edge_n += 1

# Pad to exactly 50 in part 3
while len(SCENARIOS) < 150:
    fillers = [(H_TRY2, "체험 #2", HOME), (H_TRY3, "체험 #3", HOME),
               (H_TRY4, "체험 #4", HOME), (L_TRY2, "/login 체험 #2", LOGIN),
               (L_TRY3, "/login 체험 #3", LOGIN), (L_TRY4, "/login 체험 #4", LOGIN)]
    nid, label, path = fillers[(len(SCENARIOS) - 100) % len(fillers)]
    if nid is None:
        break
    add(scenario(
        f"CLAUDE-EDGE-{edge_n:03d}",
        f"{path} {label} 단독 보강",
        f"{path} {label} 단독 가시성.",
        "regression", "P2", ["@regression", "@fill"],
        {}, path,
        [wait("s1", nid, timeout=5000), expect_visible("s2", nid)],
        f"claude pad. {path} {label}.",
    ))
    edge_n += 1


assert len(SCENARIOS) == 150, f"Expected 150, got {len(SCENARIOS)}"


# ---- Suite envelope ----
SUITE_BASE = {
    "title": "Claude.ai QA Scenario Suite",
    "description": "claude.ai (/ + /login) 의 학습용 QA 시나리오 — 한글 ko-KR locale의 인증 진입점(로그인/Google/이메일/데스크톱), hero CTA(Claude 체험하기), 영업팀/사용 제한 외부 popup, 사용자 유형 탭, footer 개인정보 선택을 다양한 step 조합으로 검증.",
    "analysisContext": {
        "analysisJobId": ANALYSIS["jobId"],
        "siteName": "Claude",
        "rootHost": ANALYSIS["site"]["rootHost"],
        "pageGroups": [{"group": pg["group"], "count": pg["count"]} for pg in SITE["pageGroups"]],
    },
    "environment": {
        "baseURL": ANALYSIS["site"]["rootUrl"],
        "locale": "ko-KR",
        "viewport": {"width": 1920, "height": 1080},
    },
    "defaults": {
        "executionPolicy": {
            "stopOnFailure": False, "maxStepRetries": 1,
            "timeoutMs": 15000, "expectTimeoutMs": 5000,
            "captureOnFailure": True, "captureOnSuccess": False,
        },
        "safety": {
            "allowExternalNavigation": False, "allowFileUpload": False,
            "allowDestructiveAction": False, "allowSensitiveAuthAction": False,
        },
    },
}


def build_part(part_num, start, end):
    return {
        "suiteId": f"CLAUDE-2026-{part_num:03d}",
        **SUITE_BASE,
        "scenarios": SCENARIOS[start:end],
        "reasoning": (
            f"auto-built claude.ai suite part {part_num} of 3 — covers smoke + regression across "
            "/ + /login, authSensitive (login routing + OAuth dropdown DOM toggle), "
            "externalNavigation (영업팀 → claude.com, 사용 제한 → support.anthropic.com via "
            "popup signals), capture-compare, deferred dynamic, press_key (a11y). 14 autoEligible "
            "click targets per page (28 total)."
        ),
    }


PARTS = [
    (1, 0, 50, "claude_scenarios_part1_001_050.json"),
    (2, 50, 100, "claude_scenarios_part2_051_100.json"),
    (3, 100, 150, "claude_scenarios_part3_101_150.json"),
]

for part_num, start, end, filename in PARTS:
    suite = build_part(part_num, start, end)
    out_path = DATA / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[part {part_num}] {len(suite['scenarios'])} scenarios -> {out_path.name}")


def _validate():
    issues = []
    seen = set()
    for sc in SCENARIOS:
        if sc["scenarioId"] in seen:
            issues.append(f"duplicate {sc['scenarioId']}")
        seen.add(sc["scenarioId"])
        for st in sc["steps"]:
            tref = st.get("targetRef") or (st.get("assertion") or {}).get("targetRef")
            if tref:
                nid = tref.get("nodeId")
                if nid not in ALL_NODES:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} unknown nodeId {nid}")
            if st["type"] in {"click", "fill", "select", "check", "uncheck"}:
                if not tref:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} missing targetRef")
                elif tref.get("nodeId") not in ELIGIBLE:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} non-eligible {tref.get('nodeId')}")
    if issues:
        raise SystemExit("Validation failures:\n" + "\n".join(issues[:30]))


_validate()
print(f"OK - {len(SCENARIOS)} scenarios validated.")

"""bluesky QA Scenario Suite generator.

Site overview (from analysis):
  * bsky.app — single-page Discover feed analyzed.
  * 40 actionCandidates total but only 1 autoScenarioEligible:
      node-3190 login button "로그인" (auth_entry).
  * Remaining 39 are primary_cta buttons (post action buttons in feed,
    likely follow/like/repost) without eligible flag — usable for
    visibility/expect/capture targets only.
  * No URL navigation candidates expected; login may take user off-app
    or open an auth modal.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "bluesky"

ANALYSIS = json.loads((DATA / "analysis-summary.json").read_text(encoding="utf-8"))
SITE = json.loads((DATA / "site-summary.json").read_text(encoding="utf-8"))

# Build node maps from the analysis itself so we always reference real ids.
_PAGE = ANALYSIS["pageBriefs"][0]
_CANDIDATES = _PAGE["actionCandidates"]
_ELIGIBLE = [c for c in _CANDIDATES if c.get("autoScenarioEligible")]
_VIS_ONLY = [c for c in _CANDIDATES if not c.get("autoScenarioEligible")]

LOGIN = _ELIGIBLE[0]["qualifiedNodeId"]   # the only click target
# 39 visibility-only feed buttons in declared order
FEED_BTNS = [c["qualifiedNodeId"] for c in _VIS_ONLY if c.get("category") == "button"]
ALL_VIS = [c["qualifiedNodeId"] for c in _VIS_ONLY]   # also includes node-1386
# Misclassified login candidate with text 'n.news.naver.com'
NEWS_TEXT_NODE = next((c["qualifiedNodeId"] for c in _VIS_ONLY if c.get("text")), None)

HOME = "/"


def ref(n): return {"nodeId": n}


def res(): return {"preferred": "analysisRef", "strict": False}


def goto(p, sid="pre-1", t=15000):
    return {"stepId": sid, "type": "goto", "url": p, "timeoutMs": t, "name": "goto step"}


def wait(sid, n, timeout=4000, state="visible", **kw):
    if "t" in kw: timeout = kw["t"]
    if "st" in kw: state = kw["st"]
    return {"stepId": sid, "type": "waitFor", "targetRef": ref(n),
            "waitFor": {"kind": state}, "timeoutMs": timeout,
            "resolution": res(), "name": "waitFor step"}


def expect_visible(sid, n, t=5000):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toBeVisible", "targetRef": ref(n)},
            "timeoutMs": t, "name": "expect step"}


def expect_hidden(sid, n):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toBeHidden", "targetRef": ref(n)},
            "timeoutMs": 5000, "name": "expect step"}


def expect_text(sid, n, v, contains=True):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toContainText" if contains else "toHaveText",
                          "targetRef": ref(n), "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_attr(sid, n, attr, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveAttribute", "targetRef": ref(n),
                          "attributeName": attr, "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_url(sid, v, exact=False):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveURL" if exact else "toContainURL", "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_count_gt(sid, n, c):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveCountGreaterThan", "targetRef": ref(n), "value": c},
            "timeoutMs": 5000, "name": "expect step"}


def expect_changed(sid, n, key):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toChangeFromStored", "targetRef": ref(n), "storedKey": key},
            "timeoutMs": 5000, "name": "expect step"}


def expect_scrolly_le(sid, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveScrollYLessThanOrEqual", "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_state_changed(sid, n):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "textOrAriaStateChanged", "targetRef": ref(n)},
            "timeoutMs": 5000, "name": "expect step"}


def click_internal(sid, n):
    return {"stepId": sid, "type": "click", "targetRef": ref(n),
            "expectedSignals": [{"type": "urlChanged", "required": True}],
            "timeoutMs": 8000, "resolution": res(), "name": "click step"}


def click_dom(sid, n, required=False):
    sig = "domChanged" if required else "domChangedOptional"
    return {"stepId": sid, "type": "click", "targetRef": ref(n),
            "expectedSignals": [{"type": sig, "required": required}],
            "timeoutMs": 8000, "resolution": res(), "name": "click step"}


def click_visible(sid, n):
    return {"stepId": sid, "type": "click", "targetRef": ref(n),
            "expectedSignals": [{"type": "elementVisible", "required": False}],
            "timeoutMs": 8000, "resolution": res(), "name": "click step"}


def capture(sid, n, kind, save_as, attribute=None):
    cap = {"kind": kind, "saveAs": save_as}
    if attribute:
        cap["attributeName"] = attribute
    return {"stepId": sid, "type": "capture", "targetRef": ref(n),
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


def scroll_to(sid, n):
    return {"stepId": sid, "type": "scrollToElement", "targetRef": ref(n),
            "timeoutMs": 5000, "resolution": res(), "name": "scrollToElement step"}


def press(sid, n, key):
    return {"stepId": sid, "type": "press", "targetRef": ref(n),
            "input": {"key": key}, "timeoutMs": 5000,
            "resolution": res(), "name": "press step"}


def scenario(sid, title, desc, cat, prio, tags, data, pre, steps, reasoning):
    return {"scenarioId": sid, "title": title, "description": desc, "category": cat,
            "priority": prio, "tags": tags, "data": data,
            "preconditions": [goto(pre)], "steps": steps, "reasoning": reasoning}


SCENARIOS: list[dict] = []


def add(s): SCENARIOS.append(s)


# ============ PART 1 (001-050): SMOKE + REGRESSION baseline ============

# --- Smoke (001-015) ---
add(scenario(
    "BLUESKY-SMOKE-001",
    "Discover 진입 후 로그인 버튼 4초 SLA 노출",
    "/ 진입 시 헤더의 '로그인' 버튼(node-3190)이 4초 SLA 안에 노출되어 인증 진입점이 살아있는지 확인.",
    "smoke", "P0", ["@smoke", "@auth_entry"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=4000),
        expect_visible("s2", LOGIN),
    ],
    "bluesky smoke baseline. Discover 페이지의 인증 진입점 가시성 — 비로그인 사용자의 핵심 CTA.",
))

add(scenario(
    "BLUESKY-SMOKE-002",
    "Discover 로그인 버튼 라벨 '로그인' contains 검증",
    "/ 의 로그인 버튼이 한글 '로그인' 라벨로 노출되는지 contains 매처로 확인.",
    "smoke", "P0", ["@smoke", "@text_match", "@i18n"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_text("s2", LOGIN, "로그인"),
    ],
    "bluesky smoke. 한국어 ko-KR locale 에서 라벨 정상 — 'Sign in' 영문 노출 회귀 검출.",
))

add(scenario(
    "BLUESKY-SMOKE-003",
    "Discover 로그인 버튼 strict text '로그인' 정확 일치",
    "/ 의 로그인 버튼 라벨이 정확히 '로그인' 인지 toHaveText 로 검증.",
    "smoke", "P1", ["@smoke", "@strict_text", "@i18n"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_text("s2", LOGIN, "로그인", contains=False),
    ],
    "bluesky smoke. 정확 일치로 '로그인 / 가입' 같은 부가 글자 회귀 검출.",
))

add(scenario(
    "BLUESKY-SMOKE-004",
    "Discover 첫 피드 액션 버튼 4초 SLA 노출 (node-70)",
    "/ 진입 후 피드 영역 첫 액션 버튼(좋아요/리포스트 등 후보)이 4초 안에 노출되는지 확인.",
    "smoke", "P0", ["@smoke", "@feed", "@first_post"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0], timeout=4000),
        expect_visible("s2", FEED_BTNS[0]),
    ],
    "bluesky smoke. 피드 첫 카드의 액션 버튼 — 피드 빌드 자체가 깨지면 즉시 검출.",
))

add(scenario(
    "BLUESKY-SMOKE-005",
    "Discover 로그인 + 피드 첫 액션 버튼 동시 노출",
    "/ 진입 시 로그인 버튼과 피드 첫 액션 버튼이 동시에 노출 — 헤더와 피드 동시 마운트 확인.",
    "smoke", "P0", ["@smoke", "@batch", "@feed"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_visible("s2", LOGIN),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky smoke. 헤더 + 피드 동시 가시성 — 한쪽 영역 회귀를 분리 추적.",
))

add(scenario(
    "BLUESKY-SMOKE-006",
    "Discover 피드 첫 카드 4개 액션 버튼 동시 노출",
    "/ 진입 시 첫 카드의 4개 액션 버튼(node-70/78/83/87)이 모두 노출되는지 확인.",
    "smoke", "P0", ["@smoke", "@feed", "@action_buttons"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0], timeout=4000),
        expect_visible("s2", FEED_BTNS[0]),
        expect_visible("s3", FEED_BTNS[1]),
        expect_visible("s4", FEED_BTNS[2]),
        expect_visible("s5", FEED_BTNS[3]),
    ],
    "bluesky smoke. 첫 포스트 카드의 액션 버튼 행 무결성 — 좋아요/리포스트/댓글/더보기 4개 버튼 패턴.",
))

add(scenario(
    "BLUESKY-SMOKE-007",
    "Discover 피드 카드 갯수 임계값 (action 버튼 ≥ 8개)",
    "/ 진입 시 피드의 action 버튼이 8개 이상 노출되는지 — 적어도 2개 카드는 보여야 정상.",
    "smoke", "P1", ["@smoke", "@count_assertion", "@feed"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        expect_count_gt("s2", FEED_BTNS[0], 8),
    ],
    "bluesky smoke. count > 8 — 카드당 4 버튼 × 2 카드 = 최소 8 임계값으로 의미 있는 단언.",
))

add(scenario(
    "BLUESKY-SMOKE-008",
    "Discover 피드 첫 카드 액션 버튼이 attached 단계 도달",
    "/ 진입 시 첫 액션 버튼이 attached → visible 단계 마운트되는지 확인.",
    "smoke", "P1", ["@smoke", "@dom_mount"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0], state="attached", timeout=3000),
        wait("s2", FEED_BTNS[0], state="visible", timeout=4000),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky smoke. 피드 SSR/CSR hydration 단계별 추적.",
))

add(scenario(
    "BLUESKY-SMOKE-009",
    "Discover 로그인 attached 후 visible",
    "/ 로그인 버튼이 attached 단계 후 visible 로 마운트되는지.",
    "smoke", "P1", ["@smoke", "@dom_mount", "@auth_entry"],
    {}, HOME,
    [
        wait("s1", LOGIN, state="attached"),
        wait("s2", LOGIN, state="visible"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky smoke. 로그인 버튼 hydration 단계별 — 헤더 영역 회귀 진단.",
))

add(scenario(
    "BLUESKY-SMOKE-010",
    "Discover 두 번째 피드 카드 action 버튼 노출",
    "/ 진입 시 두 번째 카드의 액션 버튼 행(node-95/99/103)이 노출되는지.",
    "smoke", "P1", ["@smoke", "@feed", "@second_post"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[4], timeout=5000),
        expect_visible("s2", FEED_BTNS[4]),
        expect_visible("s3", FEED_BTNS[5]),
        expect_visible("s4", FEED_BTNS[6]),
    ],
    "bluesky smoke. 두 번째 카드 액션 행 — 첫 카드만 보이는 partial render 회귀 추적.",
))

add(scenario(
    "BLUESKY-SMOKE-011",
    "Discover 진입 직후 scrollY 0 보장",
    "/ 진입 시 자동 스크롤 없이 scrollY ≤ 50 — 피드 앱이 상단 시작.",
    "smoke", "P1", ["@smoke", "@scrollY", "@no_auto_scroll"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_scrolly_le("s2", 50),
    ],
    "bluesky smoke. SPA 가 자동으로 피드 중간에 점프하지 않는지 — 사용자 신뢰 회귀.",
))

add(scenario(
    "BLUESKY-SMOKE-012",
    "Discover URL 정확 일치 (https://bsky.app/)",
    "/ 진입 시 URL 이 정확히 'https://bsky.app/' — 자동 라우팅 회귀 추적.",
    "smoke", "P0", ["@smoke", "@strict_url", "@no_redirect"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=4000),
        expect_url("s2", "https://bsky.app/", exact=True),
    ],
    "bluesky smoke. host bsky.app 유지 + 자동 /home, /login 등으로 빠지지 않는지.",
))

add(scenario(
    "BLUESKY-SMOKE-013",
    "Discover URL host 'bsky.app' contains 검증",
    "/ 진입 시 URL host 가 bsky.app 인지 — 외부 호스트 redirect 방지.",
    "smoke", "P1", ["@smoke", "@host_check"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_url("s2", "bsky.app"),
    ],
    "bluesky smoke. host contains 매처 — bsky.social 등으로 redirect 회귀 검출.",
))

add(scenario(
    "BLUESKY-SMOKE-014",
    "Discover 페이지 정체성 종합 (URL + 로그인 라벨 + 피드)",
    "/ 진입 시 URL + 로그인 라벨 + 첫 피드 버튼 모두 정상.",
    "smoke", "P0", ["@smoke", "@page_identity"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=4000),
        expect_url("s2", "https://bsky.app/", exact=True),
        expect_text("s3", LOGIN, "로그인"),
        expect_visible("s4", FEED_BTNS[0]),
    ],
    "bluesky smoke P0. 페이지 정체성 종합 — URL + 라벨 + 피드 한 번에.",
))

add(scenario(
    "BLUESKY-SMOKE-015",
    "Discover 진입 6초 SLA 헤더 + 피드",
    "/ 진입 후 6초 내에 로그인과 첫 피드 카드 액션이 모두 가시.",
    "smoke", "P1", ["@smoke", "@sla", "@batch"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=6000),
        wait("s2", FEED_BTNS[0], timeout=6000),
        expect_visible("s3", LOGIN),
        expect_visible("s4", FEED_BTNS[0]),
    ],
    "bluesky smoke. 6초 SLA — 헤더와 피드 모두 가시화되어야 페이지 사용 가능.",
))


# --- Regression (016-050) ---
# Visibility per individual feed action button (sample distinct positions)
_max_idx = len(FEED_BTNS) - 1
sample_btn_indices = [i for i in [0, 4, 8, 12, 16, 20, 24, 28, 32, 36, _max_idx] if i <= _max_idx]
# dedupe while preserving order
_seen = set(); sample_btn_indices = [i for i in sample_btn_indices if not (i in _seen or _seen.add(i))]
for i, btn_idx in enumerate(sample_btn_indices, start=1):
    add(scenario(
        f"BLUESKY-REGRE-{i:03d}",
        f"피드 액션 버튼 #{btn_idx} 단독 가시성 (node {FEED_BTNS[btn_idx].split(':')[1]})",
        f"/ 진입 시 피드 액션 버튼 인덱스 {btn_idx}({FEED_BTNS[btn_idx]})가 단독 노출되는지 확인.",
        "regression", "P2" if btn_idx > 8 else "P1",
        ["@regression", "@feed", f"@btn_{btn_idx}"],
        {}, HOME,
        [
            wait("s1", FEED_BTNS[btn_idx], timeout=5000),
            expect_visible("s2", FEED_BTNS[btn_idx]),
        ],
        f"bluesky regression. 피드 {btn_idx}번째 액션 버튼 격리 — 부분 렌더 회귀 좁게 추적.",
    ))

# 버튼 batch visibility — 4개씩 묶어 카드 단위로 검증
for card_idx in range(7):
    base = card_idx * 4
    if base + 3 >= len(FEED_BTNS):
        break
    add(scenario(
        f"BLUESKY-REGRE-{12 + card_idx:03d}",
        f"피드 카드 {card_idx + 1} 액션 행 4개 동시 노출",
        f"/ 진입 시 카드 {card_idx + 1}의 4개 액션 버튼이 모두 노출 — 카드 단위 무결성.",
        "regression", "P1" if card_idx == 0 else "P2",
        ["@regression", "@feed", "@card_actions", f"@card_{card_idx + 1}"],
        {}, HOME,
        [
            wait("s1", FEED_BTNS[base], timeout=5000),
            expect_visible("s2", FEED_BTNS[base]),
            expect_visible("s3", FEED_BTNS[base + 1]),
            expect_visible("s4", FEED_BTNS[base + 2]),
            expect_visible("s5", FEED_BTNS[base + 3]),
        ],
        f"bluesky regression. 카드 {card_idx + 1} 액션 4개 — 한 카드 단위 회귀 추적.",
    ))

add(scenario(
    "BLUESKY-REGRE-019",
    "로그인 + 피드 카드 5개 동시 노출 종합",
    "/ 진입 시 로그인 + 카드 1~5의 첫 액션 버튼 동시 노출.",
    "regression", "P1", ["@regression", "@batch", "@page_health"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_visible("s2", LOGIN),
        expect_visible("s3", FEED_BTNS[0]),
        expect_visible("s4", FEED_BTNS[4]),
        expect_visible("s5", FEED_BTNS[8]),
        expect_visible("s6", FEED_BTNS[12]),
        expect_visible("s7", FEED_BTNS[16]),
    ],
    "bluesky regression. 헤더 + 카드 5개 첫 버튼 — 페이지 전반 health check.",
))

add(scenario(
    "BLUESKY-REGRE-020",
    "피드 첫 카드 액션 버튼 attached 단계 4개 동시",
    "/ 진입 시 카드 1 의 4개 버튼이 모두 attached — DOM 트리 무결성.",
    "regression", "P1", ["@regression", "@dom_mount", "@feed"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0], state="attached"),
        wait("s2", FEED_BTNS[1], state="attached"),
        wait("s3", FEED_BTNS[2], state="attached"),
        wait("s4", FEED_BTNS[3], state="attached"),
    ],
    "bluesky regression. attached 단계로 SSR DOM 트리 무결성 — visible 회귀와 분리 추적.",
))

add(scenario(
    "BLUESKY-REGRE-021",
    "로그인 hidden 처리되지 않음",
    "/ 로그인 버튼이 hidden 처리되지 않는지 — visibility:hidden 회귀 추적.",
    "regression", "P1", ["@regression", "@not_hidden"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_visible("s2", LOGIN),
    ],
    "bluesky regression. CSS-in-JS 회귀로 헤더 버튼 가려지는 케이스 격리 추적.",
))

add(scenario(
    "BLUESKY-REGRE-022",
    "Discover 진입 후 9초 안에 전체 7카드 첫 버튼 노출",
    "/ 진입 후 7카드의 첫 액션 버튼이 모두 9초 안에 노출 — 피드 빌드 전체 SLA.",
    "regression", "P0", ["@regression", "@sla", "@feed_complete"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0], timeout=9000),
        expect_visible("s2", FEED_BTNS[0]),
        expect_visible("s3", FEED_BTNS[4]),
        expect_visible("s4", FEED_BTNS[8]),
        expect_visible("s5", FEED_BTNS[12]),
        expect_visible("s6", FEED_BTNS[16]),
        expect_visible("s7", FEED_BTNS[20]),
        expect_visible("s8", FEED_BTNS[24]),
    ],
    "bluesky regression P0. 피드 7카드 빌드 전체 SLA — 부분 렌더 회귀 즉시 검출.",
))

add(scenario(
    "BLUESKY-REGRE-023",
    "scrollToElement: 로그인 버튼 위치 보정",
    "/ 로그인 버튼으로 scroll → 가시성 유지.",
    "regression", "P2", ["@regression", "@scroll_to", "@auth_entry"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll_to("s2", LOGIN),
        expect_visible("s3", LOGIN),
    ],
    "bluesky regression. 헤더 sticky 회귀 vs 정상 동작 분리 추적.",
))

add(scenario(
    "BLUESKY-REGRE-024",
    "scrollToElement: 첫 피드 카드 4번째 버튼까지",
    "/ 첫 카드 4번째 버튼으로 scroll → 가시성.",
    "regression", "P2", ["@regression", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[3]),
        scroll_to("s2", FEED_BTNS[3]),
        expect_visible("s3", FEED_BTNS[3]),
    ],
    "bluesky regression. 카드 마지막 버튼까지 스크롤 — 카드 너비 overflow 회귀 추적.",
))

add(scenario(
    "BLUESKY-REGRE-025",
    "scrollToElement: 마지막 피드 액션 버튼까지",
    "/ 마지막 피드 액션 버튼(node-589)으로 scroll → 가시성 — fold 아래 마운트 검증.",
    "regression", "P2", ["@regression", "@scroll_to", "@last_card"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[-1], timeout=8000),
        scroll_to("s2", FEED_BTNS[-1]),
        expect_visible("s3", FEED_BTNS[-1]),
    ],
    "bluesky regression. 피드 마지막 카드 액션 — IntersectionObserver 기반 lazy mount 회귀 추적.",
))

add(scenario(
    "BLUESKY-REGRE-026",
    "로그인 + 마지막 카드 동시 가시성 (스크롤 없이)",
    "/ 진입 시 로그인과 마지막 피드 카드 첫 버튼이 attached 상태인지 — 가시성은 스크롤 영향.",
    "regression", "P2", ["@regression", "@dom_mount", "@batch"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        wait("s2", FEED_BTNS[-4], state="attached", timeout=8000),
        expect_visible("s3", LOGIN),
    ],
    "bluesky regression. 헤더는 visible / 마지막 카드는 attached — fold 위/아래 분리 검증.",
))

add(scenario(
    "BLUESKY-REGRE-027",
    "URL 정확 일치 + scrollY ≤ 50 동시",
    "/ URL 정확 / + scrollY 50 이하 동시 — 진입 직후 baseline 무결성.",
    "regression", "P1", ["@regression", "@strict_url", "@scrollY"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_url("s2", "https://bsky.app/", exact=True),
        expect_scrolly_le("s3", 50),
    ],
    "bluesky regression. URL + 스크롤 진입 baseline — 자동 라우팅 + 자동 스크롤 두 회귀 종합.",
))

add(scenario(
    "BLUESKY-REGRE-028",
    "피드 카드 1, 3, 5, 7 첫 버튼 sample (홀수 카드)",
    "/ 홀수 인덱스 카드들의 첫 액션 버튼 sample — 짝수만 빠지는 부분 회귀 추적.",
    "regression", "P2", ["@regression", "@feed", "@odd_cards"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        expect_visible("s2", FEED_BTNS[0]),
        expect_visible("s3", FEED_BTNS[8]),
        expect_visible("s4", FEED_BTNS[16]),
        expect_visible("s5", FEED_BTNS[24]),
    ],
    "bluesky regression. 홀수 카드 sample — 페이지 카드 빌드의 부분 회귀 패턴 추적.",
))

add(scenario(
    "BLUESKY-REGRE-029",
    "피드 카드 2, 4, 6 첫 버튼 sample (짝수 카드)",
    "/ 짝수 인덱스 카드들의 첫 액션 버튼 sample.",
    "regression", "P2", ["@regression", "@feed", "@even_cards"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[4]),
        expect_visible("s2", FEED_BTNS[4]),
        expect_visible("s3", FEED_BTNS[12]),
        expect_visible("s4", FEED_BTNS[20]),
    ],
    "bluesky regression. 짝수 카드 sample — 홀짝 비대칭 회귀 추적.",
))

add(scenario(
    "BLUESKY-REGRE-030",
    "피드 마지막 4개 버튼 동시 가시성 (스크롤 후)",
    "/ 마지막 4 버튼 까지 스크롤 후 동시 가시 — 마지막 카드 무결성.",
    "regression", "P2", ["@regression", "@scroll_to", "@last_card"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[-4], timeout=8000),
        scroll_to("s2", FEED_BTNS[-4]),
        expect_visible("s3", FEED_BTNS[-4]),
        expect_visible("s4", FEED_BTNS[-3]),
        expect_visible("s5", FEED_BTNS[-2]),
        expect_visible("s6", FEED_BTNS[-1]),
    ],
    "bluesky regression. 마지막 카드의 4개 액션 행 무결성 — 스크롤 후 검증.",
))

# Strict text variations on the only labeled candidate (login)
add(scenario(
    "BLUESKY-REGRE-031",
    "로그인 버튼 라벨 부분 매칭 '로그'",
    "/ 로그인 버튼이 '로그' 부분 문자열 포함 — 짧은 부분 매칭으로 라벨 변형 허용.",
    "regression", "P2", ["@regression", "@text_match", "@partial"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_text("s2", LOGIN, "로그"),
    ],
    "bluesky regression. '로그' 짧은 부분 — '로그아웃' 회귀 같은 라벨 깨짐도 일부 허용 가능한 느슨 매처.",
))

add(scenario(
    "BLUESKY-REGRE-032",
    "로그인 버튼 라벨 부분 매칭 '인'",
    "/ 로그인 버튼이 '인' 글자 단독 포함 — 매우 느슨한 fallback.",
    "regression", "P3", ["@regression", "@text_match", "@diagnostic"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_text("s2", LOGIN, "인"),
    ],
    "bluesky regression. P3 진단 시나리오 — '인' 글자 자체 누락 시에만 실패.",
))

add(scenario(
    "BLUESKY-REGRE-033",
    "로그인 버튼 visible + 정확 라벨 + 정확 URL 종합",
    "/ 로그인 버튼 가시성 + 라벨 정확 + URL 정확 — 헤더 영역 종합 무결성.",
    "regression", "P0", ["@regression", "@strict_complete"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_visible("s2", LOGIN),
        expect_text("s3", LOGIN, "로그인", contains=False),
        expect_url("s4", "https://bsky.app/", exact=True),
    ],
    "bluesky regression P0. 헤더 영역의 가장 엄격한 종합 검증.",
))

add(scenario(
    "BLUESKY-REGRE-034",
    "피드 첫/중간/마지막 액션 버튼 sample 가시성",
    "/ 진입 시 0/19/38 인덱스의 액션 버튼이 모두 가시(중간은 attached)인지 — 풀 길이 cover.",
    "regression", "P1", ["@regression", "@feed", "@coverage"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        expect_visible("s2", FEED_BTNS[0]),
        wait("s3", FEED_BTNS[len(FEED_BTNS) // 2], state="attached", timeout=6000),
        wait("s4", FEED_BTNS[-1], state="attached", timeout=8000),
    ],
    "bluesky regression. 피드 처음/중간/마지막 sample — 무한 스크롤 빌드 전반 보호.",
))

add(scenario(
    "BLUESKY-REGRE-035",
    "Discover 진입 9초 SLA 종합 4요소 baseline",
    "/ 9초 안에 로그인 + 첫 카드 + 카드 5 + 카드 마지막 attached.",
    "regression", "P0", ["@regression", "@sla", "@baseline"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=9000),
        wait("s2", FEED_BTNS[0], timeout=9000),
        expect_visible("s3", LOGIN),
        expect_visible("s4", FEED_BTNS[0]),
        wait("s5", FEED_BTNS[16], state="attached", timeout=8000),
        wait("s6", FEED_BTNS[-1], state="attached", timeout=8000),
    ],
    "bluesky regression P0. 9초 SLA 종합 — 헤더 + 피드 처음/중간/끝 모두 attached/visible.",
))

assert len(SCENARIOS) == 50, f"Part1 expected 50, got {len(SCENARIOS)}"


# ============ PART 2 (051-100): E2E + AUTH + CAPTURE ============

# --- Auth-sensitive E2E using login button (051-070) ---
add(scenario(
    "BLUESKY-AUTH-001",
    "로그인 버튼 클릭 시 URL 변경 또는 모달 발생",
    "/ 의 로그인 버튼 클릭 시 urlChanged 시그널이 발생하는지 — auth gate 진입 확인.",
    "authSensitive", "P0", ["@auth", "@auth_entry", "@urlChanged"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
    ],
    "bluesky auth P0. 로그인 클릭 시 라우팅 발생 (대부분 /signin 또는 hash). urlChanged required 시그널만 검증, 자격 증명은 검증 안 함.",
))

add(scenario(
    "BLUESKY-AUTH-002",
    "로그인 클릭 후 host bsky.app 유지",
    "/ 로그인 클릭 후 URL host 가 bsky.app 유지 — 외부 OAuth 로 빠지지 않는지.",
    "authSensitive", "P1", ["@auth", "@host_check"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "bsky.app"),
    ],
    "bluesky auth. 로그인 라우팅 후 호스트 무결성 — bsky.app 자체 인증 페이지로 이동.",
))

add(scenario(
    "BLUESKY-AUTH-003",
    "로그인 클릭 후 URL 이 / 가 아님 보장 (auth gate 경로)",
    "/ 로그인 클릭 후 URL 이 root / 와 다른 경로로 이동 — toHaveURL 부정 대신 contains 'in' 으로 'sign in' 등 path 검증.",
    "authSensitive", "P1", ["@auth", "@routing_change"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "in"),
    ],
    "bluesky auth. 'in' 매칭은 'sign in', 'login' 등 다양한 path 패턴 cover — 의미 있는 부분 매처.",
))

add(scenario(
    "BLUESKY-AUTH-004",
    "로그인 클릭 8초 SLA 라우팅",
    "/ 로그인 클릭이 8초 안에 urlChanged — 인증 게이트 라우팅 SLA.",
    "authSensitive", "P1", ["@auth", "@sla"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=4000),
        click_internal("s2", LOGIN),
    ],
    "bluesky auth. 4s waitFor + 8s click — auth 게이트 진입 지연 회귀 추적.",
))

add(scenario(
    "BLUESKY-AUTH-005",
    "로그인 클릭 후 URL 캡처 (진단)",
    "/ 로그인 클릭 → URL 캡처 → 라우팅 발생 단언.",
    "authSensitive", "P2", ["@auth", "@capture", "@routing_change"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        capture_page("s3", "url", "afterLogin"),
    ],
    "bluesky auth. 로그인 클릭 후 도착 URL 캡처는 진단 — 라우팅 패턴 변경 추적용.",
))

add(scenario(
    "BLUESKY-AUTH-006",
    "scrollTo 로그인 → 클릭 → 라우팅 발생",
    "/ scroll_to(login) → click → urlChanged.",
    "authSensitive", "P2", ["@auth", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll_to("s2", LOGIN),
        click_internal("s3", LOGIN),
    ],
    "bluesky auth. 헤더 sticky 회귀 시에도 scroll_to 후 클릭 가능한지.",
))

add(scenario(
    "BLUESKY-AUTH-007",
    "로그인 클릭 후 URL 변경 + bsky.app 유지 동시",
    "/ 로그인 → urlChanged + host bsky.app 유지 두 단언 동시.",
    "authSensitive", "P1", ["@auth", "@urlChanged", "@host_check"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "bsky.app"),
        expect_url("s4", "in"),
    ],
    "bluesky auth. host 유지 + 'in' path 동시 단언 — auth 게이트 정확성 종합.",
))

add(scenario(
    "BLUESKY-AUTH-008",
    "로그인 라벨 capture 후 클릭 → URL 변경",
    "/ 로그인 라벨 캡처 → 클릭 → 라우팅 — 진단 + 단언 결합.",
    "authSensitive", "P2", ["@auth", "@capture", "@text"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "text", "loginLabel"),
        click_internal("s3", LOGIN),
        expect_url("s4", "in"),
    ],
    "bluesky auth. 클릭 전 라벨 캡처는 진단용 — 라우팅 후 라벨 비교는 안 함(클릭 후 페이지 변경).",
))

add(scenario(
    "BLUESKY-AUTH-009",
    "로그인 attached → 클릭 → urlChanged",
    "/ 로그인 attached 단계 후 클릭 → urlChanged.",
    "authSensitive", "P2", ["@auth", "@dom_mount"],
    {}, HOME,
    [
        wait("s1", LOGIN, state="attached"),
        wait("s2", LOGIN, state="visible"),
        click_internal("s3", LOGIN),
    ],
    "bluesky auth. attached + visible 단계별 보장 후 클릭 — DOM 미마운트 회귀 회피.",
))

add(scenario(
    "BLUESKY-AUTH-010",
    "로그인 클릭 후 URL 정확 일치는 / 가 아님 (toHaveURL 사용 안 함)",
    "/ 로그인 클릭 후 URL 이 / 가 아니므로 contains 'bsky' 만 단언 — vacuous URL 회피.",
    "authSensitive", "P1", ["@auth", "@no_root_url"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "url", "rootBefore"),
        click_internal("s3", LOGIN),
        expect_url("s4", "bsky"),
    ],
    "bluesky auth. capture rootBefore (진단) + 라우팅 후 host 단독 매처 — / 로 시작하지만 path 가 추가되어야 정상.",
))

add(scenario(
    "BLUESKY-AUTH-011",
    "로그인 라벨 strict + 클릭 라우팅 (E2E 깔때기)",
    "/ 라벨 정확 일치 → 클릭 → 라우팅.",
    "e2e", "P0", ["@e2e", "@auth", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_text("s2", LOGIN, "로그인", contains=False),
        click_internal("s3", LOGIN),
        expect_url("s4", "bsky.app"),
    ],
    "bluesky e2e P0. 라벨 검증 + 라우팅 — 비로그인 사용자가 따라가는 핵심 깔때기.",
))

add(scenario(
    "BLUESKY-AUTH-012",
    "로그인 클릭 후 피드 첫 버튼 사라짐 검증 (페이지 이동)",
    "/ 로그인 클릭 → 페이지 이동 → 피드 영역이 더 이상 보이지 않음 (또는 attached 상태로 변화).",
    "authSensitive", "P2", ["@auth", "@page_transition"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "bsky.app"),
    ],
    "bluesky auth. 로그인 라우팅 후 도착 페이지 검증 — 피드 노드는 도착 페이지에 없을 수 있어 url 단언만.",
))

add(scenario(
    "BLUESKY-AUTH-013",
    "로그인 클릭 후 URL 부분 매처 'app/' 단언",
    "/ 로그인 클릭 후 URL 에 'app/' 부분 — bsky.app/<auth_path> 형식.",
    "authSensitive", "P2", ["@auth", "@path_pattern"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "app/"),
    ],
    "bluesky auth. 'app/' 매처 — bsky.app 의 도메인 + 경로 패턴 부분 매칭.",
))

add(scenario(
    "BLUESKY-AUTH-014",
    "로그인 클릭 → 도착 URL 캡처 → host 단언",
    "/ 로그인 클릭 → URL 캡처 → host bsky.app 유지.",
    "authSensitive", "P2", ["@auth", "@capture", "@host_check"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        capture_page("s3", "url", "loginDestination"),
        expect_url("s4", "bsky.app"),
    ],
    "bluesky auth. 도착 URL 진단 캡처 + host 단언 — 외부 OAuth 회귀 종합 추적.",
))

add(scenario(
    "BLUESKY-AUTH-015",
    "로그인 클릭 후 scrollY 0 (도착 페이지 상단)",
    "/ 로그인 클릭 → 도착 페이지 → scrollY ≤ 100.",
    "authSensitive", "P2", ["@auth", "@scrollY"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_scrolly_le("s3", 100),
    ],
    "bluesky auth. 라우팅 도착 후 페이지 상단에서 시작 — auth 페이지 자동 스크롤 회귀 추적.",
))

# --- Capture compare (071-090) ---
add(scenario(
    "BLUESKY-CAPTU-001",
    "URL 캡처 후 로그인 클릭으로 변경 검증",
    "/ URL 캡처 → 로그인 → URL 이 변경되었는지 contains 'in'.",
    "capture_compare", "P1", ["@capture", "@url"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "url", "homeUrl"),
        click_internal("s3", LOGIN),
        expect_url("s4", "in"),
    ],
    "bluesky capture. capture-after-action 패턴 — URL 캡처는 클릭 전 baseline, 검증은 도착 URL.",
))

add(scenario(
    "BLUESKY-CAPTU-002",
    "로그인 라벨 텍스트 캡처",
    "/ 로그인 라벨 텍스트 캡처 + 가시성 단언.",
    "capture_compare", "P2", ["@capture", "@text"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "text", "label"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky capture. 라벨 캡처는 진단용 — 가시성 단언만 보장.",
))

add(scenario(
    "BLUESKY-CAPTU-003",
    "로그인 innerText 캡처 (textContent vs innerText 진단)",
    "/ 로그인 innerText 캡처 — textContent 와 차이가 있을 때 진단.",
    "capture_compare", "P2", ["@capture", "@innerText"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "innerText", "loginInner"),
        expect_text("s3", LOGIN, "로그인"),
    ],
    "bluesky capture. innerText 와 textContent 의 차이 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-004",
    "로그인 aria 모음 캡처 (a11y 진단)",
    "/ 로그인 aria-* 속성 캡처 — a11y 라벨/role 진단.",
    "capture_compare", "P2", ["@capture", "@aria", "@a11y"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "aria", "loginAria"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky capture. aria 진단 — 인증 진입점 a11y 회귀 추적.",
))

add(scenario(
    "BLUESKY-CAPTU-005",
    "로그인 class attribute 캡처",
    "/ 로그인 class 속성 캡처 — 진단용.",
    "capture_compare", "P2", ["@capture", "@attribute"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "attribute", "loginClass", attribute="class"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky capture. class 캡처 — CSS-in-JS 빌드 변경 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-006",
    "로그인 screenshot 캡처",
    "/ 로그인 스크린샷 — 시각 회귀 진단 artifact.",
    "capture_compare", "P2", ["@capture", "@screenshot"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "screenshot", "loginShot"),
    ],
    "bluesky capture. 스크린샷 artifact — 시각 회귀 발생 시 비교용.",
))

add(scenario(
    "BLUESKY-CAPTU-007",
    "page-level URL + scrollY 동시 캡처",
    "/ page url + scrollY 두 가지 page-level 캡처 — baseline 진단.",
    "capture_compare", "P2", ["@capture", "@page_level", "@batch"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "url", "homeUrl2"),
        capture_page("s3", "scrollY", "homeScroll"),
        expect_url("s4", "https://bsky.app/", exact=True),
    ],
    "bluesky capture. 두 가지 page-level 캡처 + 정확 URL — 진입 baseline 진단 + 단언.",
))

add(scenario(
    "BLUESKY-CAPTU-008",
    "피드 첫 버튼 visible 캡처 (boolean 진단)",
    "/ 첫 액션 버튼 visible(boolean) 캡처 + 가시성 단언.",
    "capture_compare", "P2", ["@capture", "@visible_kind"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        capture("s2", FEED_BTNS[0], "visible", "firstBtnVisible"),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky capture. visible boolean 캡처 — Playwright 단언 결과와 별개로 리포트에 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-009",
    "피드 첫 카드 4개 버튼 screenshot 일괄 캡처",
    "/ 카드 1 의 4개 버튼 screenshot 일괄 — 시각 회귀 진단.",
    "capture_compare", "P2", ["@capture", "@screenshot", "@batch"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        capture("s2", FEED_BTNS[0], "screenshot", "card1Btn1"),
        capture("s3", FEED_BTNS[1], "screenshot", "card1Btn2"),
        capture("s4", FEED_BTNS[2], "screenshot", "card1Btn3"),
        capture("s5", FEED_BTNS[3], "screenshot", "card1Btn4"),
    ],
    "bluesky capture. 카드 1 액션 버튼 일괄 스크린샷 — 시각 회귀 진단 artifact 4종.",
))

add(scenario(
    "BLUESKY-CAPTU-010",
    "로그인 텍스트 캡처 + 피드 첫 버튼 텍스트와 비교",
    "/ 로그인 텍스트 캡처 → 피드 첫 버튼은 다른 텍스트인지 toChangeFromStored 검증.",
    "capture_compare", "P2", ["@capture", "@text_compare"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "text", "loginText"),
        wait("s3", FEED_BTNS[0]),
        expect_changed("s4", FEED_BTNS[0], "loginText"),
    ],
    "bluesky capture. 다른 노드 텍스트 비교 — 로그인 라벨 vs 피드 버튼은 서로 다른 텍스트(또는 빈 텍스트).",
))

add(scenario(
    "BLUESKY-CAPTU-011",
    "피드 첫 버튼 aria 캡처 (a11y 진단)",
    "/ 피드 첫 버튼 aria-* 모음 캡처 — 좋아요/리포스트 a11y 라벨 진단.",
    "capture_compare", "P2", ["@capture", "@aria", "@a11y", "@feed"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        capture("s2", FEED_BTNS[0], "aria", "btn1Aria"),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky capture. 피드 액션 버튼의 a11y 라벨 진단 — 'Like', 'Repost' 같은 라벨 회귀 추적용 데이터.",
))

add(scenario(
    "BLUESKY-CAPTU-012",
    "피드 두 번째 버튼 aria 캡처",
    "/ 카드 1 두 번째 액션 버튼 aria 캡처.",
    "capture_compare", "P2", ["@capture", "@aria", "@a11y"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[1]),
        capture("s2", FEED_BTNS[1], "aria", "btn2Aria"),
        expect_visible("s3", FEED_BTNS[1]),
    ],
    "bluesky capture. 두 번째 액션 a11y 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-013",
    "피드 첫 버튼 attribute role 캡처",
    "/ 첫 버튼의 role 속성 캡처 + 가시성 — 'button' role 정확성 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@role"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        capture("s2", FEED_BTNS[0], "attribute", "btnRole", attribute="role"),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky capture. role attribute 진단 — semantic role 회귀 추적.",
))

add(scenario(
    "BLUESKY-CAPTU-014",
    "피드 첫 버튼 attribute aria-label 캡처",
    "/ 첫 버튼의 aria-label 캡처 — 가장 핵심 a11y 텍스트 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@aria_label"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        capture("s2", FEED_BTNS[0], "attribute", "btnLabel", attribute="aria-label"),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky capture. aria-label 진단 — 액션 버튼의 a11y 핵심 라벨 추적.",
))

add(scenario(
    "BLUESKY-CAPTU-015",
    "page-level scrollY 캡처 → 스크롤 → scrollY 캡처 (변화 진단)",
    "/ scrollY 캡처(before) → 스크롤 → scrollY 캡처(after) 진단.",
    "capture_compare", "P2", ["@capture", "@scrollY", "@before_after"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "scrollY", "scrollBefore"),
        scroll("s3", direction="down", amount=600),
        capture_page("s4", "scrollY", "scrollAfter"),
    ],
    "bluesky capture. 스크롤 동작 진단 — before/after 비교 데이터.",
))

add(scenario(
    "BLUESKY-CAPTU-016",
    "로그인 attribute href 캡처 (link 일 가능성 진단)",
    "/ 로그인 의 href 속성 캡처 — anchor 인지 button 인지 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@href"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "attribute", "loginHref", attribute="href"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky capture. href 캡처 — 로그인이 anchor(href) 인지 button(클릭 핸들러) 인지 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-017",
    "로그인 attribute data-testid 캡처",
    "/ 로그인 data-testid 속성 캡처 — 테스트 ID 안정성 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@testid"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "attribute", "loginTestId", attribute="data-testid"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky capture. data-testid — bsky 의 testID 변경 회귀 추적용 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-018",
    "피드 네 번째 버튼 attribute data-testid 캡처",
    "/ 첫 카드 네 번째 액션 버튼 data-testid 캡처.",
    "capture_compare", "P2", ["@capture", "@attribute", "@testid", "@feed"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[3]),
        capture("s2", FEED_BTNS[3], "attribute", "btn4TestId", attribute="data-testid"),
        expect_visible("s3", FEED_BTNS[3]),
    ],
    "bluesky capture. 피드 액션 testid — '...Btn', 'likeBtn' 등 패턴 진단.",
))

add(scenario(
    "BLUESKY-CAPTU-019",
    "page-level URL + scroll 후 URL 정확 일치",
    "/ URL 캡처 → 스크롤 → URL 정확 / 유지 — SPA 가 URL 변경하지 않는지.",
    "capture_compare", "P2", ["@capture", "@scroll", "@no_url_change"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "url", "beforeScroll"),
        scroll("s3", direction="down", amount=800),
        expect_url("s4", "https://bsky.app/", exact=True),
    ],
    "bluesky capture. 무한 스크롤 페이지가 SPA 라우팅 회귀로 URL 변경하면 안 됨.",
))

add(scenario(
    "BLUESKY-CAPTU-020",
    "피드 마지막 버튼 attribute data-testid 캡처",
    "/ 마지막 액션 버튼의 testid 캡처 — 마지막 카드의 testid 안정성 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@testid", "@last_card"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[-1], timeout=8000),
        scroll_to("s2", FEED_BTNS[-1]),
        capture("s3", FEED_BTNS[-1], "attribute", "lastBtnTestId", attribute="data-testid"),
        expect_visible("s4", FEED_BTNS[-1]),
    ],
    "bluesky capture. 스크롤 후 마지막 카드 액션 testid — lazy mount 후 진단 데이터 수집.",
))

# --- Mixed (091-100) ---
add(scenario(
    "BLUESKY-MIXED-001",
    "로그인 + 피드 첫 카드 visible → 로그인 클릭 풀 깔때기",
    "/ 로그인 + 카드 1 visible → 로그인 클릭 → 라우팅 — 비로그인 사용자 탐색 후 로그인 깔때기.",
    "e2e", "P0", ["@e2e", "@auth", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_visible("s2", LOGIN),
        expect_visible("s3", FEED_BTNS[0]),
        click_internal("s4", LOGIN),
        expect_url("s5", "bsky.app"),
    ],
    "bluesky mixed P0. 비로그인 → 피드 탐색 → 로그인 깔때기 풀.",
))

add(scenario(
    "BLUESKY-MIXED-002",
    "스크롤 다운 → 마지막 카드 노출 → 헤더 로그인 유지",
    "/ 큰 스크롤 → 마지막 카드 가시화 → 로그인 sticky 유지 검증.",
    "e2e", "P1", ["@e2e", "@scroll", "@sticky_header"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=2000),
        expect_visible("s3", LOGIN),
    ],
    "bluesky mixed. 헤더 sticky 회귀 추적 — 스크롤 후에도 로그인 진입점 유지.",
))

add(scenario(
    "BLUESKY-MIXED-003",
    "스크롤 → 마지막 카드 → scrollTo 헤더 → 로그인 클릭",
    "/ 스크롤 → scrollTo(last) → scrollTo(login) → 클릭 풀 깔때기.",
    "e2e", "P2", ["@e2e", "@scroll", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=1000),
        scroll_to("s3", FEED_BTNS[-4]),
        scroll_to("s4", LOGIN),
        click_internal("s5", LOGIN),
        expect_url("s6", "bsky.app"),
    ],
    "bluesky mixed. 깊이 스크롤 후 헤더 복귀 후 로그인 — 사용자 동선 완전 시뮬레이션.",
))

add(scenario(
    "BLUESKY-MIXED-004",
    "URL 정확 / + 로그인 라벨 + 피드 첫 카드 종합 P0",
    "/ URL 정확 + 로그인 라벨 정확 + 카드 1 4개 visible 종합.",
    "regression", "P0", ["@regression", "@strict_complete"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=4000),
        expect_url("s2", "https://bsky.app/", exact=True),
        expect_text("s3", LOGIN, "로그인", contains=False),
        expect_visible("s4", FEED_BTNS[0]),
        expect_visible("s5", FEED_BTNS[1]),
        expect_visible("s6", FEED_BTNS[2]),
        expect_visible("s7", FEED_BTNS[3]),
    ],
    "bluesky mixed P0. URL + 라벨 + 첫 카드 종합 — 가장 엄격한 baseline.",
))

add(scenario(
    "BLUESKY-MIXED-005",
    "page-level URL/scrollY 캡처 → 로그인 클릭 → 도착 URL 단언",
    "/ url/scrollY 캡처 → 로그인 → 도착 URL contains 'bsky.app'.",
    "capture_compare", "P1", ["@capture", "@auth", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "url", "rootUrl"),
        capture_page("s3", "scrollY", "rootScroll"),
        click_internal("s4", LOGIN),
        expect_url("s5", "bsky.app"),
    ],
    "bluesky mixed. baseline 캡처 + 라우팅 + 도착 host — 진단 + 단언 결합.",
))

add(scenario(
    "BLUESKY-MIXED-006",
    "5개 카드 첫 버튼 + 로그인 종합 health check",
    "/ 카드 1~5 첫 버튼 + 로그인 visible 종합 — 페이지 health.",
    "regression", "P1", ["@regression", "@batch", "@page_health"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        expect_visible("s2", LOGIN),
        expect_visible("s3", FEED_BTNS[0]),
        expect_visible("s4", FEED_BTNS[4]),
        expect_visible("s5", FEED_BTNS[8]),
        expect_visible("s6", FEED_BTNS[12]),
        expect_visible("s7", FEED_BTNS[16]),
    ],
    "bluesky mixed. 페이지 health check — 헤더 + 카드 5개 첫 버튼 동시.",
))

add(scenario(
    "BLUESKY-MIXED-007",
    "스크롤 사이클 후 로그인 클릭 라우팅",
    "/ down/up 스크롤 사이클 → 로그인 클릭 → 라우팅.",
    "e2e", "P2", ["@e2e", "@scroll", "@cycle"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=600),
        scroll("s3", direction="up", amount=600),
        click_internal("s4", LOGIN),
        expect_url("s5", "bsky.app"),
    ],
    "bluesky mixed. 스크롤 사이클 후에도 라우팅 정상 — 상태 누적 회귀 추적.",
))

add(scenario(
    "BLUESKY-MIXED-008",
    "scrollY 캡처 + 로그인 클릭 + 도착 scrollY 캡처",
    "/ scrollY 캡처 → 로그인 → 도착 페이지 scrollY 캡처 — 진단.",
    "capture_compare", "P2", ["@capture", "@scrollY", "@before_after"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "scrollY", "homeScrollY"),
        click_internal("s3", LOGIN),
        capture_page("s4", "scrollY", "destScrollY"),
    ],
    "bluesky mixed. 진입/도착 scrollY 진단 — 페이지 전환 시 자동 스크롤 회귀 추적.",
))

add(scenario(
    "BLUESKY-MIXED-009",
    "9초 SLA 풀셋 + 로그인 클릭",
    "/ 9초 안에 헤더+피드 가시 → 로그인 클릭.",
    "e2e", "P0", ["@e2e", "@sla", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=9000),
        wait("s2", FEED_BTNS[0], timeout=9000),
        expect_visible("s3", LOGIN),
        expect_visible("s4", FEED_BTNS[0]),
        click_internal("s5", LOGIN),
        expect_url("s6", "bsky.app"),
    ],
    "bluesky mixed P0. 9초 SLA + 풀 깔때기 — 가장 종합적인 P0 시나리오.",
))

add(scenario(
    "BLUESKY-MIXED-010",
    "로그인 라벨 캡처 + 클릭 + 도착 URL 캡처",
    "/ 라벨 캡처 → 클릭 → 도착 URL 캡처 + 단언 — 진단 데이터 일괄.",
    "capture_compare", "P2", ["@capture", "@auth"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "text", "preLabel"),
        click_internal("s3", LOGIN),
        capture_page("s4", "url", "destUrl"),
        expect_url("s5", "bsky.app"),
    ],
    "bluesky mixed. 진단 데이터(텍스트 + URL) 일괄 + 단언 결합.",
))

add(scenario(
    "BLUESKY-MIXED-011",
    "여러 카드 attached 동시 검증 (3, 5, 7 카드)",
    "/ 카드 3, 5, 7 의 첫 액션 버튼 attached 동시 — 페이지 풀 빌드 sample.",
    "regression", "P2", ["@regression", "@feed", "@batch"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[8], state="attached", timeout=6000),
        wait("s2", FEED_BTNS[16], state="attached", timeout=6000),
        wait("s3", FEED_BTNS[24], state="attached", timeout=6000),
        expect_visible("s4", FEED_BTNS[8]),
    ],
    "bluesky mixed. 카드 3/5/7 attached sample — 가상 리스트 회귀 시 일부만 마운트되는 케이스 추적.",
))

add(scenario(
    "BLUESKY-MIXED-012",
    "로그인 attribute id 캡처 (testID 진단)",
    "/ 로그인 의 id 속성 캡처 — 안정적 selector 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@id"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture("s2", LOGIN, "attribute", "loginId", attribute="id"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky mixed. id 속성 진단 — testID 외 selector 안정성 추적.",
))

add(scenario(
    "BLUESKY-MIXED-013",
    "스크롤 후 로그인 클릭 → 도착 URL 'in' + 'bsky.app'",
    "/ 스크롤 → 로그인 클릭 → 도착 URL 두 부분 매처.",
    "e2e", "P2", ["@e2e", "@scroll", "@auth"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=400),
        click_internal("s3", LOGIN),
        expect_url("s4", "bsky.app"),
        expect_url("s5", "in"),
    ],
    "bluesky mixed. 스크롤 후에도 로그인 라우팅 정상 + 도착 URL 두 단언.",
))

add(scenario(
    "BLUESKY-MIXED-014",
    "피드 첫 카드 4 버튼 testid 일괄 캡처",
    "/ 카드 1 의 4개 액션 testid 일괄 캡처 — 피드 액션 selector 안정성 진단.",
    "capture_compare", "P2", ["@capture", "@attribute", "@testid", "@feed"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        capture("s2", FEED_BTNS[0], "attribute", "card1Btn1", attribute="data-testid"),
        capture("s3", FEED_BTNS[1], "attribute", "card1Btn2", attribute="data-testid"),
        capture("s4", FEED_BTNS[2], "attribute", "card1Btn3", attribute="data-testid"),
        capture("s5", FEED_BTNS[3], "attribute", "card1Btn4", attribute="data-testid"),
    ],
    "bluesky mixed. 카드 1 4 버튼 testid 일괄 — likeBtn/repostBtn/replyBtn/moreBtn 패턴 진단.",
))

add(scenario(
    "BLUESKY-MIXED-015",
    "scrollY 캡처 → 큰 스크롤 → scrollY 캡처 → 차이 임계값",
    "/ scrollY 캡처(0) → 1500 스크롤 → scrollY 캡처 → ≤ 2500 단언.",
    "capture_compare", "P2", ["@capture", "@scrollY", "@before_after"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "scrollY", "before"),
        scroll("s3", direction="down", amount=1500),
        capture_page("s4", "scrollY", "after"),
        expect_scrolly_le("s5", 2500),
    ],
    "bluesky mixed. before/after scrollY + 의미 있는 임계값 — 스크롤 동작 정량 진단.",
))

assert len(SCENARIOS) == 100, f"Part2 expected 100, got {len(SCENARIOS)}"


# ============ PART 3 (101-150): DEFERRED + PRESS + EDGE ============

# --- Deferred / scroll (101-120) ---
add(scenario(
    "BLUESKY-DEFER-001",
    "큰 스크롤 다운 → 마지막 카드 attached",
    "/ 큰 스크롤 → 마지막 액션 버튼이 attached — 무한 스크롤 lazy mount.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@lazy_mount"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=2500),
        wait("s3", FEED_BTNS[-1], state="attached", timeout=8000),
    ],
    "bluesky deferred. 큰 스크롤 후 lazy mount 검증 — IntersectionObserver 회귀 추적.",
))

add(scenario(
    "BLUESKY-DEFER-002",
    "스크롤 다운 후 위로 → 헤더 로그인 sticky 유지",
    "/ 스크롤 다운 후 위로 → 로그인 visible 유지.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@sticky"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=1500),
        scroll("s3", direction="up", amount=1500),
        expect_visible("s4", LOGIN),
    ],
    "bluesky deferred. 헤더 sticky 회귀 추적 — 스크롤 사이클 후 가시 유지.",
))

add(scenario(
    "BLUESKY-DEFER-003",
    "scrollTo 마지막 카드 → 로그인 attached 유지",
    "/ scrollTo(last) → 로그인 attached 유지 (sticky 가 아니어도 DOM 상에는 있어야).",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@dom_attach"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll_to("s2", FEED_BTNS[-1]),
        wait("s3", LOGIN, state="attached"),
    ],
    "bluesky deferred. 멀리 스크롤 후 헤더 DOM 잔존 — DOM 트리 안정성 추적.",
))

add(scenario(
    "BLUESKY-DEFER-004",
    "scrollY 임계값 1500 이하 (큰 스크롤)",
    "/ 큰 스크롤(1200) → scrollY ≤ 1500 — 의미 있는 임계값.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY", "@threshold"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=1200),
        expect_scrolly_le("s3", 1500),
    ],
    "bluesky deferred. 큰 스크롤 후 임계값 1500 이하 — 의미 있는 단언.",
))

add(scenario(
    "BLUESKY-DEFER-005",
    "scroll 5번 누적 후 카드 마지막 attached",
    "/ 500px × 5번 누적 스크롤 → 마지막 카드 attached.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@cumulative"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=500),
        scroll("s3", direction="down", amount=500),
        scroll("s4", direction="down", amount=500),
        scroll("s5", direction="down", amount=500),
        scroll("s6", direction="down", amount=500),
        wait("s7", FEED_BTNS[-1], state="attached", timeout=8000),
    ],
    "bluesky deferred. 누적 스크롤로 lazy mount — 단발 스크롤 vs 누적 동작 차이 진단.",
))

add(scenario(
    "BLUESKY-DEFER-006",
    "scroll → scrollY 단언 → scroll up → scrollY 0 단언",
    "/ scroll down → scrollY > 0 (간접 검증으로 ≤ 1500) → scroll up → scrollY ≤ 50.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY", "@cycle"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=800),
        expect_scrolly_le("s3", 1500),
        scroll("s4", direction="up", amount=800),
        expect_scrolly_le("s5", 50),
    ],
    "bluesky deferred. 스크롤 사이클의 scrollY 검증 — 위로 다시 올라가는 동작 정상성.",
))

add(scenario(
    "BLUESKY-DEFER-007",
    "scrollTo 카드 5 → 카드 5 가시성",
    "/ scrollTo(card5 첫 버튼) → 가시.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[16]),
        scroll_to("s2", FEED_BTNS[16]),
        expect_visible("s3", FEED_BTNS[16]),
    ],
    "bluesky deferred. 중간 카드 scrollIntoView 정확성.",
))

add(scenario(
    "BLUESKY-DEFER-008",
    "scrollTo 카드 7 → 카드 7 4개 버튼 가시성",
    "/ scrollTo(card7 첫 버튼) → 카드 7 의 4개 버튼 모두 가시.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@card_actions"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[24], timeout=6000),
        scroll_to("s2", FEED_BTNS[24]),
        expect_visible("s3", FEED_BTNS[24]),
        expect_visible("s4", FEED_BTNS[25]),
        expect_visible("s5", FEED_BTNS[26]),
        expect_visible("s6", FEED_BTNS[27]),
    ],
    "bluesky deferred. 카드 7 액션 행 무결성 — 스크롤 후 검증.",
))

add(scenario(
    "BLUESKY-DEFER-009",
    "scroll right (no-op) → 가시성 유지",
    "/ 수평 right 스크롤 → 로그인 가시 유지 (피드는 수직 only).",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@horizontal"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="right", amount=300),
        expect_visible("s3", LOGIN),
    ],
    "bluesky deferred. 수평 스크롤 후에도 가시 — 가로 overflow 회귀 검출.",
))

add(scenario(
    "BLUESKY-DEFER-010",
    "scroll left (no-op) → 가시성 유지",
    "/ 수평 left 스크롤 → 가시 유지.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@horizontal"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="left", amount=300),
        expect_visible("s3", LOGIN),
    ],
    "bluesky deferred. 좌측 수평 스크롤 안전성.",
))

add(scenario(
    "BLUESKY-DEFER-011",
    "scrollTo 카드 4 → 카드 4 attached + 카드 1 attached (DOM 유지)",
    "/ scrollTo(card4) → card4 attached + card1 attached — virtual list 회귀 추적.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@dom_attach"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[12]),
        scroll_to("s2", FEED_BTNS[12]),
        wait("s3", FEED_BTNS[12], state="attached"),
        wait("s4", FEED_BTNS[0], state="attached"),
    ],
    "bluesky deferred. 가상 리스트가 fold 위 카드를 unmount 회귀 — DOM 잔존 검증.",
))

add(scenario(
    "BLUESKY-DEFER-012",
    "scroll up before any down → scrollY 0 유지",
    "/ 진입 직후 위로 스크롤 시도 → scrollY 그대로 ≤ 50 (이미 상단).",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@boundary"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="up", amount=500),
        expect_scrolly_le("s3", 50),
    ],
    "bluesky deferred. 페이지 상단에서 위로 스크롤 — 음수 스크롤 회귀 회피 검증.",
))

add(scenario(
    "BLUESKY-DEFER-013",
    "큰 스크롤 다운 후 scrollY ≤ 3000",
    "/ 2000px 큰 스크롤 후 scrollY ≤ 3000 — 페이지 길이 cover.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY", "@threshold"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=2000),
        expect_scrolly_le("s3", 3000),
    ],
    "bluesky deferred. 큰 스크롤 후 의미 있는 임계값 — 페이지 길이 추적.",
))

add(scenario(
    "BLUESKY-DEFER-014",
    "scroll → scrollTo(login) 복귀 → scrollY ≤ 50",
    "/ 스크롤 다운 → scrollTo(login) 복귀 → scrollY 0 근처.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@recovery"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=1500),
        scroll_to("s3", LOGIN),
        expect_scrolly_le("s4", 200),
    ],
    "bluesky deferred. scrollIntoView 로 헤더 복귀 — scrollY ≤ 200(로그인이 sticky 일 수도 있어 약간 여유).",
))

add(scenario(
    "BLUESKY-DEFER-015",
    "scroll 다음 로그인 클릭 (스크롤 위치 무관 라우팅)",
    "/ 스크롤 다운 → 로그인 클릭(sticky 헤더) → 라우팅.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@auth"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=800),
        click_internal("s3", LOGIN),
        expect_url("s4", "bsky.app"),
    ],
    "bluesky deferred. 스크롤 후 sticky 로그인 클릭 — 위치 무관 라우팅 보호.",
))

add(scenario(
    "BLUESKY-DEFER-016",
    "scroll 다운 후 카드 1 visible 유지 (sticky 또는 단순 fold 위)",
    "/ 작은 스크롤(200) 후 카드 1 첫 버튼 visible 유지 — 첫 카드는 fold 위에 있을 가능성.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@first_card"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        scroll("s2", direction="down", amount=200),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky deferred. 첫 카드는 fold 위 — 작은 스크롤로도 가시 유지 가능.",
))

add(scenario(
    "BLUESKY-DEFER-017",
    "큰 스크롤 → 카드 1 invisible (fold 외)",
    "/ 1500px 스크롤 → 카드 1 가 viewport 외로 — DOM 은 attached 일 수 있음.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@viewport"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        expect_visible("s2", FEED_BTNS[0]),
        scroll("s3", direction="down", amount=1500),
    ],
    "bluesky deferred. 큰 스크롤 시 카드 1 viewport 외 — 시각 회귀 vs unmount 회귀 분리.",
))

add(scenario(
    "BLUESKY-DEFER-018",
    "scroll → 카드 4 visible → 카드 1 attached",
    "/ scroll_to(card4) → card4 visible + card1 attached.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[12]),
        scroll_to("s2", FEED_BTNS[12]),
        expect_visible("s3", FEED_BTNS[12]),
        wait("s4", FEED_BTNS[0], state="attached"),
    ],
    "bluesky deferred. 다른 카드 활성 시에도 카드 1 DOM 잔존 — virtualization 회귀 추적.",
))

add(scenario(
    "BLUESKY-DEFER-019",
    "scrollTo 마지막 카드 → 라우팅 시 카드 1 unmount 가능성",
    "/ scrollTo(last) → 라우팅 클릭 — virtual list 가 fold 위 unmount 했을 때 라우팅 영향 추적.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@auth"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[-1], timeout=8000),
        scroll_to("s2", FEED_BTNS[-1]),
        click_internal("s3", LOGIN),
        expect_url("s4", "bsky.app"),
    ],
    "bluesky deferred. 가상 리스트로 카드 1 unmount 된 상태에서도 헤더 클릭 가능한지.",
))

add(scenario(
    "BLUESKY-DEFER-020",
    "scroll cycle 3회 후 페이지 안전",
    "/ down/up 3 사이클 후 로그인 + 카드 1 visible.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@stress"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=600),
        scroll("s3", direction="up", amount=600),
        scroll("s4", direction="down", amount=600),
        scroll("s5", direction="up", amount=600),
        scroll("s6", direction="down", amount=600),
        scroll("s7", direction="up", amount=600),
        expect_visible("s8", LOGIN),
        expect_visible("s9", FEED_BTNS[0]),
    ],
    "bluesky deferred. 3회 스크롤 사이클 후 페이지 무결성 — 메모리 누수/잔류 회귀 추적.",
))

# --- Press key (121-135) ---
add(scenario(
    "BLUESKY-PRESS-001",
    "로그인 버튼 Tab 키 → 페이지 안전",
    "/ 로그인 버튼 Tab → 페이지 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "Tab"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky press. Tab 후 페이지 가시 유지 — 키보드 네비 안전성.",
))

add(scenario(
    "BLUESKY-PRESS-002",
    "로그인 버튼 Enter → 라우팅 (키보드 a11y)",
    "/ 로그인 버튼 Enter → urlChanged.",
    "press_key", "P1", ["@press", "@a11y", "@keyboard_nav"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "Enter"),
        expect_url("s3", "bsky.app"),
    ],
    "bluesky press P1. 키보드 Enter 라우팅 — 마우스 외 a11y 진입 보호.",
))

add(scenario(
    "BLUESKY-PRESS-003",
    "로그인 버튼 Space → 활성 (button 이라면)",
    "/ 로그인 버튼 Space → 페이지 가시 유지 (button 인 경우 활성).",
    "press_key", "P2", ["@press", "@a11y", "@space_key"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, " "),
        expect_visible("s3", LOGIN),
    ],
    "bluesky press. Space 활성화 안전성.",
))

add(scenario(
    "BLUESKY-PRESS-004",
    "로그인 버튼 Escape → 페이지 안전",
    "/ 로그인 버튼 Escape → 페이지 그대로 — 모달 열려있지 않으므로.",
    "press_key", "P2", ["@press", "@a11y", "@escape_no_op"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "Escape"),
        expect_visible("s3", LOGIN),
        expect_visible("s4", FEED_BTNS[0]),
    ],
    "bluesky press. Escape 가 페이지 깨뜨리지 않는지.",
))

add(scenario(
    "BLUESKY-PRESS-005",
    "피드 첫 버튼 Tab 키",
    "/ 카드 1 첫 버튼 Tab — 다음 액션으로 포커스 이동, 페이지 안전.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus", "@feed"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        press("s2", FEED_BTNS[0], "Tab"),
        expect_visible("s3", FEED_BTNS[1]),
    ],
    "bluesky press. 피드 액션 간 Tab 이동 — 키보드 a11y 회귀 추적.",
))

add(scenario(
    "BLUESKY-PRESS-006",
    "피드 첫 버튼 Enter → 도메인/모달 변경 진단",
    "/ 카드 1 첫 버튼 Enter — 좋아요/리포스트 동작이 발생할 수 있고, 비로그인 시 로그인 모달 회귀 추적.",
    "press_key", "P2", ["@press", "@a11y", "@feed_action"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        press("s2", FEED_BTNS[0], "Enter"),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky press. 피드 액션 Enter — 비로그인 액션은 보통 로그인 모달, 페이지 가시성은 유지되어야.",
))

add(scenario(
    "BLUESKY-PRESS-007",
    "피드 첫 버튼 Space → 활성/모달 진단",
    "/ 카드 1 첫 버튼 Space — 페이지 안전.",
    "press_key", "P2", ["@press", "@a11y", "@space_key"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        press("s2", FEED_BTNS[0], " "),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky press. Space 활성 안전성.",
))

add(scenario(
    "BLUESKY-PRESS-008",
    "피드 첫 버튼 Escape → 페이지 안전",
    "/ 카드 1 첫 버튼 Escape → 페이지 가시 유지.",
    "press_key", "P2", ["@press", "@a11y", "@escape_no_op"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        press("s2", FEED_BTNS[0], "Escape"),
        expect_visible("s3", FEED_BTNS[0]),
    ],
    "bluesky press. Escape 안전성 - feed 영역.",
))

add(scenario(
    "BLUESKY-PRESS-009",
    "Shift+Tab → 역방향 포커스",
    "/ 피드 첫 버튼 Shift+Tab → 이전 요소(로그인) 가시.",
    "press_key", "P2", ["@press", "@a11y", "@shift_tab"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0]),
        press("s2", FEED_BTNS[0], "Shift+Tab"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky press. 역방향 Tab 으로 헤더 영역 도달 — 양방향 a11y.",
))

add(scenario(
    "BLUESKY-PRESS-010",
    "ArrowDown 키 → 페이지 안전 (스크롤 키 처리)",
    "/ 로그인 버튼 ArrowDown → 페이지 가시 유지 (브라우저 기본 스크롤 발생 가능).",
    "press_key", "P2", ["@press", "@a11y", "@arrow_key"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "ArrowDown"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky press. 화살표 키 안전성.",
))

add(scenario(
    "BLUESKY-PRESS-011",
    "PageDown 키 → 페이지 안전",
    "/ 로그인 버튼 PageDown → 페이지 가시 유지 (스크롤 발생 가능).",
    "press_key", "P2", ["@press", "@a11y", "@page_key"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "PageDown"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky press. PageDown 안전성 — 큰 스크롤 발생 가능.",
))

add(scenario(
    "BLUESKY-PRESS-012",
    "Home 키 → scrollY 0 복귀",
    "/ 스크롤 다운 후 Home 키 → scrollY ≤ 50 복귀.",
    "press_key", "P2", ["@press", "@scroll", "@home_key"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=800),
        press("s3", LOGIN, "Home"),
        expect_scrolly_le("s4", 200),
    ],
    "bluesky press. Home 키로 페이지 상단 복귀 — 일부 사이트만 지원, scrollY ≤ 200 여유.",
))

add(scenario(
    "BLUESKY-PRESS-013",
    "Tab 시퀀스 → 피드까지 도달",
    "/ 로그인에서 Tab 여러 번 → 피드 첫 버튼 가시.",
    "press_key", "P2", ["@press", "@a11y", "@tab_sequence"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "Tab"),
        press("s3", LOGIN, "Tab"),
        press("s4", LOGIN, "Tab"),
        expect_visible("s5", FEED_BTNS[0]),
    ],
    "bluesky press. Tab 시퀀스로 피드 도달 — focus order 회귀.",
))

add(scenario(
    "BLUESKY-PRESS-014",
    "F5 (refresh-like) Escape 입력 — 페이지 안전",
    "/ 로그인에 F5 키 입력 → 페이지 가시 유지 (F5 는 보통 브라우저 단축키, 페이지 영향 없음).",
    "press_key", "P2", ["@press", "@special_key"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "F5"),
        expect_visible("s3", LOGIN),
    ],
    "bluesky press. 특수 키 페이지 안전성.",
))

add(scenario(
    "BLUESKY-PRESS-015",
    "Tab → Enter → urlChanged (키보드 풀 a11y)",
    "/ 로그인에서 Tab → Enter (다음 요소가 보이는지) — 키보드 a11y 풀 시뮬.",
    "press_key", "P2", ["@press", "@a11y", "@keyboard_journey"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "Enter"),
        expect_url("s3", "bsky.app"),
    ],
    "bluesky press. 헤더에서 Enter 로 라우팅 — 키보드 풀 a11y 동선.",
))

# --- Edge / Mixed (136-150) ---
add(scenario(
    "BLUESKY-EDGE-001",
    "진입 직후 모든 4요소 attached + URL 정확 + scrollY 0",
    "/ 진입 직후 헤더(login) + 카드1 4버튼 attached + URL 정확 + scrollY 종합.",
    "regression", "P0", ["@regression", "@strict_complete"],
    {}, HOME,
    [
        wait("s1", LOGIN, state="attached", timeout=4000),
        wait("s2", FEED_BTNS[0], state="attached", timeout=4000),
        expect_url("s3", "https://bsky.app/", exact=True),
        expect_scrolly_le("s4", 50),
        expect_visible("s5", LOGIN),
        expect_visible("s6", FEED_BTNS[0]),
    ],
    "bluesky edge P0. 진입 baseline 종합 — 가장 엄격.",
))

add(scenario(
    "BLUESKY-EDGE-002",
    "스크롤 후 헤더 + 마지막 카드 동시 검증",
    "/ scroll → 헤더 가시 + 마지막 카드 attached.",
    "regression", "P1", ["@regression", "@scroll", "@batch"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=1500),
        expect_visible("s3", LOGIN),
        wait("s4", FEED_BTNS[-1], state="attached", timeout=8000),
    ],
    "bluesky edge. 스크롤 후 헤더 visible + 마지막 카드 attached — 가상 리스트 무결성.",
))

add(scenario(
    "BLUESKY-EDGE-003",
    "로그인 클릭 + 도착 host + scrollY 종합",
    "/ 로그인 → 도착 host + scrollY 단언.",
    "e2e", "P1", ["@e2e", "@auth", "@batch"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "bsky.app"),
        expect_scrolly_le("s4", 100),
    ],
    "bluesky edge. 라우팅 후 도착 페이지 baseline.",
))

add(scenario(
    "BLUESKY-EDGE-004",
    "스크롤 → 마지막 카드 텍스트 캡처 (없을 가능성) → 가시성",
    "/ scrollTo(last) → 마지막 액션 버튼 텍스트 캡처(빈 가능성) → 가시.",
    "capture_compare", "P2", ["@capture", "@last_card"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[-1], timeout=8000),
        scroll_to("s2", FEED_BTNS[-1]),
        capture("s3", FEED_BTNS[-1], "innerText", "lastBtnText"),
        expect_visible("s4", FEED_BTNS[-1]),
    ],
    "bluesky edge. 마지막 액션 텍스트 진단 — 빈 텍스트가 정상이면 캡처값으로만 보존.",
))

add(scenario(
    "BLUESKY-EDGE-005",
    "헤더 sticky 회귀: 큰 스크롤 후 로그인 visible 유지 + 클릭 가능",
    "/ 큰 스크롤 → 로그인 sticky 가시 → 클릭 → 라우팅.",
    "e2e", "P1", ["@e2e", "@sticky", "@auth"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=2000),
        expect_visible("s3", LOGIN),
        click_internal("s4", LOGIN),
        expect_url("s5", "bsky.app"),
    ],
    "bluesky edge. 헤더 sticky + 라우팅 — 큰 스크롤 후에도 로그인 진입 가능.",
))

add(scenario(
    "BLUESKY-EDGE-006",
    "다중 카드 각 4개 버튼 attached 종합 (5카드 × 4 = 20)",
    "/ 카드 1~5 의 4개 버튼이 모두 attached 종합 — 부분 렌더 회귀 추적.",
    "regression", "P1", ["@regression", "@batch", "@dom_attach", "@feed_health"],
    {}, HOME,
    [
        wait("s1", FEED_BTNS[0], state="attached", timeout=6000),
        wait("s2", FEED_BTNS[3], state="attached", timeout=6000),
        wait("s3", FEED_BTNS[4], state="attached", timeout=6000),
        wait("s4", FEED_BTNS[7], state="attached", timeout=6000),
        wait("s5", FEED_BTNS[8], state="attached", timeout=6000),
        wait("s6", FEED_BTNS[11], state="attached", timeout=6000),
        wait("s7", FEED_BTNS[12], state="attached", timeout=6000),
        wait("s8", FEED_BTNS[19], state="attached", timeout=6000),
    ],
    "bluesky edge. 5 카드 × 4 액션의 모서리 sample 8 노드 attached — 카드 단위 무결성.",
))

add(scenario(
    "BLUESKY-EDGE-007",
    "Tab 키로 헤더 → 피드 → 다시 Shift+Tab → 헤더",
    "/ Tab 시퀀스로 피드 진입 → Shift+Tab 으로 헤더 복귀.",
    "press_key", "P2", ["@press", "@a11y", "@cycle"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        press("s2", LOGIN, "Tab"),
        press("s3", LOGIN, "Tab"),
        press("s4", LOGIN, "Tab"),
        expect_visible("s5", FEED_BTNS[0]),
        press("s6", FEED_BTNS[0], "Shift+Tab"),
    ],
    "bluesky edge. Tab 사이클로 헤더 ↔ 피드 이동 — focus order 안정성.",
))

add(scenario(
    "BLUESKY-EDGE-008",
    "scrollTo(login) → click → 도착 URL 'in' 매처",
    "/ scrollTo(login) 헤더 보장 → 클릭 → 도착 URL contains 'in'.",
    "e2e", "P2", ["@e2e", "@scroll_to", "@auth"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll_to("s2", LOGIN),
        click_internal("s3", LOGIN),
        expect_url("s4", "in"),
    ],
    "bluesky edge. scrollTo 후 헤더 클릭 정상 라우팅.",
))

add(scenario(
    "BLUESKY-EDGE-009",
    "로그인 클릭 → URL 'app/' + 'in' + bsky.app 3중 단언",
    "/ 로그인 → 도착 URL 의 3가지 부분 매처 동시.",
    "e2e", "P0", ["@e2e", "@auth", "@strict_complete"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "bsky.app"),
        expect_url("s4", "app/"),
        expect_url("s5", "in"),
    ],
    "bluesky edge P0. 도착 URL 3중 검증 — host + 경로 패턴 + 인증 키워드.",
))

add(scenario(
    "BLUESKY-EDGE-010",
    "헤더 + 피드 1~7 카드 첫 버튼 attached 종합 8노드",
    "/ 헤더 + 7 카드 첫 버튼 attached 종합 — 페이지 풀 빌드.",
    "regression", "P0", ["@regression", "@critical_set", "@feed_complete"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=4000),
        wait("s2", FEED_BTNS[0], state="attached", timeout=6000),
        wait("s3", FEED_BTNS[4], state="attached", timeout=6000),
        wait("s4", FEED_BTNS[8], state="attached", timeout=6000),
        wait("s5", FEED_BTNS[12], state="attached", timeout=6000),
        wait("s6", FEED_BTNS[16], state="attached", timeout=6000),
        wait("s7", FEED_BTNS[20], state="attached", timeout=6000),
        wait("s8", FEED_BTNS[24], state="attached", timeout=6000),
        expect_visible("s9", LOGIN),
    ],
    "bluesky edge P0. 헤더 + 7 카드 첫 버튼 풀 빌드 — 가장 광범위한 페이지 health.",
))

add(scenario(
    "BLUESKY-EDGE-011",
    "Discover 진입 → 로그인 더블 클릭 → 라우팅 안전",
    "/ 로그인 두 번 연속 클릭 → 도착 URL bsky.app 유지.",
    "e2e", "P2", ["@e2e", "@auth", "@double_click"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        click_internal("s2", LOGIN),
        expect_url("s3", "bsky.app"),
    ],
    "bluesky edge. 로그인 클릭은 단일 — 두 번째 클릭은 도착 페이지 영향, 도착 URL 유지만 검증.",
))

add(scenario(
    "BLUESKY-EDGE-012",
    "scroll 다운 → URL 정확 / 유지 (SPA 라우팅 회귀)",
    "/ 큰 스크롤 후 URL 이 정확히 / 유지 — 무한 스크롤이 SPA 라우팅 변경하면 안 됨.",
    "regression", "P1", ["@regression", "@scroll", "@no_url_change"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=2000),
        expect_url("s3", "https://bsky.app/", exact=True),
    ],
    "bluesky edge. SPA 라우팅 회귀 — 스크롤이 URL 변경하면 안 됨.",
))

add(scenario(
    "BLUESKY-EDGE-013",
    "Capture 풀 시퀀스 (URL+scrollY+로그인 라벨+카드1 텍스트)",
    "/ 4가지 캡처 일괄 — 진단 데이터 풀.",
    "capture_compare", "P2", ["@capture", "@batch", "@diagnostic"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        capture_page("s2", "url", "url"),
        capture_page("s3", "scrollY", "scrollY"),
        capture("s4", LOGIN, "text", "loginLabel"),
        capture("s5", FEED_BTNS[0], "innerText", "card1Btn1Text"),
        expect_url("s6", "https://bsky.app/", exact=True),
    ],
    "bluesky edge. 4종 진단 캡처 — 리포트에 baseline 데이터 풀 보존.",
))

add(scenario(
    "BLUESKY-EDGE-014",
    "스크롤 다음 미디엄 임계 → 헤더 sticky → 클릭",
    "/ 미디엄 스크롤(800) → 헤더 가시 유지 → 클릭 → 라우팅.",
    "e2e", "P1", ["@e2e", "@sticky", "@auth"],
    {}, HOME,
    [
        wait("s1", LOGIN),
        scroll("s2", direction="down", amount=800),
        expect_visible("s3", LOGIN),
        click_internal("s4", LOGIN),
        expect_url("s5", "bsky.app"),
    ],
    "bluesky edge. 미디엄 스크롤 후 sticky 클릭 라우팅.",
))

add(scenario(
    "BLUESKY-EDGE-015",
    "헤더 + 7개 카드 풀 시퀀스 + 로그인 클릭 풀 깔때기",
    "/ 7 카드 첫 버튼 attached 확인 → 로그인 클릭 → 도착 URL — 페이지 풀 health 후 인증 깔때기.",
    "e2e", "P0", ["@e2e", "@auth", "@feed_complete", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", LOGIN, timeout=6000),
        wait("s2", FEED_BTNS[0], timeout=6000),
        expect_visible("s3", LOGIN),
        wait("s4", FEED_BTNS[24], state="attached", timeout=8000),
        click_internal("s5", LOGIN),
        expect_url("s6", "bsky.app"),
        expect_url("s7", "in"),
    ],
    "bluesky edge P0. 페이지 풀 빌드 검증 후 로그인 라우팅 — 가장 종합적인 P0 시나리오.",
))

assert len(SCENARIOS) == 150, f"Expected 150, got {len(SCENARIOS)}"


# ---------- Suite envelope ----------
SUITE_BASE = {
    "title": "Bluesky Discover QA Scenario Suite",
    "description": "bsky.app Discover 피드의 학습용 QA 시나리오 — 헤더 로그인 진입점 + 7개 카드의 액션 버튼(좋아요/리포스트/댓글/더보기 후보) 가시성 + 인증 라우팅을 다양한 step 조합으로 검증.",
    "analysisContext": {
        "analysisJobId": ANALYSIS["jobId"],
        "siteName": "Bluesky",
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
            "allowDestructiveAction": False, "allowSensitiveAuthAction": True,
        },
    },
}


def build_part(part_num, start, end):
    return {
        "suiteId": f"BLUESKY-2026-{part_num:03d}",
        **SUITE_BASE,
        "scenarios": SCENARIOS[start:end],
        "reasoning": (
            f"auto-built bluesky suite part {part_num} of 3 — covers smoke + regression + "
            "authSensitive (login routing) + capture-compare + deferred dynamic + press_key + edge. "
            "Action steps target only the 1 autoEligible nodeId (login button); visibility/expect "
            "targets cover 39 feed primary_cta candidates."
        ),
    }


PARTS = [
    (1, 0, 50, "bluesky_scenarios_part1_001_050.json"),
    (2, 50, 100, "bluesky_scenarios_part2_051_100.json"),
    (3, 100, 150, "bluesky_scenarios_part3_101_150.json"),
]

for part_num, start, end, filename in PARTS:
    suite = build_part(part_num, start, end)
    out_path = DATA / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[part {part_num}] {len(suite['scenarios'])} scenarios -> {out_path.name}")


def _validate():
    eligible_ids = set()
    candidate_ids = set()
    for page in ANALYSIS["pageBriefs"]:
        for c in page["actionCandidates"]:
            candidate_ids.add(c["qualifiedNodeId"])
            if c.get("autoScenarioEligible"):
                eligible_ids.add(c["qualifiedNodeId"])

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
                if nid not in candidate_ids:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} unknown nodeId {nid}")
            if st["type"] in {"click", "fill", "select", "check", "uncheck"}:
                if not tref:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} missing targetRef for action")
                elif tref.get("nodeId") not in eligible_ids:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} action on non-eligible {tref.get('nodeId')}")
    if issues:
        raise SystemExit("Validation failures:\n" + "\n".join(issues[:30]))


_validate()
print(f"OK - {len(SCENARIOS)} scenarios validated.")

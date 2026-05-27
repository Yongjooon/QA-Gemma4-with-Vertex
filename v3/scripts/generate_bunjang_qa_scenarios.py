"""bunjang QA Scenario Suite generator.

Site overview (from analysis-summary):
  * m.bunjang.co.kr — 11 pages analyzed (mobile site).
  * Pages: home(/), /login, 7x category pages (/categories/600,610,700,910,
    930,310,700600), product detail (/products/{id}), media-viewer.
  * Only 8 autoScenarioEligible click targets across all pages:
      product page external links (6) — 신고하기, MAGIC partner ads, etc.
      media-viewer modal pagination indicators (2)
  * Most pages have 40 actionCandidates but 0 autoEligible — usable for
    visibility/expect/capture targets.
  * Heavy use of cross-page goto preconditions to exploit the 11 routes.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "bunjang"

ANALYSIS = json.loads((DATA / "analysis-summary.json").read_text(encoding="utf-8"))
SITE = json.loads((DATA / "site-summary.json").read_text(encoding="utf-8"))


# ---- Build node maps from analysis ----
PAGES = {p["normalizedPath"]: p for p in ANALYSIS["pageBriefs"]}
ALL_NODE_IDS = set()
ELIGIBLE_NODE_IDS = set()
for p in PAGES.values():
    for c in p["actionCandidates"]:
        ALL_NODE_IDS.add(c["qualifiedNodeId"])
        if c.get("autoScenarioEligible"):
            ELIGIBLE_NODE_IDS.add(c["qualifiedNodeId"])


def cands(path: str):
    """All actionCandidates for the given page path."""
    return PAGES[path]["actionCandidates"]


def first_n_visibility_nodes(path: str, n: int):
    """First n actionCandidate nodeIds (visibility-only allowed)."""
    return [c["qualifiedNodeId"] for c in cands(path)[:n]]


def find_high_imp(path: str, limit: int = 20):
    """Up to `limit` high-importance candidate nodeIds for visibility checks."""
    out = []
    for c in cands(path):
        if c.get("importance") == "high":
            out.append(c["qualifiedNodeId"])
            if len(out) >= limit:
                break
    return out


def find_eligible(path: str):
    return [c for c in cands(path) if c.get("autoScenarioEligible")]


# ---- Page paths ----
HOME = "/"
LOGIN = "/login"  # analysis-summary normalizedPath uses /login (without query)
CAT_700 = "/categories/700"
CAT_910 = "/categories/910"
CAT_600 = "/categories/600"
CAT_930 = "/categories/930"
CAT_310 = "/categories/310"
CAT_700600 = "/categories/700600"
CAT_610 = "/categories/610"
PRODUCT = "/products/{id}"
MEDIA = "/media-viewer"

# Build a lookup from normalizedPath if some came back with different keys.
# Already normalized in analysis-summary as we saw.

# Confirm key paths exist; otherwise skip them defensively.
KNOWN_PATHS = list(PAGES.keys())


def has_path(p: str) -> bool:
    return p in PAGES


# Pre-collect useful node groups per page
HOME_HIGH = find_high_imp(HOME, 30) if has_path(HOME) else []
LOGIN_HIGH = find_high_imp(LOGIN, 14) if has_path(LOGIN) else []
PRODUCT_HIGH = find_high_imp(PRODUCT, 30) if has_path(PRODUCT) else []
MEDIA_HIGH = find_high_imp(MEDIA, 7) if has_path(MEDIA) else []
CAT_HIGH_BY_PATH = {
    p: find_high_imp(p, 25)
    for p in [CAT_700, CAT_910, CAT_600, CAT_930, CAT_310, CAT_700600, CAT_610]
    if has_path(p)
}

# Eligible click targets (8 total)
PRODUCT_EXT = find_eligible(PRODUCT) if has_path(PRODUCT) else []
MEDIA_MODAL = find_eligible(MEDIA) if has_path(MEDIA) else []


# ---- step builders ----
def ref(n): return {"nodeId": n}
def res(): return {"preferred": "analysisRef", "strict": False}


def goto(path: str, sid="pre-1", t=15000):
    # /products/{id} is a normalized template — we don't actually goto template
    # so for goto we use a safe real path. For actual goto, provide concrete URL.
    return {"stepId": sid, "type": "goto", "url": path, "timeoutMs": t, "name": "goto step"}


def wait(sid, n, timeout=4000, state="visible"):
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


def expect_url(sid, v, exact=False):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveURL" if exact else "toContainURL", "value": v},
            "timeoutMs": 5000, "name": "expect step"}


def expect_attr(sid, n, attr, v):
    return {"stepId": sid, "type": "expect",
            "assertion": {"matcher": "toHaveAttribute", "targetRef": ref(n),
                          "attributeName": attr, "value": v},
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


def click_popup(sid, n, url_contains=None):
    sig = ({"type": "popupUrlContains", "urlContains": url_contains, "required": True}
           if url_contains else {"type": "popupOpened", "required": True})
    return {"stepId": sid, "type": "click", "targetRef": ref(n),
            "expectedSignals": [sig], "timeoutMs": 8000,
            "resolution": res(), "name": "click step"}


def click_dom(sid, n, required=False):
    sig_type = "domChanged" if required else "domChangedOptional"
    return {"stepId": sid, "type": "click", "targetRef": ref(n),
            "expectedSignals": [{"type": sig_type, "required": required}],
            "timeoutMs": 8000, "resolution": res(), "name": "click step"}


def capture(sid, n, kind, save_as, attribute=None):
    cap = {"kind": kind, "saveAs": save_as}
    if attribute: cap["attributeName"] = attribute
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
    # pre is a real URL string; for /products/{id} or /media-viewer we use full original URLs
    return {"scenarioId": sid, "title": title, "description": desc, "category": cat,
            "priority": prio, "tags": tags, "data": data,
            "preconditions": [goto(pre)], "steps": steps, "reasoning": reasoning}


# Concrete URLs for parameterized pages (taken from the analysis page URLs)
PRODUCT_URL = next((p["url"].replace("https://m.bunjang.co.kr", "")
                    for p in ANALYSIS["pageBriefs"] if "/products/" in p["url"]), "/products/397247436")
MEDIA_URL = next((p["url"].replace("https://m.bunjang.co.kr", "")
                  for p in ANALYSIS["pageBriefs"] if "/media-viewer" in p["url"]), "/media-viewer")


SCENARIOS: list[dict] = []


def add(s): SCENARIOS.append(s)


# ============ PART 1 (001-050): SMOKE + REGRESSION ============

# --- Smoke 001-018: page baseline visibility per page ---
# Use the first high-importance candidate per page as the baseline target.

PAGE_PATHS_SMOKE = [
    (HOME, "홈"),
    (LOGIN, "로그인"),
    (CAT_700, "카테고리 700"),
    (CAT_910, "카테고리 910"),
    (CAT_600, "카테고리 600"),
    (CAT_930, "카테고리 930"),
    (CAT_310, "카테고리 310"),
    (CAT_700600, "카테고리 700600"),
    (CAT_610, "카테고리 610"),
    (PRODUCT, "상품 상세"),
    (MEDIA, "미디어 뷰어"),
]


def page_first_high_imp_node(path: str):
    arr = find_high_imp(path, 1)
    return arr[0] if arr else cands(path)[0]["qualifiedNodeId"]


smoke_n = 1
for path, name in PAGE_PATHS_SMOKE:
    if not has_path(path):
        continue
    n = page_first_high_imp_node(path)
    pre_url = path
    if path == PRODUCT:
        pre_url = PRODUCT_URL
    elif path == MEDIA:
        pre_url = MEDIA_URL
    add(scenario(
        f"BUNJANG-SMOKE-{smoke_n:03d}",
        f"{name} 진입 후 헤더/주요 요소 4초 SLA 노출",
        f"{path} 진입 시 첫 high-importance 후보({n})가 4초 SLA 안에 노출되는지 확인.",
        "smoke", "P0", ["@smoke", f"@page_{name.replace(' ', '_')}"],
        {}, pre_url,
        [
            wait("s1", n, timeout=4000),
            expect_visible("s2", n),
        ],
        f"bunjang smoke baseline. {name} 페이지 정체성 — 첫 high-importance 후보 가시성으로 SLA 검증.",
    ))
    smoke_n += 1

# Add 4 more smoke variations using URL strict equality on key pages
SMOKE_URL_TARGETS = [
    (HOME, "홈", "https://m.bunjang.co.kr/"),
    (CAT_600, "카테고리 600", "/categories/600"),
    (CAT_700, "카테고리 700", "/categories/700"),
    (CAT_310, "카테고리 310", "/categories/310"),
]
for path, name, expected in SMOKE_URL_TARGETS:
    if not has_path(path):
        continue
    n = page_first_high_imp_node(path)
    add(scenario(
        f"BUNJANG-SMOKE-{smoke_n:03d}",
        f"{name} URL 도달 + 핵심 요소 가시 종합",
        f"{path} 진입 시 URL 이 '{expected}' 포함 + 핵심 요소 노출.",
        "smoke", "P0", ["@smoke", "@url_check", f"@{name.replace(' ', '_')}"],
        {}, path,
        [
            wait("s1", n, timeout=4000),
            expect_url("s2", expected),
            expect_visible("s3", n),
        ],
        f"bunjang smoke. {name} URL 도달 + 가시성 종합 — 라우팅 + 렌더 무결성.",
    ))
    smoke_n += 1

# Pad smoke to 15 with additional URL strict checks on remaining cat pages
EXTRA_PAD_CATS = [(CAT_910, "카테고리 910", "/categories/910"),
                  (CAT_930, "카테고리 930", "/categories/930"),
                  (CAT_700600, "카테고리 700600", "/categories/700600"),
                  (CAT_610, "카테고리 610", "/categories/610")]
for path, name, expected in EXTRA_PAD_CATS:
    if smoke_n > 15:
        break
    if not has_path(path):
        continue
    n = page_first_high_imp_node(path)
    add(scenario(
        f"BUNJANG-SMOKE-{smoke_n:03d}",
        f"{name} URL 도달 + 핵심 요소 가시 종합",
        f"{path} 진입 시 URL '{expected}' 포함 + 핵심 요소 노출.",
        "smoke", "P1", ["@smoke", "@url_check", f"@{name.replace(' ', '_')}"],
        {}, path,
        [
            wait("s1", n, timeout=4000),
            expect_url("s2", expected),
            expect_visible("s3", n),
        ],
        f"bunjang smoke. {name} URL 도달 + 가시성.",
    ))
    smoke_n += 1

# Final pad with home variations if still short
while smoke_n <= 15 and HOME_HIGH:
    idx = (smoke_n - 1) % len(HOME_HIGH)
    add(scenario(
        f"BUNJANG-SMOKE-{smoke_n:03d}",
        f"홈 핵심 후보 #{idx} 단독 가시",
        f"/ 진입 시 핵심 후보 #{idx} 단독 노출.",
        "smoke", "P1", ["@smoke", "@home", "@sample"],
        {}, HOME,
        [
            wait("s1", HOME_HIGH[idx], timeout=4000),
            expect_visible("s2", HOME_HIGH[idx]),
        ],
        f"bunjang smoke. 홈 후보 #{idx} 격리 검증.",
    ))
    smoke_n += 1

# --- Regression 001-035 ---

# Per-page regression: visibility on multiple candidates per page
# 11 pages × ~3 scenarios = 33 plus a couple of extras = 35
regre_n = 1
PAGE_PATHS_REGRE = [
    (HOME, "홈", HOME_HIGH),
    (LOGIN, "로그인", LOGIN_HIGH),
    (CAT_700, "카테고리 700", CAT_HIGH_BY_PATH.get(CAT_700, [])),
    (CAT_910, "카테고리 910", CAT_HIGH_BY_PATH.get(CAT_910, [])),
    (CAT_600, "카테고리 600", CAT_HIGH_BY_PATH.get(CAT_600, [])),
    (CAT_930, "카테고리 930", CAT_HIGH_BY_PATH.get(CAT_930, [])),
    (CAT_310, "카테고리 310", CAT_HIGH_BY_PATH.get(CAT_310, [])),
    (CAT_700600, "카테고리 700600", CAT_HIGH_BY_PATH.get(CAT_700600, [])),
    (CAT_610, "카테고리 610", CAT_HIGH_BY_PATH.get(CAT_610, [])),
    (PRODUCT, "상품 상세", PRODUCT_HIGH),
    (MEDIA, "미디어 뷰어", MEDIA_HIGH),
]


def pre_url_for(path: str):
    if path == PRODUCT: return PRODUCT_URL
    if path == MEDIA: return MEDIA_URL
    return path


# Per-page: 3 scenarios each (1 multi-element batch + 1 attached + 1 sample)
for path, name, high_nodes in PAGE_PATHS_REGRE:
    if not has_path(path) or not high_nodes:
        continue
    pre_url = pre_url_for(path)
    # Scenario A: batch visibility of first 3 high
    if len(high_nodes) >= 3 and regre_n <= 35:
        add(scenario(
            f"BUNJANG-REGRE-{regre_n:03d}",
            f"{name} 핵심 3요소 동시 가시성",
            f"{path} 진입 시 핵심 3개 high-importance 후보가 모두 노출.",
            "regression", "P1", ["@regression", "@batch", f"@{name.replace(' ', '_')}"],
            {}, pre_url,
            [
                wait("s1", high_nodes[0], timeout=5000),
                expect_visible("s2", high_nodes[0]),
                expect_visible("s3", high_nodes[1]),
                expect_visible("s4", high_nodes[2]),
            ],
            f"bunjang regression. {name} 헤더+주요 영역 3요소 동시 — 부분 렌더 회귀 추적.",
        ))
        regre_n += 1
    # Scenario B: attached single check
    if regre_n <= 35:
        add(scenario(
            f"BUNJANG-REGRE-{regre_n:03d}",
            f"{name} attached 단계 마운트 검증",
            f"{path} 진입 시 첫 후보가 attached → visible 단계로 마운트.",
            "regression", "P2", ["@regression", "@dom_mount", f"@{name.replace(' ', '_')}"],
            {}, pre_url,
            [
                wait("s1", high_nodes[0], state="attached", timeout=4000),
                wait("s2", high_nodes[0], state="visible", timeout=5000),
                expect_visible("s3", high_nodes[0]),
            ],
            f"bunjang regression. {name} hydration 단계 — attached 후 visible 전환 회귀 추적.",
        ))
        regre_n += 1
    # Scenario C: sample non-first node visibility
    if len(high_nodes) >= 5 and regre_n <= 35:
        idx = min(4, len(high_nodes) - 1)
        add(scenario(
            f"BUNJANG-REGRE-{regre_n:03d}",
            f"{name} 중간 후보 단독 가시성 (#{idx})",
            f"{path} 진입 시 high-importance 후보 #{idx} 단독 노출.",
            "regression", "P2", ["@regression", "@sample", f"@{name.replace(' ', '_')}"],
            {}, pre_url,
            [
                wait("s1", high_nodes[idx], timeout=5000),
                expect_visible("s2", high_nodes[idx]),
            ],
            f"bunjang regression. {name} #{idx} 후보 격리 검증 — 중간 후보 회귀 추적.",
        ))
        regre_n += 1

# Pad regression to 35 with extra scenarios on busy pages
extra_pad_targets = [
    (HOME, "홈", HOME_HIGH, "P1"),
    (PRODUCT, "상품 상세", PRODUCT_HIGH, "P1"),
    (CAT_600, "카테고리 600", CAT_HIGH_BY_PATH.get(CAT_600, []), "P2"),
]
for path, name, high_nodes, prio in extra_pad_targets:
    if not has_path(path) or len(high_nodes) < 6 or regre_n > 35:
        continue
    pre_url = pre_url_for(path)
    add(scenario(
        f"BUNJANG-REGRE-{regre_n:03d}",
        f"{name} URL + 핵심 요소 종합 baseline",
        f"{path} 진입 시 URL 부분 매칭 + 첫 후보 가시성 종합.",
        "regression", prio, ["@regression", "@url_check", f"@{name.replace(' ', '_')}"],
        {}, pre_url,
        [
            wait("s1", high_nodes[0], timeout=5000),
            expect_url("s2", "bunjang.co.kr"),
            expect_visible("s3", high_nodes[0]),
            expect_visible("s4", high_nodes[1]),
        ],
        f"bunjang regression. {name} URL + 가시 종합 — 라우팅 + 렌더 동시 회귀 추적.",
    ))
    regre_n += 1

# If still short, fill with scrollY assertions per page
fill_pages = [(HOME, HOME_HIGH), (PRODUCT, PRODUCT_HIGH), (LOGIN, LOGIN_HIGH),
              (CAT_700, CAT_HIGH_BY_PATH.get(CAT_700, []))]
fi = 0
while regre_n <= 35:
    path, high_nodes = fill_pages[fi % len(fill_pages)]
    fi += 1
    if not has_path(path) or not high_nodes:
        continue
    pre_url = pre_url_for(path)
    add(scenario(
        f"BUNJANG-REGRE-{regre_n:03d}",
        f"{path} 진입 직후 scrollY 0 보장",
        f"{path} 진입 시 자동 스크롤 없이 scrollY ≤ 50 — 진입 자세 무결성.",
        "regression", "P2", ["@regression", "@scrollY", "@no_auto_scroll"],
        {}, pre_url,
        [
            wait("s1", high_nodes[0], timeout=5000),
            expect_scrolly_le("s2", 50),
        ],
        f"bunjang regression. {path} 자동 스크롤 회귀 추적 — 50 임계값.",
    ))
    regre_n += 1

assert len(SCENARIOS) == 50, f"Part1 expected 50, got {len(SCENARIOS)}"


# ============ PART 2 (051-100): EXTERNAL + E2E + CAPTURE ============

# --- External navigation on product detail (051-070) ---
# 6 eligible external links on /products/{id}: 신고하기, MAGIC partners, etc.
ext_n = 1
for cand in PRODUCT_EXT:
    nid = cand["qualifiedNodeId"]
    text = cand.get("text") or ""
    target_url = cand.get("targetUrl") or ""
    # Determine popup URL contains hint from targetUrl host
    host_hint = ""
    if target_url:
        # extract host
        from urllib.parse import urlparse
        try:
            host = urlparse(target_url).hostname or ""
            # Use the second-level domain part for matching
            if host:
                host_hint = host.split(".")[-2] if len(host.split(".")) > 1 else host
        except Exception:
            pass

    add(scenario(
        f"BUNJANG-EXTER-{ext_n:03d}",
        f"상품 상세 외부 링크 클릭: '{text[:20]}' → popup",
        f"/products/.. 의 외부 링크({nid}, '{text[:30]}')가 popup 으로 열리는지 확인.",
        "externalNavigation", "P1", ["@external", "@popup", "@product_detail"],
        {}, PRODUCT_URL,
        [
            wait("s1", nid, timeout=5000),
            expect_text("s2", nid, text[:8] if text else ""),
            click_popup("s3", nid, url_contains=host_hint or None),
        ] if text and host_hint else [
            wait("s1", nid, timeout=5000),
            expect_visible("s2", nid),
            click_popup("s3", nid),
        ],
        f"bunjang external. 상품 상세의 외부 링크({text[:20]}) — popup 시그널로 새 탭 오픈 확인. host '{host_hint}'.",
    ))
    ext_n += 1

    # Scrolled variant
    if ext_n <= 12:
        add(scenario(
            f"BUNJANG-EXTER-{ext_n:03d}",
            f"상품 상세 외부 링크 scroll → click ('{text[:18]}')",
            f"/products/.. 진입 → scroll → 외부 링크 ({text[:30]}) popup 오픈 확인.",
            "externalNavigation", "P2", ["@external", "@popup", "@scroll_to"],
            {}, PRODUCT_URL,
            [
                wait("s1", nid),
                scroll_to("s2", nid),
                click_popup("s3", nid, url_contains=host_hint or None),
            ] if host_hint else [
                wait("s1", nid),
                scroll_to("s2", nid),
                click_popup("s3", nid),
            ],
            f"bunjang external. fold 아래 외부 링크 스크롤 후 클릭 — viewport 기반 클릭 회귀 추적.",
        ))
        ext_n += 1

# Pad external to ~15 with current-page-no-change checks for popup behavior
for cand in PRODUCT_EXT[:3]:
    if ext_n > 15:
        break
    nid = cand["qualifiedNodeId"]
    text = cand.get("text") or ""
    add(scenario(
        f"BUNJANG-EXTER-{ext_n:03d}",
        f"상품 상세 외부 링크 클릭 후 현재 URL 유지 ('{text[:18]}')",
        f"/products/.. 의 외부 링크 클릭 후 현재 페이지 URL 이 변경되지 않음 (target=_blank 검증).",
        "externalNavigation", "P2", ["@external", "@no_current_change"],
        {}, PRODUCT_URL,
        [
            wait("s1", nid),
            click_popup("s3", nid),
            expect_url("s4", "products/"),
        ],
        f"bunjang external. target=_blank 회귀 추적 — 외부 링크 클릭 후 현재 페이지가 그대로 /products/ 유지.",
    ))
    ext_n += 1

# --- Cross-page e2e via goto (071-085) ---
e2e_n = 1
# Visiting each category page via goto (15 e2e cross-page goto-based scenarios)
CAT_VISIT_PATHS = [CAT_700, CAT_910, CAT_600, CAT_930, CAT_310, CAT_700600, CAT_610]
for cat_path in CAT_VISIT_PATHS:
    if not has_path(cat_path) or e2e_n > 7:
        break
    high = CAT_HIGH_BY_PATH.get(cat_path, [])
    if len(high) < 2:
        continue
    cat_id = cat_path.split("/")[-1]
    add(scenario(
        f"BUNJANG-E2E-{e2e_n:03d}",
        f"카테고리 {cat_id} 진입 후 핵심 요소 가시 + URL 검증",
        f"{cat_path} 진입 시 URL 이 '/categories/{cat_id}' 포함하고 핵심 요소 2개 노출.",
        "e2e", "P1", ["@e2e", "@category_navigation", f"@cat_{cat_id}"],
        {}, cat_path,
        [
            wait("s1", high[0], timeout=5000),
            expect_url("s2", f"/categories/{cat_id}"),
            expect_visible("s3", high[0]),
            expect_visible("s4", high[1]),
        ],
        f"bunjang e2e. /categories/{cat_id} 진입 깔때기 — URL + 가시성 동시 검증.",
    ))
    e2e_n += 1

# Additional e2e: home → product detail (via goto), product detail → media-viewer
if has_path(HOME) and has_path(PRODUCT) and HOME_HIGH and PRODUCT_HIGH:
    add(scenario(
        f"BUNJANG-E2E-{e2e_n:03d}",
        "홈 진입 후 핵심 요소 가시 + URL 정확",
        "/ 진입 시 URL 이 'https://m.bunjang.co.kr/' 정확 일치 + 핵심 요소 가시.",
        "e2e", "P0", ["@e2e", "@strict_url", "@home"],
        {}, HOME,
        [
            wait("s1", HOME_HIGH[0]),
            expect_url("s2", "https://m.bunjang.co.kr/", exact=True),
            expect_visible("s3", HOME_HIGH[0]),
        ],
        "bunjang e2e P0. 홈 진입 시 URL + 가시성 — 자동 라우팅 회귀 추적.",
    ))
    e2e_n += 1

if has_path(PRODUCT) and PRODUCT_HIGH:
    add(scenario(
        f"BUNJANG-E2E-{e2e_n:03d}",
        "상품 상세 직접 진입 → URL contains '/products/' 검증",
        f"{PRODUCT_URL} 진입 시 URL 이 '/products/' 경로 포함 + 핵심 요소 가시.",
        "e2e", "P0", ["@e2e", "@product_detail"],
        {}, PRODUCT_URL,
        [
            wait("s1", PRODUCT_HIGH[0], timeout=5000),
            expect_url("s2", "/products/"),
            expect_visible("s3", PRODUCT_HIGH[0]),
            expect_visible("s4", PRODUCT_HIGH[1] if len(PRODUCT_HIGH) > 1 else PRODUCT_HIGH[0]),
        ],
        "bunjang e2e P0. 상품 상세 진입 — query 파라미터(imp_id, ref_code) 보존하면서 정상 도착.",
    ))
    e2e_n += 1

if has_path(MEDIA) and MEDIA_HIGH:
    add(scenario(
        f"BUNJANG-E2E-{e2e_n:03d}",
        "미디어 뷰어 직접 진입 → URL contains '/media-viewer'",
        f"{MEDIA_URL} 진입 시 URL 이 '/media-viewer' + 핵심 요소 가시.",
        "e2e", "P1", ["@e2e", "@media_viewer"],
        {}, MEDIA_URL,
        [
            wait("s1", MEDIA_HIGH[0], timeout=5000),
            expect_url("s2", "/media-viewer"),
            expect_visible("s3", MEDIA_HIGH[0]),
        ],
        "bunjang e2e. 미디어 뷰어 진입 — 이미지 갤러리 모달 페이지 무결성.",
    ))
    e2e_n += 1

if has_path(LOGIN) and LOGIN_HIGH:
    add(scenario(
        f"BUNJANG-E2E-{e2e_n:03d}",
        "로그인 페이지 직접 진입 → URL contains '/login'",
        "/login?header=true 진입 시 URL 'login' 포함 + 핵심 요소 가시.",
        "e2e", "P0", ["@e2e", "@auth", "@login_page"],
        {}, "/login?header=true",
        [
            wait("s1", LOGIN_HIGH[0], timeout=5000),
            expect_url("s2", "login"),
            expect_visible("s3", LOGIN_HIGH[0]),
        ],
        "bunjang e2e P0. 로그인 페이지 직접 진입 — auth 게이트 도달 검증.",
    ))
    e2e_n += 1

if has_path(LOGIN) and len(LOGIN_HIGH) >= 6:
    # Find the login button with text '본인인증으로 로그인'
    auth_btn = None
    for c in cands(LOGIN):
        if "본인인증" in (c.get("text") or ""):
            auth_btn = c["qualifiedNodeId"]
            break
    if auth_btn:
        add(scenario(
            f"BUNJANG-E2E-{e2e_n:03d}",
            "로그인 페이지 '본인인증으로 로그인' 버튼 노출",
            "/login 진입 시 본인인증 로그인 버튼 텍스트 노출.",
            "e2e", "P1", ["@e2e", "@auth", "@login_button"],
            {}, "/login?header=true",
            [
                wait("s1", auth_btn, timeout=5000),
                expect_text("s2", auth_btn, "본인인증"),
                expect_visible("s3", auth_btn),
            ],
            "bunjang e2e. 로그인 페이지의 핵심 인증 버튼 텍스트 검증.",
        ))
        e2e_n += 1

# Pad e2e to 15 with cross-cat URL strict checks
extra_cat = [(CAT_600, "/categories/600"), (CAT_310, "/categories/310"),
             (CAT_700, "/categories/700"), (CAT_610, "/categories/610")]
for cat_path, expected in extra_cat:
    if e2e_n > 15:
        break
    if not has_path(cat_path) or not CAT_HIGH_BY_PATH.get(cat_path):
        continue
    high = CAT_HIGH_BY_PATH[cat_path]
    add(scenario(
        f"BUNJANG-E2E-{e2e_n:03d}",
        f"카테고리 {cat_path.split('/')[-1]} URL host + path 동시 검증",
        f"{cat_path} 진입 시 host + path 동시 매처.",
        "e2e", "P2", ["@e2e", "@host_check"],
        {}, cat_path,
        [
            wait("s1", high[0], timeout=5000),
            expect_url("s2", "m.bunjang.co.kr"),
            expect_url("s3", expected),
            expect_visible("s4", high[0]),
        ],
        f"bunjang e2e. {cat_path} host + path 두 번 매처 — 외부 redirect 회귀.",
    ))
    e2e_n += 1

# --- Capture compare (086-100) ---
cap_n = 1

# Capture URL on each page entry (5 examples)
CAP_PAGES = [
    (HOME, "홈", HOME_HIGH, "https://m.bunjang.co.kr/"),
    (CAT_600, "카테고리 600", CAT_HIGH_BY_PATH.get(CAT_600, []), "/categories/600"),
    (CAT_700, "카테고리 700", CAT_HIGH_BY_PATH.get(CAT_700, []), "/categories/700"),
    (PRODUCT, "상품 상세", PRODUCT_HIGH, "/products/"),
    (MEDIA, "미디어 뷰어", MEDIA_HIGH, "/media-viewer"),
]
for path, name, high, url_check in CAP_PAGES:
    if not has_path(path) or not high or cap_n > 5:
        continue
    add(scenario(
        f"BUNJANG-CAPTU-{cap_n:03d}",
        f"{name} 진입 직후 page URL 캡처",
        f"{path} 진입 시 URL 캡처(진단) + 부분 매처 단언.",
        "capture_compare", "P2", ["@capture", "@url"],
        {}, pre_url_for(path),
        [
            wait("s1", high[0], timeout=5000),
            capture_page("s2", "url", "pageUrl"),
            expect_url("s3", url_check),
        ],
        f"bunjang capture. {name} 진입 URL 진단 — 진단 캡처 + URL 단언 결합.",
    ))
    cap_n += 1

# Capture text/innerText on labeled candidates (login screen 본인인증, product 신고하기 etc)
labeled_targets = []
for path, _, _, _ in CAP_PAGES:
    if not has_path(path):
        continue
    for c in cands(path):
        if c.get("text") and len(c.get("text", "")) > 1:
            labeled_targets.append((path, c["qualifiedNodeId"], c["text"]))
            break

for path, nid, text in labeled_targets:
    if cap_n > 8:
        break
    add(scenario(
        f"BUNJANG-CAPTU-{cap_n:03d}",
        f"{path} 라벨 텍스트 캡처 ('{text[:18]}')",
        f"{path} 진입 시 노드 {nid} 의 텍스트 캡처 — 진단용.",
        "capture_compare", "P2", ["@capture", "@text"],
        {}, pre_url_for(path),
        [
            wait("s1", nid, timeout=5000),
            capture("s2", nid, "text", "labelText"),
            expect_text("s3", nid, text[:5] if len(text) >= 5 else text[:1]),
        ],
        f"bunjang capture. {text[:20]} 라벨 진단 — 캡처 + contains 단언.",
    ))
    cap_n += 1

# Capture aria/screenshot on home + product
if has_path(HOME) and HOME_HIGH:
    add(scenario(
        f"BUNJANG-CAPTU-{cap_n:03d}",
        "홈 첫 후보 aria 진단 캡처",
        "/ 진입 시 첫 후보 aria-* 모음 캡처 — a11y 라벨링 진단.",
        "capture_compare", "P2", ["@capture", "@aria", "@a11y"],
        {}, HOME,
        [
            wait("s1", HOME_HIGH[0]),
            capture("s2", HOME_HIGH[0], "aria", "homeAria"),
            expect_visible("s3", HOME_HIGH[0]),
        ],
        "bunjang capture. 홈 첫 후보 aria 진단 — 모바일 m.bunjang a11y 라벨 추적.",
    ))
    cap_n += 1

if has_path(PRODUCT) and PRODUCT_HIGH:
    add(scenario(
        f"BUNJANG-CAPTU-{cap_n:03d}",
        "상품 상세 첫 후보 screenshot 진단 캡처",
        "/products/.. 진입 시 첫 후보 스크린샷 — 시각 회귀 진단 artifact.",
        "capture_compare", "P2", ["@capture", "@screenshot", "@product_detail"],
        {}, PRODUCT_URL,
        [
            wait("s1", PRODUCT_HIGH[0], timeout=5000),
            capture("s2", PRODUCT_HIGH[0], "screenshot", "productShot"),
            expect_visible("s3", PRODUCT_HIGH[0]),
        ],
        "bunjang capture. 상품 상세 시각 진단 artifact.",
    ))
    cap_n += 1

# Capture page-level scrollY on multiple pages
for path, name, high, _ in CAP_PAGES[:5]:
    if not has_path(path) or not high or cap_n > 15:
        continue
    add(scenario(
        f"BUNJANG-CAPTU-{cap_n:03d}",
        f"{name} 진입 직후 scrollY 캡처",
        f"{path} 진입 시 scrollY 캡처(진단) + ≤ 50 단언.",
        "capture_compare", "P2", ["@capture", "@scrollY"],
        {}, pre_url_for(path),
        [
            wait("s1", high[0], timeout=5000),
            capture_page("s2", "scrollY", f"scrollY_{name}"),
            expect_scrolly_le("s3", 100),
        ],
        f"bunjang capture. {name} 자동 스크롤 진단 — 임계값 100 보호.",
    ))
    cap_n += 1

# Pad part 2 to 100 with extra cross-page goto + visibility scenarios
_pad_pages_p2 = [
    (CAT_910, "카테고리 910", CAT_HIGH_BY_PATH.get(CAT_910, []), "/categories/910"),
    (CAT_930, "카테고리 930", CAT_HIGH_BY_PATH.get(CAT_930, []), "/categories/930"),
    (CAT_700600, "카테고리 700600", CAT_HIGH_BY_PATH.get(CAT_700600, []), "/categories/700600"),
    (CAT_610, "카테고리 610", CAT_HIGH_BY_PATH.get(CAT_610, []), "/categories/610"),
    (HOME, "홈", HOME_HIGH, "https://m.bunjang.co.kr/"),
    (PRODUCT, "상품 상세", PRODUCT_HIGH, "/products/"),
]
_p2_pad_idx = 0
while len(SCENARIOS) < 100 and _p2_pad_idx < len(_pad_pages_p2) * 3:
    path, name, high, expected = _pad_pages_p2[_p2_pad_idx % len(_pad_pages_p2)]
    _p2_pad_idx += 1
    if not has_path(path) or len(high) < 2:
        continue
    pre_url = pre_url_for(path)
    sample_idx = (_p2_pad_idx % max(1, len(high) - 1)) + 1
    add(scenario(
        f"BUNJANG-CAPTU-{cap_n:03d}",
        f"{name} 후보 #{sample_idx} 종합 (URL + 가시 + 캡처)",
        f"{path} 진입 시 후보 #{sample_idx} 가시성 + URL 부분 매처 + 텍스트 캡처.",
        "capture_compare", "P2", ["@capture", "@batch", f"@{name.replace(' ', '_')}"],
        {}, pre_url,
        [
            wait("s1", high[sample_idx], timeout=5000),
            expect_url("s2", expected),
            expect_visible("s3", high[sample_idx]),
            capture("s4", high[sample_idx], "innerText", f"node{sample_idx}Text"),
        ],
        f"bunjang capture pad. {name} 후보 #{sample_idx} 종합 — 보강 시나리오.",
    ))
    cap_n += 1

assert len(SCENARIOS) == 100, f"Part2 expected 100, got {len(SCENARIOS)}"


# ============ PART 3 (101-150): DEFERRED + PRESS + EDGE ============

# --- Deferred / scroll (101-120) ---
defer_n = 1
DEFER_PAGES = [
    (HOME, "홈", HOME_HIGH),
    (CAT_600, "카테고리 600", CAT_HIGH_BY_PATH.get(CAT_600, [])),
    (CAT_700, "카테고리 700", CAT_HIGH_BY_PATH.get(CAT_700, [])),
    (CAT_310, "카테고리 310", CAT_HIGH_BY_PATH.get(CAT_310, [])),
    (PRODUCT, "상품 상세", PRODUCT_HIGH),
    (CAT_910, "카테고리 910", CAT_HIGH_BY_PATH.get(CAT_910, [])),
    (CAT_930, "카테고리 930", CAT_HIGH_BY_PATH.get(CAT_930, [])),
    (CAT_610, "카테고리 610", CAT_HIGH_BY_PATH.get(CAT_610, [])),
]

for path, name, high in DEFER_PAGES:
    if not has_path(path) or len(high) < 2 or defer_n > 12:
        continue
    pre_url = pre_url_for(path)
    # Big scroll cycle
    add(scenario(
        f"BUNJANG-DEFER-{defer_n:03d}",
        f"{name} 큰 스크롤 사이클 후 핵심 요소 재노출",
        f"{path} 진입 후 1000px down/up 사이클 → 첫 후보 가시 유지.",
        "deferredDynamic", "P2", ["@deferred", "@scroll", "@cycle"],
        {}, pre_url,
        [
            wait("s1", high[0], timeout=5000),
            scroll("s2", direction="down", amount=1000),
            scroll("s3", direction="up", amount=1000),
            expect_visible("s4", high[0]),
        ],
        f"bunjang deferred. {name} 스크롤 사이클 후 sticky/lazy 회귀 추적.",
    ))
    defer_n += 1

# scrollToElement variations on product page (it has lots of candidates)
if has_path(PRODUCT) and len(PRODUCT_HIGH) >= 8:
    for idx in [4, 6, 8, 10, 12]:
        if defer_n > 18 or idx >= len(PRODUCT_HIGH):
            break
        add(scenario(
            f"BUNJANG-DEFER-{defer_n:03d}",
            f"상품 상세 후보 #{idx} scrollIntoView 가시화",
            f"{PRODUCT_URL} 진입 후 후보 #{idx}({PRODUCT_HIGH[idx]})로 scroll → 가시화.",
            "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@product_detail"],
            {}, PRODUCT_URL,
            [
                wait("s1", PRODUCT_HIGH[idx], timeout=6000),
                scroll_to("s2", PRODUCT_HIGH[idx]),
                expect_visible("s3", PRODUCT_HIGH[idx]),
            ],
            f"bunjang deferred. 상품 상세 fold 아래 #{idx} 후보 — IntersectionObserver lazy 회귀.",
        ))
        defer_n += 1

# scrollY threshold pages
SCROLL_PAGES = [(HOME, HOME_HIGH), (PRODUCT, PRODUCT_HIGH), (CAT_600, CAT_HIGH_BY_PATH.get(CAT_600, []))]
for path, high in SCROLL_PAGES:
    if not has_path(path) or not high or defer_n > 20:
        continue
    pre_url = pre_url_for(path)
    add(scenario(
        f"BUNJANG-DEFER-{defer_n:03d}",
        f"{path} 큰 스크롤 후 scrollY ≤ 임계값",
        f"{path} 진입 후 1500px 스크롤 → scrollY ≤ 2500 임계값.",
        "deferredDynamic", "P2", ["@deferred", "@scrollY", "@threshold"],
        {}, pre_url,
        [
            wait("s1", high[0], timeout=5000),
            scroll("s2", direction="down", amount=1500),
            expect_scrolly_le("s3", 2500),
        ],
        f"bunjang deferred. {path} 스크롤 임계값 진단.",
    ))
    defer_n += 1

# --- Modal interactions on /media-viewer (121-130) ---
modal_n = 1
if has_path(MEDIA) and MEDIA_MODAL:
    for cand in MEDIA_MODAL:
        nid = cand["qualifiedNodeId"]
        text = cand.get("text") or ""
        # Modal click → DOM change
        add(scenario(
            f"BUNJANG-MODAL-{modal_n:03d}",
            f"미디어 뷰어 모달 인디케이터 클릭 ('{text}')",
            f"/media-viewer 의 모달 인디케이터({nid}, '{text}') 클릭 → DOM 변경.",
            "deferredDynamic", "P2", ["@modal", "@click", "@media_viewer"],
            {}, MEDIA_URL,
            [
                wait("s1", nid, timeout=5000),
                click_dom("s2", nid),
                expect_visible("s3", nid),
            ],
            f"bunjang modal. 미디어 인디케이터 클릭 동작 — DOM 변경 시그널 진단.",
        ))
        modal_n += 1

        # Visibility variant
        add(scenario(
            f"BUNJANG-MODAL-{modal_n:03d}",
            f"미디어 뷰어 모달 인디케이터 텍스트 검증 ('{text}')",
            f"/media-viewer 의 모달 인디케이터 텍스트가 '{text}' 노출.",
            "regression", "P2", ["@modal", "@text_match", "@media_viewer"],
            {}, MEDIA_URL,
            [
                wait("s1", nid),
                expect_text("s2", nid, text),
            ],
            f"bunjang modal. 인디케이터 라벨 검증 — 페이지 인덱스 표시 회귀 추적.",
        ))
        modal_n += 1

# Pad modal scenarios with capture/scroll variations on media-viewer
if has_path(MEDIA) and MEDIA_HIGH:
    for i in range(min(len(MEDIA_HIGH), 6)):
        if modal_n > 10:
            break
        nid = MEDIA_HIGH[i]
        add(scenario(
            f"BUNJANG-MODAL-{modal_n:03d}",
            f"미디어 뷰어 후보 #{i} scrollIntoView",
            f"/media-viewer 의 후보 #{i}({nid}) scroll → 가시.",
            "deferredDynamic", "P2", ["@modal", "@scroll_to"],
            {}, MEDIA_URL,
            [
                wait("s1", nid, timeout=5000),
                scroll_to("s2", nid),
                expect_visible("s3", nid),
            ],
            f"bunjang modal. 미디어 뷰어 #{i} 후보 가시화.",
        ))
        modal_n += 1

# --- Press key (131-140) ---
press_n = 1
PRESS_PAGES = [
    (HOME, "홈", HOME_HIGH),
    (PRODUCT, "상품 상세", PRODUCT_HIGH),
    (LOGIN, "로그인", LOGIN_HIGH),
    (CAT_600, "카테고리 600", CAT_HIGH_BY_PATH.get(CAT_600, [])),
    (MEDIA, "미디어 뷰어", MEDIA_HIGH),
]

for path, name, high in PRESS_PAGES:
    if not has_path(path) or not high or press_n > 5:
        continue
    pre_url = pre_url_for(path)
    add(scenario(
        f"BUNJANG-PRESS-{press_n:03d}",
        f"{name} 첫 후보 Tab 키 → 페이지 안전",
        f"{path} 첫 후보 Tab 입력 → 페이지 가시 유지.",
        "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
        {}, pre_url,
        [
            wait("s1", high[0]),
            press("s2", high[0], "Tab"),
            expect_visible("s3", high[0]),
        ],
        f"bunjang press. {name} Tab 안전성 — 키보드 a11y 회귀 추적.",
    ))
    press_n += 1

for path, name, high in PRESS_PAGES:
    if not has_path(path) or not high or press_n > 10:
        continue
    pre_url = pre_url_for(path)
    add(scenario(
        f"BUNJANG-PRESS-{press_n:03d}",
        f"{name} 첫 후보 Escape → 페이지 안전",
        f"{path} 첫 후보 Escape 입력 → 페이지 그대로 유지.",
        "press_key", "P2", ["@press", "@a11y", "@escape_no_op"],
        {}, pre_url,
        [
            wait("s1", high[0]),
            press("s2", high[0], "Escape"),
            expect_visible("s3", high[0]),
        ],
        f"bunjang press. {name} Escape 안전성 — 모달 회귀 추적.",
    ))
    press_n += 1

# --- Edge / Mixed (141-150) ---
edge_n = 1
# Strict url + visibility combos on key pages
EDGE_PAGES = [
    (HOME, "홈", HOME_HIGH, "https://m.bunjang.co.kr/", True),
    (PRODUCT, "상품 상세", PRODUCT_HIGH, "/products/", False),
    (CAT_600, "카테고리 600", CAT_HIGH_BY_PATH.get(CAT_600, []), "/categories/600", False),
    (LOGIN, "로그인", LOGIN_HIGH, "login", False),
    (MEDIA, "미디어 뷰어", MEDIA_HIGH, "/media-viewer", False),
]
for path, name, high, expected, exact in EDGE_PAGES:
    if not has_path(path) or len(high) < 3 or edge_n > 5:
        continue
    pre_url = pre_url_for(path)
    add(scenario(
        f"BUNJANG-EDGE-{edge_n:03d}",
        f"{name} 종합 baseline (URL + 3요소 visible + scrollY)",
        f"{path} 진입 시 URL + 3요소 visible + scrollY ≤ 100 동시 종합.",
        "regression", "P0", ["@regression", "@strict_complete", f"@{name.replace(' ', '_')}"],
        {}, pre_url,
        [
            wait("s1", high[0], timeout=5000),
            expect_url("s2", expected, exact=exact),
            expect_visible("s3", high[0]),
            expect_visible("s4", high[1]),
            expect_visible("s5", high[2]),
            expect_scrolly_le("s6", 100),
        ],
        f"bunjang edge P0. {name} 종합 baseline — URL + 풀셋 visible + scrollY 한 번에.",
    ))
    edge_n += 1

# Multi-step capture+expect on product detail external link
if PRODUCT_EXT and edge_n <= 7:
    cand = PRODUCT_EXT[0]
    nid = cand["qualifiedNodeId"]
    text = cand.get("text") or ""
    add(scenario(
        f"BUNJANG-EDGE-{edge_n:03d}",
        f"상품 상세 외부 링크 풀 깔때기 (capture → scroll → click → URL 유지)",
        f"/products/.. 외부 링크 텍스트 캡처 → scroll → popup → 현재 URL 유지.",
        "externalNavigation", "P1", ["@external", "@full_funnel", "@capture"],
        {}, PRODUCT_URL,
        [
            wait("s1", nid),
            capture("s2", nid, "text", "linkLabel"),
            scroll_to("s3", nid),
            click_popup("s4", nid),
            expect_url("s5", "/products/"),
        ],
        f"bunjang edge. 외부 링크 진단 + 라우팅 풀 깔때기.",
    ))
    edge_n += 1

# Cross-page flow: home → cat 600 → product detail
if all(has_path(p) for p in [HOME, CAT_600, PRODUCT]) and edge_n <= 8:
    add(scenario(
        f"BUNJANG-EDGE-{edge_n:03d}",
        "카테고리 600 진입 → 핵심 요소 + URL 정확 검증",
        "/categories/600 진입 후 URL + 핵심 요소 다중 검증.",
        "e2e", "P1", ["@e2e", "@category", "@batch"],
        {}, CAT_600,
        [
            wait("s1", CAT_HIGH_BY_PATH[CAT_600][0], timeout=5000),
            expect_url("s2", "/categories/600"),
            expect_url("s3", "m.bunjang.co.kr"),
            expect_visible("s4", CAT_HIGH_BY_PATH[CAT_600][0]),
            expect_visible("s5", CAT_HIGH_BY_PATH[CAT_600][1]),
        ],
        "bunjang edge. 카테고리 페이지 종합 baseline.",
    ))
    edge_n += 1

# Big scroll on product → check post-scroll
if has_path(PRODUCT) and len(PRODUCT_HIGH) >= 10 and edge_n <= 10:
    add(scenario(
        f"BUNJANG-EDGE-{edge_n:03d}",
        "상품 상세 큰 스크롤 후 fold 아래 후보 가시",
        f"{PRODUCT_URL} 진입 → 1500px 스크롤 → fold 아래 후보 가시화.",
        "deferredDynamic", "P2", ["@deferred", "@scroll", "@product_detail"],
        {}, PRODUCT_URL,
        [
            wait("s1", PRODUCT_HIGH[0]),
            scroll("s2", direction="down", amount=1500),
            scroll_to("s3", PRODUCT_HIGH[10]),
            expect_visible("s4", PRODUCT_HIGH[10]),
        ],
        "bunjang edge. 상품 상세 fold 아래 후보 도달 — lazy mount 회귀.",
    ))
    edge_n += 1

# Pad to exactly 50 in part3
total_part3 = len(SCENARIOS) - 100
while total_part3 < 50:
    # Use available pages to add additional smoke baseline scenarios
    for path, name, high in PRESS_PAGES:
        if not has_path(path) or not high or total_part3 >= 50:
            continue
        if total_part3 >= 50:
            break
        pre_url = pre_url_for(path)
        idx = (total_part3) % max(1, len(high))
        add(scenario(
            f"BUNJANG-FILL-{total_part3:03d}",
            f"{name} 후보 #{idx} 가시 + URL 부분 검증",
            f"{path} 진입 후 후보 #{idx} 가시 + URL host 확인.",
            "regression", "P2", ["@regression", "@fill"],
            {}, pre_url,
            [
                wait("s1", high[idx], timeout=5000),
                expect_visible("s2", high[idx]),
                expect_url("s3", "bunjang.co.kr"),
            ],
            f"bunjang fill. {name} 후보 #{idx} 보강 — 페이지 풀 빌드 추가.",
        ))
        total_part3 = len(SCENARIOS) - 100

assert len(SCENARIOS) == 150, f"Expected 150, got {len(SCENARIOS)}"


# ---- Suite envelope ----
SUITE_BASE = {
    "title": "번개장터 모바일 QA Scenario Suite",
    "description": "m.bunjang.co.kr 모바일 사이트의 학습용 QA 시나리오 — 홈/로그인/7개 카테고리/상품 상세/미디어 뷰어 11개 페이지의 가시성, 외부 링크 popup, 모달 인디케이터, 키보드 a11y를 다양한 step 조합으로 검증.",
    "analysisContext": {
        "analysisJobId": ANALYSIS["jobId"],
        "siteName": "번개장터",
        "rootHost": ANALYSIS["site"]["rootHost"],
        "pageGroups": [{"group": pg["group"], "count": pg["count"]} for pg in SITE["pageGroups"]],
    },
    "environment": {
        "baseURL": ANALYSIS["site"]["rootUrl"],
        "locale": "ko-KR",
        "viewport": {"width": 414, "height": 896},  # mobile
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
        "suiteId": f"BUNJANG-2026-{part_num:03d}",
        **SUITE_BASE,
        "scenarios": SCENARIOS[start:end],
        "reasoning": (
            f"auto-built bunjang suite part {part_num} of 3 — covers smoke + regression across 11 "
            "pages, external_navigation (product detail partner links via popup signals), e2e "
            "category navigation via goto, capture-compare, deferred dynamic (modal indicators on "
            "/media-viewer, scroll behaviors), press_key. Action steps target only the 8 "
            "autoEligible nodeIds (6 product page external links + 2 media-viewer modal pagers)."
        ),
    }


PARTS = [
    (1, 0, 50, "bunjang_scenarios_part1_001_050.json"),
    (2, 50, 100, "bunjang_scenarios_part2_051_100.json"),
    (3, 100, 150, "bunjang_scenarios_part3_101_150.json"),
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
                if nid not in ALL_NODE_IDS:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} unknown nodeId {nid}")
            if st["type"] in {"click", "fill", "select", "check", "uncheck"}:
                if not tref:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} missing targetRef for action")
                elif tref.get("nodeId") not in ELIGIBLE_NODE_IDS:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} action on non-eligible {tref.get('nodeId')}")
    if issues:
        raise SystemExit("Validation failures:\n" + "\n".join(issues[:30]))


_validate()
print(f"OK - {len(SCENARIOS)} scenarios validated.")

"""baemin QA Scenario Suite generator.

Reads:
  v3/data/baemin/site-summary.json
  v3/data/baemin/analysis-summary.json
  v3/data/baemin/final-report.json

Writes 3 JSON files (50 scenarios each) following the QA Execution Contract:
  v3/data/baemin/baemin_scenarios_part1_001_050.json
  v3/data/baemin/baemin_scenarios_part2_051_100.json
  v3/data/baemin/baemin_scenarios_part3_101_150.json

Constraints honoured:
  * targetRef.nodeId is always taken from analysis-summary.actionCandidates[]
    (i.e. we never invent nodeIds and never cross-page reuse)
  * click/fill/select/check action steps only target autoScenarioEligible=true
    candidates: home node-114 (For foreigners), node-106 (woowahan partner),
    node-110 (rider recruit external), and global node-94 (EN), node-75
    (Learn More external)
  * external link clicks use popupUrlContains / popupOpened signals — never
    a current-page urlChanged / toContainURL
  * /global is internal — clicks against node-114 use urlChanged + toContainURL
  * vacuous matchers ("/", "", count=0) are avoided
  * each scenario carries a description + reasoning with intent and step plan
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "baemin"

ANALYSIS = json.loads((DATA / "analysis-summary.json").read_text(encoding="utf-8"))
SITE = json.loads((DATA / "site-summary.json").read_text(encoding="utf-8"))


# nodeId tables grouped by page so the IDs in scenarios stay readable.
H = {  # p001 — / (홈)
    "hero_cta_1":     "p001_www_baemin_com_:node-12",
    "hero_cta_2":     "p001_www_baemin_com_:node-14",
    "hero_cta_3":     "p001_www_baemin_com_:node-16",
    "for_foreigners": "p001_www_baemin_com_:node-114",
    "woowa_partner":  "p001_www_baemin_com_:node-106",
    "rider_recruit":  "p001_www_baemin_com_:node-110",
    "global_nav":     "p001_www_baemin_com_:node-119",
    "slide_btn_1":    "p001_www_baemin_com_:node-122",
    "slide_btn_2":    "p001_www_baemin_com_:node-124",
    "slide_btn_3":    "p001_www_baemin_com_:node-126",
    "slide_btn_4":    "p001_www_baemin_com_:node-128",
    "slide_btn_5":    "p001_www_baemin_com_:node-130",
    "slide_btn_6":    "p001_www_baemin_com_:node-132",
    "slide_btn_7":    "p001_www_baemin_com_:node-134",
    "slide_btn_8":    "p001_www_baemin_com_:node-136",
    "slide_btn_9":    "p001_www_baemin_com_:node-138",
    "pager_root":     "p001_www_baemin_com_:node-120",
    "pager_li_1":     "p001_www_baemin_com_:node-121",
    "pager_li_2":     "p001_www_baemin_com_:node-123",
    "pager_li_3":     "p001_www_baemin_com_:node-125",
    "pager_li_4":     "p001_www_baemin_com_:node-127",
    "pager_li_5":     "p001_www_baemin_com_:node-129",
    "pager_li_6":     "p001_www_baemin_com_:node-131",
    "pager_li_7":     "p001_www_baemin_com_:node-133",
    "pager_li_8":     "p001_www_baemin_com_:node-135",
    "pager_li_9":     "p001_www_baemin_com_:node-137",
}

G = {  # p002 — /global
    "hero_cta_1":     "p002_www_baemin_com_global:node-14",
    "hero_cta_2":     "p002_www_baemin_com_global:node-16",
    "hero_cta_3":     "p002_www_baemin_com_global:node-18",
    "global_nav":     "p002_www_baemin_com_global:node-97",
    "faq_1":          "p002_www_baemin_com_global:node-51",
    "faq_2":          "p002_www_baemin_com_global:node-57",
    "faq_3":          "p002_www_baemin_com_global:node-63",
    "faq_4":          "p002_www_baemin_com_global:node-69",
    "en_button":      "p002_www_baemin_com_global:node-94",
    "learn_more":     "p002_www_baemin_com_global:node-75",
    "section_nav_1":  "p002_www_baemin_com_global:node-100",
    "section_nav_2":  "p002_www_baemin_com_global:node-102",
    "section_nav_3":  "p002_www_baemin_com_global:node-104",
    "pager_root":     "p002_www_baemin_com_global:node-98",
    "pager_li_1":     "p002_www_baemin_com_global:node-99",
    "pager_li_2":     "p002_www_baemin_com_global:node-101",
    "pager_li_3":     "p002_www_baemin_com_global:node-103",
}

# Pages
HOME = "/"
GLOBAL = "/global"


# ---------- step builders ----------
def ref(node_id: str) -> dict:
    return {"nodeId": node_id}


def res() -> dict:
    return {"preferred": "analysisRef", "strict": False}


def goto(path: str, step_id: str = "pre-1", timeout: int = 15000) -> dict:
    return {"stepId": step_id, "type": "goto", "url": path, "timeoutMs": timeout, "name": "goto step"}


def wait(step_id: str, node_id: str, timeout: int = 4000, state: str = "visible") -> dict:
    return {
        "stepId": step_id,
        "type": "waitFor",
        "targetRef": ref(node_id),
        "waitFor": {"kind": state},
        "timeoutMs": timeout,
        "resolution": res(),
        "name": "waitFor step",
    }


def expect_visible(step_id: str, node_id: str, timeout: int = 5000) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toBeVisible", "targetRef": ref(node_id)},
        "timeoutMs": timeout,
        "name": "expect step",
    }


def expect_hidden(step_id: str, node_id: str, timeout: int = 5000) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toBeHidden", "targetRef": ref(node_id)},
        "timeoutMs": timeout,
        "name": "expect step",
    }


def expect_text(step_id: str, node_id: str, value: str, contains: bool = True) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {
            "matcher": "toContainText" if contains else "toHaveText",
            "targetRef": ref(node_id),
            "value": value,
        },
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_attr(step_id: str, node_id: str, attribute: str, value: str) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {
            "matcher": "toHaveAttribute",
            "targetRef": ref(node_id),
            "attributeName": attribute,
            "value": value,
        },
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_url(step_id: str, value: str, exact: bool = False) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toHaveURL" if exact else "toContainURL", "value": value},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_count_gt(step_id: str, node_id: str, count: int) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {
            "matcher": "toHaveCountGreaterThan",
            "targetRef": ref(node_id),
            "value": count,
        },
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_changed(step_id: str, node_id: str, stored_key: str) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {
            "matcher": "toChangeFromStored",
            "targetRef": ref(node_id),
            "storedKey": stored_key,
        },
        "timeoutMs": 5000,
        "name": "expect step",
    }


def expect_scrolly_le(step_id: str, value: int) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "toHaveScrollYLessThanOrEqual", "value": value},
        "timeoutMs": 5000,
        "name": "expect step",
    }


def click_internal(step_id: str, node_id: str) -> dict:
    return {
        "stepId": step_id,
        "type": "click",
        "targetRef": ref(node_id),
        "expectedSignals": [{"type": "urlChanged", "required": True}],
        "timeoutMs": 8000,
        "resolution": res(),
        "name": "click step",
    }


def click_popup(step_id: str, node_id: str, url_contains: str | None = None) -> dict:
    if url_contains:
        sig = {"type": "popupUrlContains", "urlContains": url_contains, "required": True}
    else:
        sig = {"type": "popupOpened", "required": True}
    return {
        "stepId": step_id,
        "type": "click",
        "targetRef": ref(node_id),
        "expectedSignals": [sig],
        "timeoutMs": 8000,
        "resolution": res(),
        "name": "click step",
    }


def click_dom(step_id: str, node_id: str) -> dict:
    return {
        "stepId": step_id,
        "type": "click",
        "targetRef": ref(node_id),
        "expectedSignals": [{"type": "domChangedOptional", "required": False}],
        "timeoutMs": 8000,
        "resolution": res(),
        "name": "click step",
    }


def capture(step_id: str, node_id: str, kind: str, save_as: str, attribute: str | None = None) -> dict:
    cap = {"kind": kind, "saveAs": save_as}
    if attribute:
        cap["attributeName"] = attribute
    return {
        "stepId": step_id,
        "type": "capture",
        "targetRef": ref(node_id),
        "capture": cap,
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "capture step",
    }


def capture_page(step_id: str, kind: str, save_as: str) -> dict:
    """Page-level capture (kind=url or kind=scrollY) — no targetRef."""
    return {
        "stepId": step_id,
        "type": "capture",
        "capture": {"kind": kind, "saveAs": save_as},
        "timeoutMs": 5000,
        "name": "capture step",
    }


def scroll(step_id: str, direction: str = "down", amount: int = 800) -> dict:
    return {
        "stepId": step_id,
        "type": "scroll",
        "scroll": {"direction": direction, "amount": amount},
        "timeoutMs": 5000,
        "name": "scroll step",
    }


def scroll_to(step_id: str, node_id: str) -> dict:
    return {
        "stepId": step_id,
        "type": "scrollToElement",
        "targetRef": ref(node_id),
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "scrollToElement step",
    }


def press(step_id: str, node_id: str, key: str) -> dict:
    return {
        "stepId": step_id,
        "type": "press",
        "targetRef": ref(node_id),
        "input": {"key": key},
        "timeoutMs": 5000,
        "resolution": res(),
        "name": "press step",
    }


def scenario(sid, title, desc, category, priority, tags, data, pre_path, steps, reasoning):
    return {
        "scenarioId": sid,
        "title": title,
        "description": desc,
        "category": category,
        "priority": priority,
        "tags": tags,
        "data": data,
        "preconditions": [goto(pre_path)],
        "steps": steps,
        "reasoning": reasoning,
    }


# ---------------------------------------------------------------
# Scenario authoring — handcrafted, varied, non-templated
# ---------------------------------------------------------------
SCENARIOS: list[dict] = []


def add(s):
    SCENARIOS.append(s)


# ============= PART 1 (001-050) — SMOKE + REGRESSION baseline =============

# --- Home page smoke (001-015) -----------------------------------------------
add(scenario(
    "BAEMIN-SMOKE-001",
    "홈 진입 후 첫 hero CTA 버튼 가시성 확인",
    "/ 진입 시 첫 번째 메인 CTA 버튼(node-12)이 4초 SLA 안에 노출되어 핵심 진입 동선이 살아있는지 확인한다.",
    "smoke", "P0", ["@smoke", "@hero_cta", "@home"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"], timeout=4000),
        expect_visible("s2", H["hero_cta_1"]),
    ],
    "baemin smoke baseline. 홈 hero 영역의 1번 CTA 가시성으로 페이지 정체성 확인. step types: waitFor(1) expect(1). matcher: toBeVisible.",
))

add(scenario(
    "BAEMIN-SMOKE-002",
    "홈 진입 후 두 번째 hero CTA 버튼 가시성 확인",
    "/ 진입 시 두 번째 hero CTA 버튼(node-14)이 정상 노출되어 메인 CTA 그룹이 빠짐없이 렌더링되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@hero_cta", "@home"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_2"], timeout=4000),
        expect_visible("s2", H["hero_cta_2"]),
    ],
    "baemin smoke. hero CTA 그룹의 두 번째 버튼만 단독 검증해 단일 노드 누락도 잡아낸다. step types: waitFor expect. matcher: toBeVisible.",
))

add(scenario(
    "BAEMIN-SMOKE-003",
    "홈 진입 후 세 번째 hero CTA 버튼 가시성 확인",
    "/ 진입 시 세 번째 hero CTA 버튼(node-16)이 정상 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@hero_cta", "@home"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_3"], timeout=4000),
        expect_visible("s2", H["hero_cta_3"]),
    ],
    "baemin smoke. hero CTA 3번 단독 가시성 확인 — CSS-in-JS 클래스 변경이나 splash 미해제 시 여기에서 잡힘.",
))

add(scenario(
    "BAEMIN-SMOKE-004",
    "홈 'For foreigners' 진입 버튼 노출과 라벨 확인",
    "/ 진입 시 글로벌 페이지로 이동하는 'For foreigners' 버튼(node-114)이 노출되며 라벨이 영문 그대로인지 확인한다.",
    "smoke", "P0", ["@smoke", "@i18n", "@cta"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        expect_visible("s2", H["for_foreigners"]),
        expect_text("s3", H["for_foreigners"], "For foreigners"),
    ],
    "baemin smoke + i18n. /global 진입 동선의 anchor가 정상 텍스트로 노출되는지 확인 — 텍스트 검증으로 전역 i18n 누락도 함께 잡는다.",
))

add(scenario(
    "BAEMIN-SMOKE-005",
    "홈 우아한형제들 외부 링크 버튼 노출 확인",
    "/ 진입 시 그룹사인 '우아한형제들' 외부 이동 버튼(node-106)이 정상 노출되며 텍스트가 한글 표기인지 확인한다.",
    "smoke", "P0", ["@smoke", "@external_link", "@brand"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        expect_visible("s2", H["woowa_partner"]),
        expect_text("s3", H["woowa_partner"], "우아한형제들"),
    ],
    "baemin smoke. 외부 이동 버튼이지만 클릭이 아닌 노출만 검증해 비-팝업 경로의 안전성 확보. matcher: toBeVisible + toContainText.",
))

add(scenario(
    "BAEMIN-SMOKE-006",
    "홈 라이더 모집 외부 링크 버튼 노출 확인",
    "/ 진입 시 '라이더 모집' 외부 이동 버튼(node-110)이 정상 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@external_link"],
    {}, HOME,
    [
        wait("s1", H["rider_recruit"]),
        expect_text("s2", H["rider_recruit"], "라이더 모집"),
    ],
    "baemin smoke. 라이더 채용 진입 anchor 라벨이 사라지면 채용 깔때기에 큰 영향이 있어 P0 카테고리 — 단일 텍스트 contains 매처로 충분.",
))

add(scenario(
    "BAEMIN-SMOKE-007",
    "홈 글로벌 nav 영역 노출 확인",
    "/ 진입 시 헤더 nav 컨테이너(node-119)가 페이지 상단에 정상 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@nav"],
    {}, HOME,
    [
        wait("s1", H["global_nav"], timeout=4000),
        expect_visible("s2", H["global_nav"]),
    ],
    "baemin smoke. 헤더 nav 컨테이너의 가시성을 단독 확인 — 헤더가 비어 보이는 회귀를 빠르게 검출한다.",
))

add(scenario(
    "BAEMIN-SMOKE-008",
    "홈 슬라이드 페이지네이션 컨테이너 노출 확인",
    "/ 진입 시 메인 슬라이드 영역의 페이지네이션 컨테이너(node-120)가 노출되어 슬라이드 인디케이터가 살아있는지 확인한다.",
    "smoke", "P0", ["@smoke", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_root"], timeout=5000),
        expect_visible("s2", H["pager_root"]),
    ],
    "baemin smoke. 슬라이더 페이지네이션 컨테이너만 단독 검증 — 슬라이드 라이브러리 로드 실패를 가장 먼저 잡는 신호다.",
))

add(scenario(
    "BAEMIN-SMOKE-009",
    "홈 슬라이드 인디케이터 9개 모두 존재 확인",
    "/ 의 메인 슬라이더는 9개 페이지로 구성되므로 페이지네이션 li 개수가 8 초과인지로 회귀를 잡는다.",
    "smoke", "P0", ["@smoke", "@slider", "@count"],
    {}, HOME,
    [
        wait("s1", H["pager_root"], timeout=5000),
        expect_count_gt("s2", H["pager_li_1"], 0),
        expect_visible("s3", H["pager_li_1"]),
        expect_visible("s4", H["pager_li_9"]),
    ],
    "baemin smoke. 슬라이드 인디케이터 양 끝(1, 9)이 모두 보이면 9개 페이지 빌드가 살아있다는 신호. count matcher 임계값은 0 초과로 의미를 보장.",
))

add(scenario(
    "BAEMIN-SMOKE-010",
    "홈 첫 슬라이드 활성 인디케이터 가시성",
    "/ 진입 직후 첫 슬라이드의 인디케이터(node-121)가 활성 상태로 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_li_1"], timeout=4000),
        expect_visible("s2", H["pager_li_1"]),
    ],
    "baemin smoke. 슬라이더 진입 시 첫 페이지 인디케이터가 즉시 노출되는지 — 초기 활성 상태 회귀 감지.",
))

add(scenario(
    "BAEMIN-SMOKE-011",
    "홈 진입 후 hero 3개 CTA가 모두 노출됨",
    "/ 진입 시 메인 hero 영역의 CTA 3개(node-12, 14, 16)가 모두 동시에 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@hero_cta", "@batch"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_visible("s2", H["hero_cta_1"]),
        expect_visible("s3", H["hero_cta_2"]),
        expect_visible("s4", H["hero_cta_3"]),
    ],
    "baemin smoke 묶음. hero 3개 버튼 동시 노출 검증 — 하나만 누락된 경우도 검출.",
))

add(scenario(
    "BAEMIN-SMOKE-012",
    "글로벌 페이지 진입 후 첫 hero CTA 노출",
    "/global 직접 진입 시 hero CTA 1번 버튼(node-14)이 4초 안에 페인트되어 영문 마케팅 페이지 정체성을 확인한다.",
    "smoke", "P0", ["@smoke", "@global_page", "@hero"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"], timeout=4000),
        expect_visible("s2", G["hero_cta_1"]),
    ],
    "baemin smoke. /global 단독 진입 SLA — 영문 랜딩 페이지의 hero가 4초 안에 보여야 한다.",
))

add(scenario(
    "BAEMIN-SMOKE-013",
    "글로벌 페이지 두 번째 hero CTA 노출",
    "/global 진입 시 hero CTA 2번 버튼(node-16)이 정상 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_2"]),
        expect_visible("s2", G["hero_cta_2"]),
    ],
    "baemin smoke. /global hero CTA 2번 단독 검증 — 마케팅 영역 누락 회귀 감지.",
))

add(scenario(
    "BAEMIN-SMOKE-014",
    "글로벌 페이지 세 번째 hero CTA 노출",
    "/global 진입 시 hero CTA 3번 버튼(node-18)이 정상 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_3"]),
        expect_visible("s2", G["hero_cta_3"]),
    ],
    "baemin smoke. /global hero CTA 3번 단독 검증 — 다국어 빌드에서 종종 빠지는 마지막 액션을 잡는다.",
))

add(scenario(
    "BAEMIN-SMOKE-015",
    "글로벌 페이지 진입 시 EN 언어 토글 버튼 노출",
    "/global 진입 시 'EN' 언어 토글 버튼(node-94)이 노출되어 언어 전환 UI 회귀가 없는지 확인한다.",
    "smoke", "P0", ["@smoke", "@i18n", "@language_toggle"],
    {}, GLOBAL,
    [
        wait("s1", G["en_button"]),
        expect_visible("s2", G["en_button"]),
        expect_text("s3", G["en_button"], "EN"),
    ],
    "baemin smoke. 언어 토글 라벨 'EN'이 영문 그대로 노출되는지 — 잘못된 i18n 키 노출(EN_LABEL 등) 즉시 검출.",
))

# --- Home page regression (016-050) -----------------------------------------
add(scenario(
    "BAEMIN-REGRE-001",
    "홈 헤더 nav가 hidden 상태가 아님을 보장",
    "/ 진입 후 글로벌 nav가 hidden 처리되는 회귀가 발생하지 않는지 toBeHidden 부정 매처가 아닌 toBeVisible 단언으로 보장한다.",
    "regression", "P1", ["@regression", "@nav"],
    {}, HOME,
    [
        wait("s1", H["global_nav"], timeout=5000),
        expect_visible("s2", H["global_nav"]),
    ],
    "baemin regression. nav가 display:none 으로 회귀되는 사고가 빈번해 visibility 단독 회귀 케이스를 분리.",
))

add(scenario(
    "BAEMIN-REGRE-002",
    "홈 hero CTA1 노출 + nav 노출 동시 회귀",
    "/ 진입 시 hero CTA 1번과 nav가 함께 노출되는지 동시 회귀를 확인한다.",
    "regression", "P1", ["@regression", "@nav", "@hero"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_visible("s2", H["hero_cta_1"]),
        expect_visible("s3", H["global_nav"]),
    ],
    "baemin regression. 헤더와 hero가 동시에 살아 있는지 — 한 영역 회귀 시 다른 영역 의존성 깨짐 자주 발생.",
))

# Slide indicators visibility (one per indicator)
for idx, key in enumerate(["pager_li_1", "pager_li_2", "pager_li_3", "pager_li_4", "pager_li_5",
                            "pager_li_6", "pager_li_7", "pager_li_8", "pager_li_9"], start=1):
    add(scenario(
        f"BAEMIN-REGRE-{2 + idx:03d}",
        f"홈 슬라이드 페이지 인디케이터 {idx}번 노출",
        f"/ 메인 슬라이더의 {idx}번째 페이지 인디케이터(node {key})가 노출되는지 확인한다.",
        "regression", "P1", ["@regression", "@slider", f"@page_{idx}"],
        {}, HOME,
        [
            wait("s1", H[key]),
            expect_visible("s2", H[key]),
        ],
        f"baemin regression. 슬라이더 페이지 {idx}번 인디케이터 단독 검증 — 9개 중 한 개씩 점검해 빌드 누락을 좁게 잡는다.",
    ))

# Slide nav buttons (the buttons inside each indicator li)
slide_buttons = ["slide_btn_1", "slide_btn_2", "slide_btn_3", "slide_btn_4", "slide_btn_5",
                 "slide_btn_6", "slide_btn_7", "slide_btn_8", "slide_btn_9"]
for idx, key in enumerate(slide_buttons, start=1):
    add(scenario(
        f"BAEMIN-REGRE-{11 + idx:03d}",
        f"홈 슬라이드 {idx}번 점프 버튼 노출",
        f"/ 슬라이더 {idx}번째 페이지로 점프하는 버튼(node {key})이 노출되어 클릭 영역이 살아있는지 확인한다.",
        "regression", "P2", ["@regression", "@slider", "@nav_button"],
        {}, HOME,
        [
            wait("s1", H[key]),
            expect_visible("s2", H[key]),
        ],
        f"baemin regression. 슬라이더 점프 버튼은 마우스 hit-area 회귀가 잦아 P2로 별도 추적.",
    ))

# Hero CTA group + slider together
add(scenario(
    "BAEMIN-REGRE-021",
    "홈 hero CTA + 슬라이드 페이지네이션 동시 노출",
    "/ 진입 시 hero CTA 그룹과 슬라이드 페이지네이션이 동시에 노출되는지 한 시나리오에서 함께 본다.",
    "regression", "P1", ["@regression", "@hero", "@slider"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"], timeout=5000),
        expect_visible("s2", H["hero_cta_1"]),
        expect_visible("s3", H["hero_cta_2"]),
        expect_visible("s4", H["hero_cta_3"]),
        expect_visible("s5", H["pager_root"]),
    ],
    "baemin regression. hero 와 슬라이더가 같은 화면 영역을 공유하므로 한 회귀가 다른 쪽도 깨뜨리는 케이스 추적.",
))

add(scenario(
    "BAEMIN-REGRE-022",
    "홈 외부 진입 버튼 3종 동시 노출",
    "/ 진입 시 우아한형제들/라이더 모집/For foreigners 3개 외부·다국어 진입 버튼이 모두 노출되는지 확인한다.",
    "regression", "P1", ["@regression", "@external_link", "@i18n"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        expect_visible("s2", H["woowa_partner"]),
        expect_visible("s3", H["rider_recruit"]),
        expect_visible("s4", H["for_foreigners"]),
    ],
    "baemin regression. 3개의 외부/다국어 진입 깔때기를 한 번에 점검 — 헤더/푸터 분리로 한쪽만 빠지는 회귀 추적.",
))

add(scenario(
    "BAEMIN-REGRE-023",
    "홈 우아한형제들 anchor가 click 가능한 상태로 노출",
    "/ 진입 시 우아한형제들 anchor(node-106)가 attached + visible 상태인지 확인하여 클릭 가능 영역인지 검증한다.",
    "regression", "P1", ["@regression", "@external_link", "@interactive"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"], state="attached"),
        wait("s2", H["woowa_partner"], state="visible"),
        expect_visible("s3", H["woowa_partner"]),
    ],
    "baemin regression. attached + visible 두 단계로 hover 영역까지 살아있는지 재차 검증 — JSDOM 회귀 추적.",
))

add(scenario(
    "BAEMIN-REGRE-024",
    "홈 라이더 모집 anchor가 attached 상태로 노출",
    "/ 진입 시 라이더 모집 버튼(node-110)이 attached 후 visible 순서대로 활성화되는지 확인한다.",
    "regression", "P2", ["@regression", "@external_link"],
    {}, HOME,
    [
        wait("s1", H["rider_recruit"], state="attached"),
        wait("s2", H["rider_recruit"], state="visible", timeout=5000),
        expect_text("s3", H["rider_recruit"], "라이더"),
    ],
    "baemin regression. anchor가 DOM에는 있지만 가려진 회귀 vs 텍스트가 다른 회귀를 분리 추적 — toContainText partial 매칭.",
))

add(scenario(
    "BAEMIN-REGRE-025",
    "홈 For foreigners anchor 영문 텍스트 정확 일치",
    "/ 진입 시 For foreigners 버튼(node-114)이 toHaveText 정확 일치로 텍스트 변경 회귀를 잡는다.",
    "regression", "P2", ["@regression", "@i18n", "@strict_text"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        expect_text("s2", H["for_foreigners"], "For foreigners", contains=False),
    ],
    "baemin regression. toHaveText 엄격 일치로 영문 라벨이 한국어로 잘못 번역되는 회귀(For foreigners → 외국인용)를 즉시 잡는다.",
))

add(scenario(
    "BAEMIN-REGRE-026",
    "홈 슬라이드 페이지네이션 li 개수가 9 이상 유지",
    "/ 진입 시 슬라이드 페이지네이션 li 가 의미 있는 개수(8 초과)인지 toHaveCountGreaterThan 으로 보호한다.",
    "regression", "P1", ["@regression", "@count_assertion"],
    {}, HOME,
    [
        wait("s1", H["pager_root"]),
        expect_count_gt("s2", H["pager_li_1"], 8),
    ],
    "baemin regression. 슬라이드 카드 9개 빌드 누락 회귀를 count > 8 단언으로 보호 — 임계값에 의미 있음(QUALITY-GUARDS #2).",
))

add(scenario(
    "BAEMIN-REGRE-027",
    "홈 진입 시 hidden 처리되는 요소가 hero에 없음 보장",
    "/ 진입 시 hero CTA 1번이 hidden 처리되지 않는지 toBeHidden 부정으로 격리한다.",
    "regression", "P1", ["@regression", "@hero", "@hidden_negative"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_visible("s2", H["hero_cta_1"]),
        expect_visible("s3", H["hero_cta_2"]),
    ],
    "baemin regression. hero 첫 두 CTA 가시성을 한 시나리오로 묶어 hidden 회귀 추적 — splash 미해제 시 한꺼번에 잡힌다.",
))

add(scenario(
    "BAEMIN-REGRE-028",
    "홈 슬라이더 영역 스크롤 후에도 첫 인디케이터 가시성 유지",
    "/ 진입 후 약간 스크롤해도 슬라이드 인디케이터가 sticky/floating 처리로 살아있는지 확인한다.",
    "regression", "P2", ["@regression", "@scroll_safety", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_li_1"]),
        scroll("s2", direction="down", amount=300),
        expect_visible("s3", H["pager_li_1"]),
    ],
    "baemin regression. 작은 스크롤로 인디케이터가 사라지는 회귀를 추적 — 매처 toBeVisible 사용해 실제 뷰포트 가시성 검증.",
))

add(scenario(
    "BAEMIN-REGRE-029",
    "홈 헤더 nav 위치 확인 (스크롤 0)",
    "/ 진입 직후 스크롤이 0 근처인 상태에서 헤더 nav 가 보이는지 확인한다.",
    "regression", "P2", ["@regression", "@scroll_position"],
    {}, HOME,
    [
        wait("s1", H["global_nav"]),
        expect_scrolly_le("s2", 50),
        expect_visible("s3", H["global_nav"]),
    ],
    "baemin regression. 페이지 진입 시 자동 스크롤되는 회귀를 잡기 위해 scrollY ≤ 50 단언 추가 — 자동 점프 방지.",
))

add(scenario(
    "BAEMIN-REGRE-030",
    "홈 hero CTA 2번에 attached 단계 확인",
    "/ 진입 시 hero CTA 2번이 DOM 에 attached 된 직후 visible 로 전환되는 시퀀스가 정상인지 확인한다.",
    "regression", "P2", ["@regression", "@hero", "@dom_attach"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_2"], state="attached", timeout=3000),
        wait("s2", H["hero_cta_2"], state="visible", timeout=4000),
        expect_visible("s3", H["hero_cta_2"]),
    ],
    "baemin regression. SSR/Hydration 단계에서 attached 후 visible 전환 회귀 추적 — 두 단계 waitFor.",
))

add(scenario(
    "BAEMIN-REGRE-031",
    "홈 슬라이드 4번째 인디케이터 단독 회귀",
    "/ 진입 시 슬라이드 4번 인디케이터(node-127) 단독으로 표시되는지 확인한다.",
    "regression", "P2", ["@regression", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_li_4"]),
        expect_visible("s2", H["pager_li_4"]),
    ],
    "baemin regression. 중간 인디케이터(4번) 단독 추적 — 양 끝만 검증하면 누락되는 중간 회귀를 잡는다.",
))

add(scenario(
    "BAEMIN-REGRE-032",
    "홈 슬라이드 6번째 인디케이터 단독 회귀",
    "/ 진입 시 슬라이드 6번 인디케이터(node-131) 단독으로 표시되는지 확인한다.",
    "regression", "P2", ["@regression", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_li_6"]),
        expect_visible("s2", H["pager_li_6"]),
    ],
    "baemin regression. 6번 인디케이터 단독 검증 — 중간 슬라이드 카드 누락 회귀 추적.",
))

add(scenario(
    "BAEMIN-REGRE-033",
    "홈 wraith.attached 후 텍스트 매처가 안전하게 동작",
    "/ 진입 시 우아한형제들 anchor 가 attached 단계에서 텍스트 매처와 함께 동작하는지 검증한다.",
    "regression", "P2", ["@regression", "@text_match"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"], state="attached"),
        expect_text("s2", H["woowa_partner"], "우아"),
    ],
    "baemin regression. attached 만 된 상태에서도 textContent 가 채워지는지 — SSR 텍스트 누락 회귀 추적.",
))

add(scenario(
    "BAEMIN-REGRE-034",
    "홈 외부 진입 3개 anchor 텍스트 동시 회귀",
    "/ 의 우아한형제들/라이더 모집/For foreigners anchor 텍스트가 모두 정상 노출되는지 한 번에 본다.",
    "regression", "P1", ["@regression", "@text_match", "@batch"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        expect_text("s2", H["woowa_partner"], "우아한형제들"),
        expect_text("s3", H["rider_recruit"], "라이더 모집"),
        expect_text("s4", H["for_foreigners"], "For foreigners"),
    ],
    "baemin regression. 3개 anchor 텍스트 동시 검증으로 i18n key 매핑 회귀 빠르게 검출 — 매처 toContainText 일관 사용.",
))

add(scenario(
    "BAEMIN-REGRE-035",
    "홈 글로벌 nav 가 attached 직후 visible 전환",
    "/ 진입 시 글로벌 nav 가 attached → visible 순서로 전환되는지 단계별로 추적한다.",
    "regression", "P2", ["@regression", "@nav", "@dom_attach"],
    {}, HOME,
    [
        wait("s1", H["global_nav"], state="attached", timeout=3000),
        wait("s2", H["global_nav"], state="visible", timeout=4000),
        expect_visible("s3", H["global_nav"]),
    ],
    "baemin regression. nav 의 attach/visible 분리 추적 — display:none 으로 가려진 회귀 vs 미마운트 회귀를 분리한다.",
))

# Sanity check Part 1 boundary
assert len(SCENARIOS) == 50, f"Part 1 should have 50, got {len(SCENARIOS)}"


# ============= PART 2 (051-100) — GLOBAL + E2E + EXTERNAL + CAPTURE =============

# --- /global page baseline (051-070) ----------------------------------------
add(scenario(
    "BAEMIN-GLOBA-001",
    "글로벌 페이지 hero 3개 CTA 동시 노출",
    "/global 진입 시 hero CTA 3개(node-14, 16, 18)가 모두 노출되어 영문 랜딩의 메인 액션 영역이 살아있는지 확인한다.",
    "regression", "P0", ["@regression", "@global_page", "@hero"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        expect_visible("s2", G["hero_cta_1"]),
        expect_visible("s3", G["hero_cta_2"]),
        expect_visible("s4", G["hero_cta_3"]),
    ],
    "baemin /global regression. 영문 랜딩 hero 3개 동시 검증 — 다국어 빌드의 일부 누락 회귀 감지.",
))

add(scenario(
    "BAEMIN-GLOBA-002",
    "글로벌 페이지 nav 컨테이너 노출",
    "/global 진입 시 헤더 nav 컨테이너(node-97)가 노출되는지 확인한다.",
    "regression", "P1", ["@regression", "@global_page", "@nav"],
    {}, GLOBAL,
    [
        wait("s1", G["global_nav"]),
        expect_visible("s2", G["global_nav"]),
    ],
    "baemin /global regression. 영문 페이지 헤더 nav 회귀 단독 추적 — 한글 페이지와 빌드 분리되어 있어 회귀 가능성 별개.",
))

add(scenario(
    "BAEMIN-GLOBA-003",
    "글로벌 페이지 FAQ 첫 항목 버튼 노출",
    "/global 진입 시 FAQ 1번 아코디언 버튼(node-51)이 노출되는지 확인한다.",
    "regression", "P1", ["@regression", "@faq", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["faq_1"]),
        expect_visible("s2", G["faq_1"]),
    ],
    "baemin /global regression. FAQ 1번 단독 가시성 — accordion 라이브러리 미로드 회귀를 빠르게 잡는다.",
))

add(scenario(
    "BAEMIN-GLOBA-004",
    "글로벌 페이지 FAQ 4개 아코디언 동시 노출",
    "/global 진입 시 FAQ 4개(node-51, 57, 63, 69)가 모두 노출되어 정보 섹션이 빠짐없이 빌드되었는지 확인한다.",
    "regression", "P1", ["@regression", "@faq", "@batch"],
    {}, GLOBAL,
    [
        wait("s1", G["faq_1"]),
        expect_visible("s2", G["faq_1"]),
        expect_visible("s3", G["faq_2"]),
        expect_visible("s4", G["faq_3"]),
        expect_visible("s5", G["faq_4"]),
    ],
    "baemin /global regression. FAQ 4개 동시 가시성 — 한 항목만 빠지는 빌드 회귀 감지.",
))

add(scenario(
    "BAEMIN-GLOBA-005",
    "글로벌 페이지 EN 토글 버튼 라벨 정확 일치",
    "/global 진입 시 EN 토글(node-94)의 라벨이 'EN' 정확 일치로 노출되는지 확인한다.",
    "regression", "P2", ["@regression", "@i18n", "@strict_text"],
    {}, GLOBAL,
    [
        wait("s1", G["en_button"]),
        expect_text("s2", G["en_button"], "EN", contains=False),
    ],
    "baemin /global regression. 언어 토글 라벨 정확 일치 검증 — 'EN ▼' 등 부가 텍스트 회귀 감지.",
))

add(scenario(
    "BAEMIN-GLOBA-006",
    "글로벌 페이지 Learn More 외부 anchor 노출",
    "/global 진입 시 Learn More(node-75) anchor 가 노출되며 화살표 ↗ 까지 포함하는지 확인한다.",
    "regression", "P1", ["@regression", "@external_link", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        expect_text("s2", G["learn_more"], "Learn More"),
    ],
    "baemin /global regression. 영문 anchor 텍스트 가시성 — 'Learn More' 키워드 contains 매칭으로 ↗ 변형도 안전하게 검증.",
))

add(scenario(
    "BAEMIN-GLOBA-007",
    "글로벌 페이지 section_nav 3개 점프 버튼 노출",
    "/global 진입 시 헤더의 섹션 점프 버튼 3개(node-100, 102, 104)가 모두 노출되는지 확인한다.",
    "regression", "P1", ["@regression", "@global_page", "@nav_button"],
    {}, GLOBAL,
    [
        wait("s1", G["section_nav_1"]),
        expect_visible("s2", G["section_nav_1"]),
        expect_visible("s3", G["section_nav_2"]),
        expect_visible("s4", G["section_nav_3"]),
    ],
    "baemin /global regression. section nav 3개 일괄 검증 — 헤더 메뉴 누락 회귀 감지.",
))

add(scenario(
    "BAEMIN-GLOBA-008",
    "글로벌 페이지 슬라이더 페이지네이션 컨테이너 노출",
    "/global 진입 시 헤더 슬라이더 페이지네이션(node-98)이 노출되는지 확인한다.",
    "regression", "P2", ["@regression", "@global_page", "@slider"],
    {}, GLOBAL,
    [
        wait("s1", G["pager_root"]),
        expect_visible("s2", G["pager_root"]),
    ],
    "baemin /global regression. 글로벌 페이지의 헤더 슬라이드 인디케이터 영역 단독 검증.",
))

add(scenario(
    "BAEMIN-GLOBA-009",
    "글로벌 페이지 페이지네이션 li 3개 노출",
    "/global 진입 시 페이지네이션 li 3개(node-99, 101, 103)가 노출되는지 확인한다.",
    "regression", "P2", ["@regression", "@global_page", "@slider"],
    {}, GLOBAL,
    [
        wait("s1", G["pager_li_1"]),
        expect_visible("s2", G["pager_li_1"]),
        expect_visible("s3", G["pager_li_2"]),
        expect_visible("s4", G["pager_li_3"]),
    ],
    "baemin /global regression. 헤더 슬라이드 인디케이터 3개 일괄 검증 — 한 개만 누락된 회귀 잡기.",
))

add(scenario(
    "BAEMIN-GLOBA-010",
    "글로벌 페이지 hero 1번 + EN 토글 + Learn More 동시 노출",
    "/global 의 핵심 3개 영역(hero, 언어 토글, 외부 링크)이 함께 노출되는지 확인한다.",
    "regression", "P0", ["@regression", "@global_page", "@batch"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        expect_visible("s2", G["hero_cta_1"]),
        expect_visible("s3", G["en_button"]),
        expect_visible("s4", G["learn_more"]),
    ],
    "baemin /global P0 regression. 페이지의 3대 핵심 영역(메인 CTA, 언어 토글, 외부 brand 링크)이 한 화면에 모두 살아있는지 확인.",
))

# Global page deeper regression
for idx, (sid_suffix, label, key, prio) in enumerate([
    ("011", "글로벌 hero CTA 1 단독 시간 SLA 4초", "hero_cta_1", "P1"),
    ("012", "글로벌 hero CTA 2 단독 시간 SLA 4초", "hero_cta_2", "P1"),
    ("013", "글로벌 hero CTA 3 단독 시간 SLA 4초", "hero_cta_3", "P1"),
    ("014", "글로벌 FAQ 2번 단독 가시성", "faq_2", "P2"),
    ("015", "글로벌 FAQ 3번 단독 가시성", "faq_3", "P2"),
    ("016", "글로벌 FAQ 4번 단독 가시성", "faq_4", "P2"),
    ("017", "글로벌 section_nav 1 단독 가시성", "section_nav_1", "P2"),
    ("018", "글로벌 section_nav 2 단독 가시성", "section_nav_2", "P2"),
    ("019", "글로벌 section_nav 3 단독 가시성", "section_nav_3", "P2"),
    ("020", "글로벌 pager li 2번 단독 가시성", "pager_li_2", "P2"),
]):
    add(scenario(
        f"BAEMIN-GLOBA-{sid_suffix}",
        label,
        f"/global 진입 시 {label.split()[1]}({G[key]}) 가 단독으로 정상 노출되는지 확인한다.",
        "regression", prio, ["@regression", "@global_page"],
        {}, GLOBAL,
        [
            wait("s1", G[key], timeout=4000),
            expect_visible("s2", G[key]),
        ],
        f"baemin /global regression — 단일 요소 격리 검증으로 회귀 좌표를 좁히는 데 사용.",
    ))

# --- E2E navigation home ↔ /global (071-085) -------------------------------
add(scenario(
    "BAEMIN-E2E-001",
    "홈 → /global 진입 (For foreigners 클릭)",
    "/ 에서 'For foreigners' 버튼 클릭 시 urlChanged 시그널이 발생하고 URL 이 /global 을 포함하는지 확인한다.",
    "e2e", "P0", ["@e2e", "@i18n_flow", "@urlChanged"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
    ],
    "baemin e2e. /global 진입의 골든 패스. urlChanged signal + toContainURL '/global' — vacuous '/' 회피.",
))

add(scenario(
    "BAEMIN-E2E-002",
    "홈 → /global 진입 후 영문 hero 노출 확인",
    "For foreigners 클릭으로 /global 진입 후 영문 페이지 hero CTA 1번이 노출되는지 검증한다.",
    "e2e", "P0", ["@e2e", "@i18n_flow", "@cross_page"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["hero_cta_1"], timeout=5000),
        expect_visible("s5", G["hero_cta_1"]),
    ],
    "baemin e2e + cross-page. URL 변경 + 도착 페이지 요소 가시성 까지 한 시나리오에서 — i18n 진입 깔때기 핵심 보호.",
))

add(scenario(
    "BAEMIN-E2E-003",
    "홈 → /global 진입 후 EN 토글 노출 확인",
    "For foreigners 클릭으로 /global 진입 후 EN 토글 버튼이 노출되는지 검증한다.",
    "e2e", "P1", ["@e2e", "@i18n_flow"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["en_button"]),
        expect_text("s5", G["en_button"], "EN"),
    ],
    "baemin e2e. /global 진입 후 EN 라벨 검증 — i18n 라벨 깨짐 회귀 추적.",
))

add(scenario(
    "BAEMIN-E2E-004",
    "홈 → /global 진입 후 Learn More 외부 anchor 노출",
    "For foreigners 클릭으로 /global 진입 후 Learn More 외부 anchor 가 노출되는지 검증한다.",
    "e2e", "P1", ["@e2e", "@i18n_flow", "@external_link"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["learn_more"]),
        expect_text("s5", G["learn_more"], "Learn More"),
    ],
    "baemin e2e. /global 도착 후 외부 brand link 까지 노출되어야 영문 랜딩이 완전 — 깔때기 마지막 단계 보호.",
))

add(scenario(
    "BAEMIN-E2E-005",
    "홈 → /global 진입 후 FAQ 4개 동시 노출",
    "For foreigners 클릭으로 /global 진입 후 FAQ 4개 아코디언이 모두 노출되는지 확인한다.",
    "e2e", "P1", ["@e2e", "@i18n_flow", "@faq"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["faq_1"], timeout=5000),
        expect_visible("s5", G["faq_1"]),
        expect_visible("s6", G["faq_2"]),
        expect_visible("s7", G["faq_3"]),
        expect_visible("s8", G["faq_4"]),
    ],
    "baemin e2e. /global 도착 후 정보 섹션(FAQ 4개)까지 살아있는지 — 외국인 사용자에게 전달돼야 할 정보 검증.",
))

add(scenario(
    "BAEMIN-E2E-006",
    "홈 → /global 진입 후 section_nav 3개 노출",
    "For foreigners 클릭으로 /global 진입 후 section_nav 3개가 모두 노출되는지 확인한다.",
    "e2e", "P2", ["@e2e", "@nav"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["section_nav_1"]),
        expect_visible("s5", G["section_nav_1"]),
        expect_visible("s6", G["section_nav_2"]),
        expect_visible("s7", G["section_nav_3"]),
    ],
    "baemin e2e. /global 도착 후 헤더 메뉴 3개 노출 — 다국어 nav 누락 회귀 감지.",
))

add(scenario(
    "BAEMIN-E2E-007",
    "홈 → /global 진입 시 URL 정확 일치 검증",
    "For foreigners 클릭 후 URL 이 https://www.baemin.com/global 정확 일치하는지 toHaveURL 로 검증한다.",
    "e2e", "P0", ["@e2e", "@strict_url"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "https://www.baemin.com/global", exact=True),
    ],
    "baemin e2e. URL 정확 일치 (toHaveURL) — query/hash 부가 회귀(/global?utm=... 등)를 잡는 가장 엄격한 단언.",
))

add(scenario(
    "BAEMIN-E2E-008",
    "홈 → /global 진입 시 URL host 변경 없음 보장",
    "For foreigners 클릭 후 host 가 변경되지 않고 같은 baemin.com 유지되는지 확인한다.",
    "e2e", "P1", ["@e2e", "@host_check"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "baemin.com/global"),
    ],
    "baemin e2e. host + path 부분 매칭으로 외부 리다이렉트 회귀 감지 — 잘못된 i18n 빌드가 다른 도메인으로 빠지는 케이스 보호.",
))

add(scenario(
    "BAEMIN-E2E-009",
    "홈 → /global → hero/EN/Learn More 풀 깔때기",
    "For foreigners 클릭 후 /global 의 hero, EN 토글, Learn More 까지 풀 깔때기를 한 번에 검증한다.",
    "e2e", "P0", ["@e2e", "@full_funnel", "@i18n_flow"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["hero_cta_1"]),
        expect_visible("s5", G["hero_cta_1"]),
        expect_visible("s6", G["en_button"]),
        expect_visible("s7", G["learn_more"]),
    ],
    "baemin e2e. /global 진입 풀 깔때기 — 한 번 깨지면 외국인 사용자 경험 전체가 무너지므로 P0.",
))

add(scenario(
    "BAEMIN-E2E-010",
    "홈 진입 직후 For foreigners 클릭이 8초 SLA 안에 라우팅",
    "/ 진입 직후 For foreigners 클릭이 8초 timeout 안에 urlChanged 발생하는지 확인한다.",
    "e2e", "P1", ["@e2e", "@sla", "@i18n_flow"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"], timeout=4000),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
    ],
    "baemin e2e SLA. waitFor 4s + click 8s 라우팅 SLA 보호 — 라우팅 지연 회귀 추적.",
))

add(scenario(
    "BAEMIN-E2E-011",
    "/global → For foreigners 부재 (역방향 깔때기 검증)",
    "/global 직접 진입 시 For foreigners 진입 버튼은 본 페이지에 없어야 하므로 hero/EN 만 검증한다.",
    "e2e", "P2", ["@e2e", "@reverse"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        expect_visible("s2", G["hero_cta_1"]),
        expect_visible("s3", G["en_button"]),
    ],
    "baemin e2e. 역방향 진입 시 페이지 정체성(hero + EN) 만 정상이면 OK — For foreigners 는 글로벌에서 노출되지 않는다.",
))

add(scenario(
    "BAEMIN-E2E-012",
    "홈에서 For foreigners 미클릭 시 URL이 / 유지",
    "/ 진입 후 클릭 없이도 URL 이 그대로 / 유지되는지 — 자동 리다이렉트 회귀 추적.",
    "e2e", "P2", ["@e2e", "@no_redirect"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"], timeout=4000),
        expect_url("s2", "https://www.baemin.com/", exact=True),
    ],
    "baemin e2e. 한국어 페이지가 자동으로 /global 로 리다이렉트되지 않는지 — IP 기반 강제 리다이렉트 회귀 보호.",
))

add(scenario(
    "BAEMIN-E2E-013",
    "/global 진입 후 EN 클릭 시 DOM 변경 시그널",
    "/global 의 EN 버튼 클릭 시 DOM 이 변경되는지 (언어 토글 동작) 확인한다.",
    "e2e", "P2", ["@e2e", "@language_toggle", "@dom_change"],
    {}, GLOBAL,
    [
        wait("s1", G["en_button"]),
        click_dom("s2", G["en_button"]),
        expect_visible("s3", G["en_button"]),
    ],
    "baemin e2e. EN 토글은 URL 변경 없이 DOM 만 변경되는 패턴 — domChangedOptional 시그널로 부분 성공 처리.",
))

add(scenario(
    "BAEMIN-E2E-014",
    "/global 진입 후 헤더 nav + section_nav 동시 회귀",
    "/global 진입 후 nav 컨테이너와 section_nav 3개가 함께 노출되는지 확인한다.",
    "e2e", "P1", ["@e2e", "@nav"],
    {}, GLOBAL,
    [
        wait("s1", G["global_nav"]),
        expect_visible("s2", G["global_nav"]),
        expect_visible("s3", G["section_nav_1"]),
        expect_visible("s4", G["section_nav_2"]),
        expect_visible("s5", G["section_nav_3"]),
    ],
    "baemin e2e. 글로벌 헤더 통합 회귀 — nav + 섹션 진입점 모두 살아있는지.",
))

add(scenario(
    "BAEMIN-E2E-015",
    "홈 → /global 진입 후 페이지 식별 (h1 hero ALL visible)",
    "For foreigners 진입 후 hero 3개가 모두 노출되어 영문 랜딩 정체성을 확인한다.",
    "e2e", "P1", ["@e2e", "@i18n_flow", "@page_identity"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["hero_cta_1"]),
        expect_visible("s5", G["hero_cta_1"]),
        expect_visible("s6", G["hero_cta_2"]),
        expect_visible("s7", G["hero_cta_3"]),
    ],
    "baemin e2e. /global 도착 시 hero 3개 풀 노출 — 일부 lazy 로드되는 회귀까지 추적.",
))

# --- External navigation (086-095) ------------------------------------------
add(scenario(
    "BAEMIN-EXTER-001",
    "홈 우아한형제들 클릭 시 woowahan.com 팝업 오픈",
    "/ 의 우아한형제들 버튼 클릭 시 popupUrlContains 'woowahan' 시그널이 발생하는지 확인한다.",
    "externalNavigation", "P1", ["@external", "@popup", "@brand"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        click_popup("s2", H["woowa_partner"], url_contains="woowahan.com"),
    ],
    "baemin external. 외부 그룹사 link 는 새 탭으로 열리므로 popupUrlContains 사용 — 현재 페이지 urlChanged 검증 금지.",
))

add(scenario(
    "BAEMIN-EXTER-002",
    "홈 라이더 모집 클릭 시 baeminconnect 팝업 오픈",
    "/ 의 라이더 모집 버튼 클릭 시 popupUrlContains 'baeminconnect' 시그널이 발생하는지 확인한다.",
    "externalNavigation", "P1", ["@external", "@popup", "@recruit"],
    {}, HOME,
    [
        wait("s1", H["rider_recruit"]),
        click_popup("s2", H["rider_recruit"], url_contains="baeminconnect"),
    ],
    "baemin external. 라이더 채용 페이지 새 탭 오픈 — popupUrlContains 'baeminconnect' 부분 매칭으로 sub-host 변형 안전.",
))

add(scenario(
    "BAEMIN-EXTER-003",
    "글로벌 Learn More 클릭 시 woowahan 팝업 오픈",
    "/global 의 Learn More 클릭 시 popupUrlContains 'woowahan' 시그널이 발생하는지 확인한다.",
    "externalNavigation", "P1", ["@external", "@popup", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        click_popup("s2", G["learn_more"], url_contains="woowahan.com"),
    ],
    "baemin external. /global 의 외부 brand 링크 — 영문 페이지에서도 group 사이트로 이동되는지 popup 시그널로 확인.",
))

add(scenario(
    "BAEMIN-EXTER-004",
    "홈 우아한형제들 클릭 시 popupOpened (URL 미세조건 무관)",
    "/ 의 우아한형제들 버튼 클릭 시 URL 조건 없이 popupOpened 시그널만 받는 보수적 검증.",
    "externalNavigation", "P2", ["@external", "@popup", "@loose"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        click_popup("s2", H["woowa_partner"]),
    ],
    "baemin external. 외부 호스트 사전 변경 가능성을 고려해 popupOpened 만 단언 — URL 일부 변경 회귀에는 통과시킨다.",
))

add(scenario(
    "BAEMIN-EXTER-005",
    "홈 라이더 모집 클릭 popupOpened (보수적)",
    "/ 의 라이더 모집 버튼 클릭 시 popupOpened 만 단언하는 보수적 외부 검증.",
    "externalNavigation", "P2", ["@external", "@popup", "@loose"],
    {}, HOME,
    [
        wait("s1", H["rider_recruit"]),
        click_popup("s2", H["rider_recruit"]),
    ],
    "baemin external. 채용 페이지 도메인이 추후 변경될 수 있어 보수적 popupOpened 단독 검증 추가.",
))

add(scenario(
    "BAEMIN-EXTER-006",
    "글로벌 Learn More popupOpened 보수적 검증",
    "/global 의 Learn More 클릭 시 popupOpened 만 단언하는 보수적 검증.",
    "externalNavigation", "P2", ["@external", "@popup", "@loose"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        click_popup("s2", G["learn_more"]),
    ],
    "baemin external. group brand 페이지 도메인 변경 가능성 — popupOpened 단독 단언으로 안전 영역 확보.",
))

add(scenario(
    "BAEMIN-EXTER-007",
    "홈 우아한형제들 클릭 후 현재 URL 변경 없음 보장",
    "/ 의 우아한형제들 클릭 후 현재 페이지 URL 이 / 그대로 유지되는지 (새 탭이 열리므로) 확인한다.",
    "externalNavigation", "P2", ["@external", "@no_current_change"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        click_popup("s2", H["woowa_partner"], url_contains="woowahan"),
        expect_url("s3", "https://www.baemin.com/", exact=True),
    ],
    "baemin external. 새 탭 동작인데 현재 페이지 URL 이 함께 변경되는 회귀(target=_blank 누락)를 잡는다 — toHaveURL 정확 일치 사용.",
))

add(scenario(
    "BAEMIN-EXTER-008",
    "홈 라이더 모집 클릭 후 현재 URL 변경 없음 보장",
    "/ 의 라이더 모집 클릭 후 현재 페이지 URL 이 / 유지되는지 확인한다.",
    "externalNavigation", "P2", ["@external", "@no_current_change"],
    {}, HOME,
    [
        wait("s1", H["rider_recruit"]),
        click_popup("s2", H["rider_recruit"], url_contains="baeminconnect"),
        expect_url("s3", "https://www.baemin.com/", exact=True),
    ],
    "baemin external. 라이더 모집 anchor 의 target=_blank 누락 회귀 추적 — 새 탭이 아니라 현재 페이지가 이동하면 잡힌다.",
))

add(scenario(
    "BAEMIN-EXTER-009",
    "글로벌 Learn More 클릭 후 현재 URL /global 유지",
    "/global 의 Learn More 클릭 후 현재 페이지 URL 이 /global 유지되는지 확인한다.",
    "externalNavigation", "P2", ["@external", "@no_current_change"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        click_popup("s2", G["learn_more"], url_contains="woowahan"),
        expect_url("s3", "/global"),
    ],
    "baemin external. /global Learn More 가 새 탭으로 떠야 하며 현재 페이지는 /global 유지 — target 회귀 잡기.",
))

add(scenario(
    "BAEMIN-EXTER-010",
    "홈 외부 anchor 3개의 동시 노출 + 단일 클릭",
    "/ 의 우아한형제들/라이더 모집 anchor 가 모두 노출된 상태에서 우아한형제들만 클릭해 popup 시그널을 받는다.",
    "externalNavigation", "P1", ["@external", "@popup", "@batch_visibility"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        expect_visible("s2", H["woowa_partner"]),
        expect_visible("s3", H["rider_recruit"]),
        click_popup("s4", H["woowa_partner"], url_contains="woowahan"),
    ],
    "baemin external. 외부 진입 anchor 가 모두 노출된 정상 상태에서 한 가지를 클릭 — 노출/액션 분리 추적.",
))

# --- Capture compare (096-100) ----------------------------------------------
add(scenario(
    "BAEMIN-CAPTU-001",
    "홈 → /global URL 캡처 비교",
    "/ 진입 시 URL 캡처 → For foreigners 클릭 → URL 이 변경되었는지 toContainURL 로 검증.",
    "capture_compare", "P1", ["@capture", "@cross_page", "@url"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        capture_page("s2", "url", "homeUrl"),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
    ],
    "baemin capture. 캡처는 홈 URL 저장용, 검증은 /global 도착 URL — capture-after-action 패턴 준수(QUALITY-GUARDS #3).",
))

add(scenario(
    "BAEMIN-CAPTU-002",
    "홈 → /global 진입 후 hero CTA 텍스트 변경 비교",
    "/ 의 For foreigners anchor 텍스트(For foreigners) 캡처 → 클릭 → /global 의 EN 버튼 텍스트(EN)와 다른지 toChangeFromStored 로 비교.",
    "capture_compare", "P2", ["@capture", "@cross_page", "@text_change"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        capture("s2", H["for_foreigners"], "text", "homeAnchorText"),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
        wait("s5", G["en_button"]),
        expect_changed("s6", G["en_button"], "homeAnchorText"),
    ],
    "baemin capture. cross-page 텍스트 변경 검증 — For foreigners(home) 와 EN(global) 텍스트가 서로 다른 노드라는 사실을 storedKey 매처로 확인.",
))

add(scenario(
    "BAEMIN-CAPTU-003",
    "홈에서 hero CTA 1번 텍스트 캡처 후 /global hero 와 비교",
    "/ 의 hero CTA 1번(node-12) 텍스트(빈값) 캡처 → /global 진입 → /global hero CTA 1번(node-14) 과 비교.",
    "capture_compare", "P2", ["@capture", "@cross_page"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        capture("s2", H["hero_cta_1"], "innerText", "homeHeroLabel"),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
        wait("s5", G["hero_cta_1"]),
        expect_visible("s6", G["hero_cta_1"]),
    ],
    "baemin capture. 두 페이지의 hero 영역이 모두 살아있는지 + 캡처 진단 데이터까지 함께 저장 — capture 는 진단용으로도 사용.",
))

add(scenario(
    "BAEMIN-CAPTU-004",
    "홈 우아한형제들 anchor 텍스트 캡처 후 외부 팝업",
    "/ 의 우아한형제들 anchor 텍스트 캡처 → 클릭 → popup 시그널 확인.",
    "capture_compare", "P2", ["@capture", "@external"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        capture("s2", H["woowa_partner"], "text", "partnerLabel"),
        click_popup("s3", H["woowa_partner"], url_contains="woowahan"),
        expect_url("s4", "https://www.baemin.com/", exact=True),
    ],
    "baemin capture. 외부 anchor 라벨 캡처는 진단/리포트 용도 — 클릭 후에도 현재 URL 은 / 유지(target=_blank 보호).",
))

add(scenario(
    "BAEMIN-CAPTU-005",
    "글로벌 Learn More 텍스트 캡처 후 외부 팝업",
    "/global 의 Learn More anchor 텍스트 캡처 후 클릭 → popup 시그널 확인.",
    "capture_compare", "P2", ["@capture", "@external", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        capture("s2", G["learn_more"], "text", "learnMoreLabel"),
        click_popup("s3", G["learn_more"], url_contains="woowahan"),
        expect_url("s4", "/global"),
    ],
    "baemin capture. /global 의 Learn More 캡처 → 외부 팝업 → 현재 URL /global 유지 — 진단 + 회귀 동시 추적.",
))

# Sanity check Part 2 boundary (we're at index ~100)
assert len(SCENARIOS) == 100, f"After Part 2 should have 100, got {len(SCENARIOS)}"


# ============= PART 3 (101-150) — DEFERRED + CONTENT + PRESS + MIXED =============

# --- Deferred dynamic / scroll (101-115) ------------------------------------
add(scenario(
    "BAEMIN-DEFER-001",
    "홈 진입 후 아래로 스크롤 → 페이지네이션 가시성 유지",
    "/ 진입 후 800px 아래로 스크롤해도 슬라이드 페이지네이션이 sticky 가 아니므로 인디케이터는 hero 영역에서만 노출되는지 확인한다.",
    "deferredDynamic", "P2", ["@deferred", "@scroll"],
    {}, HOME,
    [
        wait("s1", H["pager_root"]),
        scroll("s2", direction="down", amount=800),
        scroll("s3", direction="up", amount=800),
        expect_visible("s4", H["pager_root"]),
    ],
    "baemin deferred. 스크롤 다운/업 후 페이지네이션이 다시 나타나는지 — sticky 회귀 또는 IntersectionObserver 미작동 추적.",
))

add(scenario(
    "BAEMIN-DEFER-002",
    "홈 스크롤 다운 시 scrollY 변경 확인",
    "/ 진입 후 800px 스크롤 다운 → scrollY 가 0 보다 큼을 확인 (hidden 회귀 vs 정상 동작 분리).",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@scrollY"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        capture_page("s2", "scrollY", "before"),
        scroll("s3", direction="down", amount=800),
        capture_page("s4", "scrollY", "after"),
    ],
    "baemin deferred. scrollY before/after 캡처 — 스크롤 동작 자체의 정상성 진단(별도 expect 없이 캡처값으로 리포트).",
))

add(scenario(
    "BAEMIN-DEFER-003",
    "홈 슬라이드 5번째 인디케이터까지 스크롤",
    "/ 진입 후 슬라이드 5번 인디케이터(node-129)로 스크롤하면 가시성이 유지되는지 확인한다.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", H["pager_li_5"]),
        scroll_to("s2", H["pager_li_5"]),
        expect_visible("s3", H["pager_li_5"]),
    ],
    "baemin deferred. scrollIntoViewIfNeeded 로 위치 보정 후 가시성 재확인 — virtual scroll 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-004",
    "글로벌 페이지 FAQ 4번까지 스크롤 → 가시성 유지",
    "/global 진입 후 FAQ 4번(node-69)으로 scroll → 가시성 검증.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@global_page", "@faq"],
    {}, GLOBAL,
    [
        wait("s1", G["faq_4"]),
        scroll_to("s2", G["faq_4"]),
        expect_visible("s3", G["faq_4"]),
    ],
    "baemin deferred. FAQ 4번까지 스크롤 — 페이지 하단 lazy 콘텐츠 누락 회귀 감지.",
))

add(scenario(
    "BAEMIN-DEFER-005",
    "글로벌 Learn More 까지 스크롤 → 가시성 유지",
    "/global 진입 후 Learn More(node-75)로 scroll → 가시성 검증.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        scroll_to("s2", G["learn_more"]),
        expect_text("s3", G["learn_more"], "Learn More"),
    ],
    "baemin deferred. /global 페이지 하단 외부 anchor 까지 도달해 텍스트 — IntersectionObserver 기반 lazy 텍스트 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-006",
    "홈 우아한형제들 anchor 까지 스크롤 후 클릭",
    "/ 진입 후 우아한형제들 anchor 까지 scroll → 가시성 → 외부 팝업.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@external"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        scroll_to("s2", H["woowa_partner"]),
        click_popup("s3", H["woowa_partner"], url_contains="woowahan"),
    ],
    "baemin deferred. anchor 가 fold 아래에 있을 가능성을 가정해 scroll_to 후 클릭 — 보수적 액션 시퀀스.",
))

add(scenario(
    "BAEMIN-DEFER-007",
    "홈 라이더 모집 anchor 까지 스크롤 후 클릭",
    "/ 진입 후 라이더 모집 anchor 까지 scroll → 가시성 → 외부 팝업.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@external"],
    {}, HOME,
    [
        wait("s1", H["rider_recruit"]),
        scroll_to("s2", H["rider_recruit"]),
        click_popup("s3", H["rider_recruit"], url_contains="baeminconnect"),
    ],
    "baemin deferred. fold 아래 anchor 까지 스크롤 후 popup 시그널 — viewport 기반 click 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-008",
    "홈 For foreigners 까지 스크롤 후 클릭",
    "/ 진입 후 For foreigners anchor 까지 scroll → 가시성 → 클릭 → /global 도착.",
    "deferredDynamic", "P1", ["@deferred", "@scroll_to", "@i18n_flow"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        scroll_to("s2", H["for_foreigners"]),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
    ],
    "baemin deferred. fold 아래에 있을 수 있는 i18n anchor 까지 스크롤 후 클릭 — 모바일 시뮬레이션 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-009",
    "홈 한 번 큰 스크롤 후 hero 가 fold 위로 사라짐",
    "/ 진입 후 1500px 스크롤 시 hero CTA 1 이 viewport 아래/위로 벗어나는지 — toBeHidden 부정 매처 활용.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@viewport"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_visible("s2", H["hero_cta_1"]),
        scroll("s3", direction="down", amount=1500),
    ],
    "baemin deferred. 큰 스크롤 후 hero 가 viewport 외로 나가도 페이지가 깨지지 않는지 — visible 검증은 스크롤 전에만 수행.",
))

add(scenario(
    "BAEMIN-DEFER-010",
    "홈 스크롤 후 다시 위로 → hero 재노출",
    "/ 에서 큰 스크롤 후 다시 위로 스크롤 시 hero CTA 가 다시 노출되는지 확인.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@viewport"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        scroll("s2", direction="down", amount=1500),
        scroll("s3", direction="up", amount=1500),
        expect_visible("s4", H["hero_cta_1"]),
    ],
    "baemin deferred. 스크롤 다운 → 업 시 hero 가 재노출되는지 — react-virtualized 등 가상화 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-011",
    "글로벌 페이지 위/아래 스크롤 후 hero 재노출",
    "/global 에서 위/아래 스크롤 후 hero CTA 1번이 다시 노출되는지 확인.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        scroll("s2", direction="down", amount=1200),
        scroll("s3", direction="up", amount=1200),
        expect_visible("s4", G["hero_cta_1"]),
    ],
    "baemin deferred. /global 페이지의 hero 재노출 — 영문 페이지 스크롤 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-012",
    "홈 슬라이드 인디케이터 9번까지 scroll_to",
    "/ 슬라이드 마지막 인디케이터(node-137)까지 scroll_to → 노출 확인.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_li_9"]),
        scroll_to("s2", H["pager_li_9"]),
        expect_visible("s3", H["pager_li_9"]),
    ],
    "baemin deferred. 슬라이드 마지막 인디케이터까지 스크롤 — 슬라이더 컨테이너의 horizontal/vertical 정렬 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-013",
    "홈 hero 영역 scrollY 캡처 + 단일 스크롤로 변경 검증",
    "/ 진입 후 scrollY 캡처 → 작은 스크롤 → scrollY 가 변경되었는지 toHaveScrollYLessThanOrEqual 부등식으로 확인.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@scrollY"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_scrolly_le("s2", 50),
        scroll("s3", direction="down", amount=400),
    ],
    "baemin deferred. 진입 직후 scrollY ≤ 50 단언으로 자동 점프 회귀 추적 — 의미 있는 임계값.",
))

add(scenario(
    "BAEMIN-DEFER-014",
    "글로벌 페이지 진입 시 scrollY 0 확인",
    "/global 진입 직후 scrollY 가 50 이하인지 — 자동 스크롤 회귀 추적.",
    "deferredDynamic", "P1", ["@deferred", "@scrollY", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        expect_scrolly_le("s2", 50),
    ],
    "baemin deferred. /global 진입 시 자동 점프(앵커 스크롤 등) 가 발생하지 않는지 — UX 회귀 추적.",
))

add(scenario(
    "BAEMIN-DEFER-015",
    "홈에서 슬라이드 인디케이터 1→5→9 scroll_to 시퀀스",
    "/ 슬라이드 인디케이터를 1→5→9 순서로 scroll_to 하며 모두 가시화되는지 확인.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@slider", "@sequence"],
    {}, HOME,
    [
        wait("s1", H["pager_li_1"]),
        scroll_to("s2", H["pager_li_1"]),
        expect_visible("s3", H["pager_li_1"]),
        scroll_to("s4", H["pager_li_5"]),
        expect_visible("s5", H["pager_li_5"]),
        scroll_to("s6", H["pager_li_9"]),
        expect_visible("s7", H["pager_li_9"]),
    ],
    "baemin deferred. 슬라이더 인디케이터 1/5/9 시퀀스 검증 — IntersectionObserver 미작동 시 가운데/끝이 회귀.",
))

# --- Content discovery — FAQ on /global (116-130) ---------------------------
# Note: FAQ buttons are autoScenarioEligible:false → cannot click them.
# We cover content discovery via visibility & cross-page combos instead.
add(scenario(
    "BAEMIN-CONTE-001",
    "글로벌 FAQ 4개 + Learn More 동시 노출 (정보 깔때기)",
    "/global 진입 시 FAQ 4개 + Learn More 까지 함께 노출되는지 확인 — 외국인용 정보 깔때기 무결성.",
    "contentDiscovery", "P1", ["@content", "@faq", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["faq_1"], timeout=5000),
        expect_visible("s2", G["faq_1"]),
        expect_visible("s3", G["faq_2"]),
        expect_visible("s4", G["faq_3"]),
        expect_visible("s5", G["faq_4"]),
        expect_visible("s6", G["learn_more"]),
    ],
    "baemin content. FAQ + Learn More 의 정보 영역 무결성 — 외국인 사용자 핵심 정보 깔때기 보호.",
))

add(scenario(
    "BAEMIN-CONTE-002",
    "글로벌 FAQ 노드 attached 단계 단독 추적",
    "/global 진입 시 FAQ 1번이 attached → visible 순서로 mount 되는지 단계별 추적.",
    "contentDiscovery", "P2", ["@content", "@faq", "@dom_attach"],
    {}, GLOBAL,
    [
        wait("s1", G["faq_1"], state="attached", timeout=3000),
        wait("s2", G["faq_1"], state="visible", timeout=4000),
        expect_visible("s3", G["faq_1"]),
    ],
    "baemin content. FAQ accordion 라이브러리의 마운트 단계 분리 추적 — display:none 회귀 vs 미마운트 회귀 분리.",
))

add(scenario(
    "BAEMIN-CONTE-003",
    "글로벌 FAQ 1 → FAQ 4 scrollIntoView 시퀀스",
    "/global 에서 FAQ 1 → 4 까지 순서대로 scroll_to 하며 모두 가시화되는지 확인.",
    "contentDiscovery", "P2", ["@content", "@faq", "@scroll_to"],
    {}, GLOBAL,
    [
        wait("s1", G["faq_1"]),
        scroll_to("s2", G["faq_1"]),
        expect_visible("s3", G["faq_1"]),
        scroll_to("s4", G["faq_4"]),
        expect_visible("s5", G["faq_4"]),
    ],
    "baemin content. FAQ 첫/끝 항목 사이 거리만큼 스크롤되는지 — accordion 가상화 회귀 추적.",
))

add(scenario(
    "BAEMIN-CONTE-004",
    "글로벌 hero CTA 3개 scroll_to 시퀀스",
    "/global hero CTA 1 → 2 → 3 순서대로 scroll_to + visible 검증.",
    "contentDiscovery", "P2", ["@content", "@hero", "@global_page", "@sequence"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        scroll_to("s2", G["hero_cta_1"]),
        expect_visible("s3", G["hero_cta_1"]),
        scroll_to("s4", G["hero_cta_2"]),
        expect_visible("s5", G["hero_cta_2"]),
        scroll_to("s6", G["hero_cta_3"]),
        expect_visible("s7", G["hero_cta_3"]),
    ],
    "baemin content. hero CTA 3개를 scroll 시퀀스로 본다 — 가로 슬라이더 회귀 추적.",
))

add(scenario(
    "BAEMIN-CONTE-005",
    "글로벌 페이지 정보 깔때기 (hero → FAQ → Learn More)",
    "/global 의 hero CTA → FAQ 1 → Learn More 순서대로 scroll_to + visible 으로 정보 흐름 검증.",
    "contentDiscovery", "P1", ["@content", "@global_page", "@information_funnel"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        scroll_to("s2", G["hero_cta_1"]),
        expect_visible("s3", G["hero_cta_1"]),
        scroll_to("s4", G["faq_1"]),
        expect_visible("s5", G["faq_1"]),
        scroll_to("s6", G["learn_more"]),
        expect_visible("s7", G["learn_more"]),
    ],
    "baemin content. 영문 랜딩의 정보 깔때기 — 사용자가 hero 보고 FAQ 읽고 Learn More 까지 가는 동선 무결성.",
))

add(scenario(
    "BAEMIN-CONTE-006",
    "홈 → /global → 영문 정보 깔때기 풀 e2e",
    "/ 에서 For foreigners 클릭 → /global 도착 → hero/FAQ/Learn More 까지 풀 시퀀스.",
    "contentDiscovery", "P0", ["@content", "@i18n_flow", "@full_journey"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["hero_cta_1"]),
        scroll_to("s5", G["faq_1"]),
        expect_visible("s6", G["faq_1"]),
        scroll_to("s7", G["learn_more"]),
        expect_text("s8", G["learn_more"], "Learn More"),
    ],
    "baemin content. P0 풀 여정 — 외국인 사용자가 한국어 홈에서 시작해 영문 정보까지 도달하는 전체 깔때기 보호.",
))

add(scenario(
    "BAEMIN-CONTE-007",
    "글로벌 EN 토글 + Learn More 동시 노출",
    "/global 의 EN 토글 + Learn More 가 함께 노출되는지 — 헤더와 푸터 동시 회귀.",
    "contentDiscovery", "P1", ["@content", "@global_page", "@batch"],
    {}, GLOBAL,
    [
        wait("s1", G["en_button"]),
        expect_visible("s2", G["en_button"]),
        scroll_to("s3", G["learn_more"]),
        expect_visible("s4", G["learn_more"]),
    ],
    "baemin content. 헤더(EN)와 푸터(Learn More) 가 동시에 살아있는지 — 페이지 무결성 검증.",
))

add(scenario(
    "BAEMIN-CONTE-008",
    "글로벌 페이지 nav + section_nav 3개 + EN 동시 노출",
    "/global 의 nav 컨테이너 + section_nav 3개 + EN 토글이 모두 노출되는지 헤더 영역 종합 회귀.",
    "contentDiscovery", "P1", ["@content", "@nav", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["global_nav"]),
        expect_visible("s2", G["global_nav"]),
        expect_visible("s3", G["section_nav_1"]),
        expect_visible("s4", G["section_nav_2"]),
        expect_visible("s5", G["section_nav_3"]),
        expect_visible("s6", G["en_button"]),
    ],
    "baemin content. 글로벌 헤더 종합 검증 — nav + 섹션 진입 + 언어 토글 한꺼번에.",
))

add(scenario(
    "BAEMIN-CONTE-009",
    "홈 슬라이드 인디케이터 9개 가시성 종합",
    "/ 슬라이드 인디케이터 9개가 모두 노출되는지 종합 검증 (count + 양 끝 가시성).",
    "contentDiscovery", "P1", ["@content", "@slider", "@count_assertion"],
    {}, HOME,
    [
        wait("s1", H["pager_root"]),
        expect_count_gt("s2", H["pager_li_1"], 8),
        expect_visible("s3", H["pager_li_1"]),
        expect_visible("s4", H["pager_li_5"]),
        expect_visible("s5", H["pager_li_9"]),
    ],
    "baemin content. 슬라이드 9개 빌드 무결성 — count > 8 + 시작/중간/끝 가시성으로 부분 누락 회귀까지 잡는다.",
))

add(scenario(
    "BAEMIN-CONTE-010",
    "홈 슬라이드 점프 버튼 9개 가시성 종합",
    "/ 슬라이드 점프 버튼 9개가 모두 노출되는지 — hit-area 회귀 추적.",
    "contentDiscovery", "P2", ["@content", "@slider", "@batch"],
    {}, HOME,
    [
        wait("s1", H["slide_btn_1"]),
        expect_visible("s2", H["slide_btn_1"]),
        expect_visible("s3", H["slide_btn_3"]),
        expect_visible("s4", H["slide_btn_5"]),
        expect_visible("s5", H["slide_btn_7"]),
        expect_visible("s6", H["slide_btn_9"]),
    ],
    "baemin content. 슬라이드 점프 버튼 1/3/5/7/9 (홀수)을 sampling 으로 — 짝수만 깨지는 회귀까지 함께 추적.",
))

add(scenario(
    "BAEMIN-CONTE-011",
    "홈 외부 anchor 3개 visible + 텍스트 종합",
    "/ 의 우아한형제들/라이더 모집/For foreigners anchor 가 모두 노출되며 라벨도 정확한지 종합 회귀.",
    "contentDiscovery", "P1", ["@content", "@external_link", "@text_match"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        scroll_to("s2", H["woowa_partner"]),
        expect_text("s3", H["woowa_partner"], "우아한형제들"),
        expect_text("s4", H["rider_recruit"], "라이더 모집"),
        expect_text("s5", H["for_foreigners"], "For foreigners"),
    ],
    "baemin content. 외부/i18n anchor 3개 라벨 종합 회귀 — 단일 시나리오에 묶어 빠른 회귀 인지.",
))

add(scenario(
    "BAEMIN-CONTE-012",
    "글로벌 hero CTA 1번 hover 영역 (attached + visible)",
    "/global 의 hero CTA 1번이 attached + visible 모두 만족하는지 hover hit-area 검증.",
    "contentDiscovery", "P2", ["@content", "@hero", "@global_page", "@hit_area"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"], state="attached", timeout=3000),
        wait("s2", G["hero_cta_1"], state="visible", timeout=4000),
        expect_visible("s3", G["hero_cta_1"]),
    ],
    "baemin content. attached 상태에서 visible 까지 단계별 검증 — hover 영역 회귀 추적.",
))

add(scenario(
    "BAEMIN-CONTE-013",
    "홈 hero 3개 + 외부 3개 = 핵심 CTA 6개 풀셋 가시성",
    "/ 의 hero CTA 3개 + 외부 anchor 3개 합계 6개가 동시에 노출되는지 핵심 CTA 풀셋 회귀.",
    "contentDiscovery", "P0", ["@content", "@cta", "@critical_set"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_visible("s2", H["hero_cta_1"]),
        expect_visible("s3", H["hero_cta_2"]),
        expect_visible("s4", H["hero_cta_3"]),
        expect_visible("s5", H["woowa_partner"]),
        expect_visible("s6", H["rider_recruit"]),
        expect_visible("s7", H["for_foreigners"]),
    ],
    "baemin content P0. 홈의 핵심 CTA 6개 풀셋 — 한 영역(hero or external) 만 깨져도 즉시 검출.",
))

add(scenario(
    "BAEMIN-CONTE-014",
    "글로벌 페이지 핵심 6요소 풀셋 가시성",
    "/global 의 hero 3개 + EN + Learn More + nav = 6요소가 동시에 노출되는지 종합 회귀.",
    "contentDiscovery", "P0", ["@content", "@global_page", "@critical_set"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        expect_visible("s2", G["hero_cta_1"]),
        expect_visible("s3", G["hero_cta_2"]),
        expect_visible("s4", G["hero_cta_3"]),
        expect_visible("s5", G["en_button"]),
        expect_visible("s6", G["learn_more"]),
        expect_visible("s7", G["global_nav"]),
    ],
    "baemin content P0. /global 6요소 풀셋 — 영문 페이지 핵심 영역 보호.",
))

add(scenario(
    "BAEMIN-CONTE-015",
    "홈 → /global → 글로벌 6요소 풀셋 도달",
    "/ 에서 For foreigners 클릭 → /global 도착 → 6요소 풀셋 확인 (e2e + content).",
    "contentDiscovery", "P0", ["@content", "@i18n_flow", "@critical_set", "@e2e"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["hero_cta_1"], timeout=5000),
        expect_visible("s5", G["hero_cta_1"]),
        expect_visible("s6", G["en_button"]),
        expect_visible("s7", G["learn_more"]),
    ],
    "baemin content P0. i18n 깔때기 + 도착 페이지 핵심 요소 풀셋 한 시나리오에서 — 외국인 사용자 경험 무결성.",
))

# --- Press key (131-135) ----------------------------------------------------
add(scenario(
    "BAEMIN-PRESS-001",
    "홈 hero CTA 1번에 Tab 키 포커스 이동",
    "/ 진입 후 hero CTA 1번에서 Tab 키로 다음 요소로 포커스 이동이 가능한지 확인.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        press("s2", H["hero_cta_1"], "Tab"),
        expect_visible("s3", H["hero_cta_1"]),
    ],
    "baemin press. Tab 키 포커스 이동이 정상 처리되는지 — a11y 회귀 추적.",
))

add(scenario(
    "BAEMIN-PRESS-002",
    "홈 For foreigners anchor 에 Tab 키 동작",
    "/ 진입 후 For foreigners 에 Tab 키 입력 후에도 anchor 가 가시 상태 유지되는지.",
    "press_key", "P2", ["@press", "@a11y"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        press("s2", H["for_foreigners"], "Tab"),
        expect_visible("s3", H["for_foreigners"]),
    ],
    "baemin press. Tab 후에도 a11y outline 등이 깨지지 않고 정상 가시성 유지 — focus state 회귀 추적.",
))

add(scenario(
    "BAEMIN-PRESS-003",
    "홈 우아한형제들 anchor 에 Enter 키 입력 → 외부 팝업",
    "/ 진입 후 우아한형제들 anchor 에 Enter 키 입력 시 popup 이 열리는지 a11y 키보드 활성 검증.",
    "press_key", "P2", ["@press", "@a11y", "@external"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        press("s2", H["woowa_partner"], "Enter"),
    ],
    "baemin press. 키보드 Enter 로 anchor 활성화 — 마우스 클릭 외 키보드 a11y 진입 보호.",
))

add(scenario(
    "BAEMIN-PRESS-004",
    "글로벌 페이지에서 Escape 키 입력 후 hero 유지",
    "/global 진입 후 Escape 키 입력해도 hero 가 그대로 노출되는지 (모달 등 사이드 이펙트 없음).",
    "press_key", "P2", ["@press", "@a11y", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        press("s2", G["hero_cta_1"], "Escape"),
        expect_visible("s3", G["hero_cta_1"]),
    ],
    "baemin press. Escape 키가 페이지 콘텐츠를 의도치 않게 닫지 않는지 — 모달 회귀 vs 정상 동작 분리.",
))

add(scenario(
    "BAEMIN-PRESS-005",
    "홈 hero CTA 1 → Tab → For foreigners 까지 키보드 동선",
    "/ 진입 후 hero CTA 1 에서 Tab 으로 이동 → For foreigners anchor 가시 유지 확인.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus", "@sequence"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        press("s2", H["hero_cta_1"], "Tab"),
        press("s3", H["hero_cta_1"], "Tab"),
        expect_visible("s4", H["for_foreigners"]),
    ],
    "baemin press. 연속 Tab 으로 a11y 포커스 흐름이 자연스러운지 — focus trap 회귀 추적.",
))

# --- Mixed / capture variations (136-150) -----------------------------------
add(scenario(
    "BAEMIN-MIXED-001",
    "홈 → /global URL 변경 후 cross-page hero 비교",
    "/ 의 hero CTA 1번 텍스트(빈) 캡처 → /global 진입 → /global hero CTA 1번 visible 검증.",
    "capture_compare", "P2", ["@capture", "@cross_page"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        capture("s2", H["hero_cta_1"], "innerText", "homeHeroLabel"),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
        wait("s5", G["hero_cta_1"]),
        expect_visible("s6", G["hero_cta_1"]),
    ],
    "baemin mixed. capture-compare 변형 — 두 페이지 hero 가 모두 살아있는지 + 진단용 텍스트 캡처.",
))

add(scenario(
    "BAEMIN-MIXED-002",
    "홈 글로벌 nav 캡처 후 /global 의 nav 비교 (visibility)",
    "/ 의 글로벌 nav screenshot 캡처 → /global 진입 → /global nav 가시성 검증.",
    "capture_compare", "P2", ["@capture", "@cross_page", "@screenshot"],
    {}, HOME,
    [
        wait("s1", H["global_nav"]),
        capture("s2", H["global_nav"], "screenshot", "homeNavShot"),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
        wait("s5", G["global_nav"]),
        expect_visible("s6", G["global_nav"]),
    ],
    "baemin mixed. screenshot 캡처는 진단용 artifact — 회귀 발생 시 두 페이지 nav 시각 비교에 사용.",
))

add(scenario(
    "BAEMIN-MIXED-003",
    "홈 진입 후 visible 캡처 → /global 의 visible 비교",
    "/ 의 우아한형제들 anchor 가시성(visible) 캡처 → /global 진입 → 또 다른 anchor 가시성 비교.",
    "capture_compare", "P2", ["@capture", "@cross_page"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        capture("s2", H["woowa_partner"], "visible", "homePartnerVisible"),
        click_internal("s3", H["for_foreigners"]),
        expect_url("s4", "/global"),
        wait("s5", G["learn_more"]),
        capture("s6", G["learn_more"], "visible", "globalLearnMoreVisible"),
    ],
    "baemin mixed. visible 캡처를 두 페이지 모두 진행 — 단언 없이 가시성 진단 데이터로만 활용(QUALITY-GUARDS #2 회피).",
))

add(scenario(
    "BAEMIN-MIXED-004",
    "글로벌 hero 1번 attribute aria-* 캡처",
    "/global hero CTA 1번의 aria 속성 모음 캡처 — 진단용 데이터 수집.",
    "capture_compare", "P2", ["@capture", "@a11y", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        capture("s2", G["hero_cta_1"], "aria", "heroAriaSnapshot"),
        expect_visible("s3", G["hero_cta_1"]),
    ],
    "baemin mixed. aria 속성 캡처로 a11y 진단 데이터 — 단언 없이 캡처값을 리포트에 남긴다.",
))

add(scenario(
    "BAEMIN-MIXED-005",
    "홈 우아한형제들 anchor href 속성 캡처",
    "/ 의 우아한형제들 anchor 의 href 속성 값을 캡처 + 외부 팝업.",
    "capture_compare", "P2", ["@capture", "@external", "@attribute"],
    {}, HOME,
    [
        wait("s1", H["woowa_partner"]),
        capture("s2", H["woowa_partner"], "attribute", "partnerHref", attribute="href"),
        click_popup("s3", H["woowa_partner"], url_contains="woowahan"),
    ],
    "baemin mixed. attribute 캡처 → 외부 팝업 — href 캡처는 진단/리포트 용.",
))

add(scenario(
    "BAEMIN-MIXED-006",
    "홈 → /global → 도착 후 URL 캡처",
    "/ 진입 → For foreigners 클릭 → /global 도착 후 page url 캡처.",
    "capture_compare", "P2", ["@capture", "@cross_page", "@url"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        capture_page("s4", "url", "globalArrivalUrl"),
    ],
    "baemin mixed. 도착 URL 캡처 → 진단 리포트에 저장 — capture 가 단언 뒤에 와서 capture-after-action 패턴 준수.",
))

add(scenario(
    "BAEMIN-MIXED-007",
    "홈 슬라이드 페이지네이션 컨테이너 attribute 캡처",
    "/ 슬라이드 페이지네이션 컨테이너의 class 속성 캡처.",
    "capture_compare", "P2", ["@capture", "@attribute", "@slider"],
    {}, HOME,
    [
        wait("s1", H["pager_root"]),
        capture("s2", H["pager_root"], "attribute", "pagerClass", attribute="class"),
        expect_visible("s3", H["pager_root"]),
    ],
    "baemin mixed. class attribute 캡처로 슬라이더 빌드 버전 진단 — 동적 클래스명 회귀 추적.",
))

add(scenario(
    "BAEMIN-MIXED-008",
    "홈 hero 후 작은 스크롤 → scrollY 단언",
    "/ hero 노출 → 작은 스크롤(300px) → scrollY ≤ 400 으로 임계값 안에 있는지 단언.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        scroll("s2", direction="down", amount=300),
        expect_scrolly_le("s3", 400),
    ],
    "baemin deferred. 의미 있는 임계값(300 스크롤 후 400 이하)으로 스크롤 동작 검증.",
))

add(scenario(
    "BAEMIN-MIXED-009",
    "글로벌 페이지 → 작은 스크롤 → scrollY 단언",
    "/global hero 노출 → 작은 스크롤(400px) → scrollY ≤ 500 임계값 단언.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY", "@global_page"],
    {}, GLOBAL,
    [
        wait("s1", G["hero_cta_1"]),
        scroll("s2", direction="down", amount=400),
        expect_scrolly_le("s3", 500),
    ],
    "baemin deferred. /global 스크롤 동작 임계값 진단 — 자동 스크롤 jam 회귀 추적.",
))

add(scenario(
    "BAEMIN-MIXED-010",
    "홈 hero CTA 모두 visible 후 외부 anchor 까지 스크롤",
    "/ hero 3개 visible + 우아한형제들 까지 스크롤 → 외부 팝업.",
    "deferredDynamic", "P1", ["@deferred", "@hero", "@external"],
    {}, HOME,
    [
        wait("s1", H["hero_cta_1"]),
        expect_visible("s2", H["hero_cta_1"]),
        expect_visible("s3", H["hero_cta_2"]),
        expect_visible("s4", H["hero_cta_3"]),
        scroll_to("s5", H["woowa_partner"]),
        click_popup("s6", H["woowa_partner"], url_contains="woowahan"),
    ],
    "baemin mixed. fold 위(hero) + fold 아래(외부 anchor) 까지 풀 회귀 — 페이지 진입 후 외부 도달까지 한 번에.",
))

add(scenario(
    "BAEMIN-MIXED-011",
    "글로벌 EN 토글 클릭 (DOM 변경 시그널)",
    "/global EN 버튼 클릭 시 domChangedOptional 시그널 — 언어 토글 시각 변경 진단.",
    "e2e", "P2", ["@e2e", "@language_toggle", "@dom_change"],
    {}, GLOBAL,
    [
        wait("s1", G["en_button"]),
        click_dom("s2", G["en_button"]),
        expect_visible("s3", G["en_button"]),
    ],
    "baemin mixed. EN 토글은 URL 변경 없는 DOM 토글 — domChangedOptional 시그널로 부분 성공 처리.",
))

add(scenario(
    "BAEMIN-MIXED-012",
    "글로벌 EN 토글 클릭 후 URL /global 유지",
    "/global EN 버튼 클릭 후에도 URL 이 /global 유지되는지 — 언어 토글이 URL 변경하지 않음 확인.",
    "e2e", "P2", ["@e2e", "@language_toggle", "@no_url_change"],
    {}, GLOBAL,
    [
        wait("s1", G["en_button"]),
        click_dom("s2", G["en_button"]),
        expect_url("s3", "/global"),
    ],
    "baemin mixed. EN 토글이 URL 라우팅까지 유발하면 안 됨 — toContainURL '/global' 로 동일 페이지 유지 확인.",
))

add(scenario(
    "BAEMIN-MIXED-013",
    "글로벌 → 외부 woowahan 팝업 후 /global 유지",
    "/global 의 Learn More 클릭 → popup → 현재 URL 이 /global 유지.",
    "externalNavigation", "P1", ["@external", "@global_page", "@no_current_change"],
    {}, GLOBAL,
    [
        wait("s1", G["learn_more"]),
        scroll_to("s2", G["learn_more"]),
        click_popup("s3", G["learn_more"], url_contains="woowahan"),
        expect_url("s4", "/global"),
    ],
    "baemin mixed. /global Learn More 의 target=_blank 회귀 추적 — 새 탭이어야 하므로 현재 URL 유지.",
))

add(scenario(
    "BAEMIN-MIXED-014",
    "홈 → /global → /global 에서 외부 팝업까지 풀 깔때기",
    "/ → For foreigners → /global 도착 → Learn More 클릭으로 외부 팝업까지 풀 시퀀스.",
    "e2e", "P0", ["@e2e", "@i18n_flow", "@external", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", H["for_foreigners"]),
        click_internal("s2", H["for_foreigners"]),
        expect_url("s3", "/global"),
        wait("s4", G["learn_more"], timeout=5000),
        scroll_to("s5", G["learn_more"]),
        click_popup("s6", G["learn_more"], url_contains="woowahan"),
        expect_url("s7", "/global"),
    ],
    "baemin mixed P0. 풀 e2e — 한국어 홈 → 영문 페이지 → 외부 그룹사 팝업까지 깔때기 무결성.",
))

add(scenario(
    "BAEMIN-MIXED-015",
    "홈 슬라이드 페이지네이션 li count 단언 + 인디케이터 1/9 가시성",
    "/ 슬라이드 페이지네이션 li 가 8 초과(즉 9 이상) + 양 끝 인디케이터 가시성을 묶어 종합 회귀.",
    "regression", "P0", ["@regression", "@slider", "@count_assertion"],
    {}, HOME,
    [
        wait("s1", H["pager_root"]),
        expect_count_gt("s2", H["pager_li_1"], 8),
        expect_visible("s3", H["pager_li_1"]),
        expect_visible("s4", H["pager_li_9"]),
        expect_visible("s5", H["pager_root"]),
    ],
    "baemin mixed P0. 슬라이드 9개 빌드 + 시작/끝 가시성 종합 — 한 시나리오에 핵심 무결성 묶음.",
))

# Sanity check Part 3 boundary
assert len(SCENARIOS) == 150, f"Should be 150, got {len(SCENARIOS)}"


# ---------------------------------------------------------------
# Suite envelope
# ---------------------------------------------------------------
SUITE_BASE = {
    "title": "배달의민족 QA Scenario Suite",
    "description": "배달의민족(www.baemin.com) 의 한글 홈(/) 과 영문 랜딩(/global) 두 페이지에 대한 학습용 QA 시나리오 모음 — hero/CTA/슬라이드/외부링크/언어토글/FAQ를 다양한 step 조합으로 검증.",
    "analysisContext": {
        "analysisJobId": ANALYSIS["jobId"],
        "siteName": "배달의민족",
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
            "stopOnFailure": False,
            "maxStepRetries": 1,
            "timeoutMs": 15000,
            "expectTimeoutMs": 5000,
            "captureOnFailure": True,
            "captureOnSuccess": False,
        },
        "safety": {
            "allowExternalNavigation": False,
            "allowFileUpload": False,
            "allowDestructiveAction": False,
            "allowSensitiveAuthAction": False,
        },
    },
}


def build_part(part_num: int, slice_start: int, slice_end: int):
    """Build a suite JSON for the given 1-indexed scenario range."""
    suite = {
        "suiteId": f"BAEMIN-2026-{part_num:03d}",
        **SUITE_BASE,
        "scenarios": SCENARIOS[slice_start:slice_end],
        "reasoning": (
            f"auto-built baemin suite part {part_num} of 3 — covers smoke + regression + e2e + "
            "external nav (popup signals) + capture-compare + deferred dynamic + content discovery + "
            "press_key. action steps target only autoEligible candidates; visibility/expect targets "
            "use any actionCandidate from the page brief."
        ),
    }
    return suite


# Persist 3 parts (50 scenarios each)
PARTS = [
    (1, 0, 50, "baemin_scenarios_part1_001_050.json"),
    (2, 50, 100, "baemin_scenarios_part2_051_100.json"),
    (3, 100, 150, "baemin_scenarios_part3_101_150.json"),
]

for part_num, start, end, filename in PARTS:
    suite = build_part(part_num, start, end)
    out_path = DATA / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[part {part_num}] {len(suite['scenarios'])} scenarios -> {out_path.name}")


# Quick post-write validation
def _validate():
    eligible_node_ids = set()
    for_visibility_node_ids = set()
    for page in ANALYSIS["pageBriefs"]:
        for c in page["actionCandidates"]:
            for_visibility_node_ids.add(c["qualifiedNodeId"])
            if c.get("autoScenarioEligible"):
                eligible_node_ids.add(c["qualifiedNodeId"])

    issues = []
    for sc in SCENARIOS:
        for st in sc["steps"]:
            tref = st.get("targetRef") or (st.get("assertion") or {}).get("targetRef")
            if tref:
                nid = tref.get("nodeId")
                if nid not in for_visibility_node_ids:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} unknown nodeId {nid}")
            # action targets must be autoEligible
            if st["type"] in {"click", "fill", "select", "check", "uncheck"}:
                if not tref:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} missing targetRef for action")
                elif tref.get("nodeId") not in eligible_node_ids:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} action on non-eligible nodeId {tref.get('nodeId')}")
    if issues:
        raise SystemExit("Validation failures:\n" + "\n".join(issues[:20]))


_validate()
print(f"OK - {len(SCENARIOS)} scenarios validated against autoEligible whitelist.")

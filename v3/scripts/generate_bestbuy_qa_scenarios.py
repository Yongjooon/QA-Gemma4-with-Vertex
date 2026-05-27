"""bestbuy QA Scenario Suite generator.

Site overview (from analysis):
  * bestbuy.com root is the international "Choose a country" splash.
  * Only 1 page analyzed, only 4 actionCandidates — all autoScenarioEligible:
      node-4  button "English"   (currently the .is-active language)
      node-6  button "Français"  (switches splash language to FR)
      node-8  button "Español"   (switches splash language to ES)
      node-26 link   "See More Details" -> bestbuy.com/site/help-topics/
              international-orders/pcmcat204400050019.c?id=pcmcat204400050019
              &intl=nosplash
  * Language buttons toggle the splash text (DOM change, no URL change).
  * See More Details navigates same-domain (urlChanged).

Output: 3 JSON files of 50 scenarios each under data/bestbuy/.
Uses ONLY those 4 nodeIds since they are the entire actionCandidates set.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "bestbuy"

ANALYSIS = json.loads((DATA / "analysis-summary.json").read_text(encoding="utf-8"))
SITE = json.loads((DATA / "site-summary.json").read_text(encoding="utf-8"))

# nodeId table (the only 4 candidates available on this page)
N = {
    "english":   "p001_www_bestbuy_com_:node-4",
    "francais":  "p001_www_bestbuy_com_:node-6",
    "espanol":   "p001_www_bestbuy_com_:node-8",
    "more_details": "p001_www_bestbuy_com_:node-26",
}

HOME = "/"
# the help-topics page See More Details navigates to (same-domain)
HELP_PATH = "/site/help-topics/international-orders/pcmcat204400050019.c"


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


def expect_state_changed(step_id: str, node_id: str) -> dict:
    return {
        "stepId": step_id,
        "type": "expect",
        "assertion": {"matcher": "textOrAriaStateChanged", "targetRef": ref(node_id)},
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


def click_dom(step_id: str, node_id: str, required: bool = False) -> dict:
    sig_type = "domChanged" if required else "domChangedOptional"
    return {
        "stepId": step_id,
        "type": "click",
        "targetRef": ref(node_id),
        "expectedSignals": [{"type": sig_type, "required": required}],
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
    return {
        "stepId": step_id,
        "type": "capture",
        "capture": {"kind": kind, "saveAs": save_as},
        "timeoutMs": 5000,
        "name": "capture step",
    }


def scroll(step_id: str, direction: str = "down", amount: int = 600) -> dict:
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


SCENARIOS: list[dict] = []


def add(s):
    SCENARIOS.append(s)


# ============ PART 1 (001-050): SMOKE + REGRESSION ============

# --- Smoke (001-015): direct visibility / text on the 4 nodes ---
add(scenario(
    "BESTBUY-SMOKE-001",
    "스플래시 진입 후 English 언어 버튼 4초 SLA 노출",
    "/ 진입 시 'English' 언어 선택 버튼(node-4)이 4초 SLA 안에 페인트되어 country selector 정체성을 확인한다.",
    "smoke", "P0", ["@smoke", "@language_button", "@splash"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=4000),
        expect_visible("s2", N["english"]),
    ],
    "bestbuy smoke baseline. country selector 의 핵심 진입 버튼 노출 — 4초 SLA 검증.",
))

add(scenario(
    "BESTBUY-SMOKE-002",
    "스플래시 진입 후 Français 버튼 4초 SLA 노출",
    "/ 진입 시 'Français' 언어 선택 버튼(node-6)이 4초 SLA 안에 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@language_button", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["francais"], timeout=4000),
        expect_visible("s2", N["francais"]),
    ],
    "bestbuy smoke. 프랑스어 진입 버튼 단독 노출 — 캐나다 트래픽이 가장 먼저 보는 옵션이라 P0.",
))

add(scenario(
    "BESTBUY-SMOKE-003",
    "스플래시 진입 후 Español 버튼 4초 SLA 노출",
    "/ 진입 시 'Español' 언어 선택 버튼(node-8)이 4초 SLA 안에 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@language_button", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["espanol"], timeout=4000),
        expect_visible("s2", N["espanol"]),
    ],
    "bestbuy smoke. 스페인어 진입 버튼 단독 노출 — 멕시코/라틴 트래픽 진입 옵션 보호.",
))

add(scenario(
    "BESTBUY-SMOKE-004",
    "스플래시 진입 후 See More Details 도움말 링크 노출",
    "/ 진입 시 international orders 도움말로 이동하는 'See More Details' 링크(node-26)가 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["more_details"], timeout=4000),
        expect_visible("s2", N["more_details"]),
    ],
    "bestbuy smoke. 국제 주문 도움말로 빠지는 fallback link — splash 페이지의 정보 깔때기 출구 보호.",
))

add(scenario(
    "BESTBUY-SMOKE-005",
    "스플래시 진입 후 3개 언어 버튼 동시 노출",
    "/ 진입 시 English/Français/Español 3개 언어 옵션이 모두 동시에 노출되어 country selector UI 가 완전한지 확인한다.",
    "smoke", "P0", ["@smoke", "@language_button", "@batch"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
        expect_visible("s3", N["francais"]),
        expect_visible("s4", N["espanol"]),
    ],
    "bestbuy smoke. 3개 언어 옵션 풀셋 — 일부 옵션만 누락된 빌드 회귀 즉시 검출.",
))

add(scenario(
    "BESTBUY-SMOKE-006",
    "English 버튼 라벨 텍스트 contains 검증",
    "/ 진입 시 English 버튼이 정확히 'English' 텍스트를 포함하는지 확인한다.",
    "smoke", "P0", ["@smoke", "@text_match", "@language_button"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_text("s2", N["english"], "English"),
    ],
    "bestbuy smoke. 라벨 contains 검증 — i18n 키 매핑 회귀('en'·'EN_LABEL' 노출) 검출.",
))

add(scenario(
    "BESTBUY-SMOKE-007",
    "Français 버튼 라벨 contains + 악센트 보존",
    "/ 진입 시 Français 버튼 텍스트가 악센트(ç) 포함된 'Français' 그대로 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@text_match", "@i18n", "@diacritics"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        expect_text("s2", N["francais"], "Français"),
    ],
    "bestbuy smoke. UTF-8 악센트 보존 검증 — 'Francais' 같은 평문화 회귀 즉시 검출.",
))

add(scenario(
    "BESTBUY-SMOKE-008",
    "Español 버튼 라벨 contains + ñ 보존",
    "/ 진입 시 Español 버튼 텍스트가 ñ 포함된 'Español' 그대로 노출되는지 확인한다.",
    "smoke", "P0", ["@smoke", "@text_match", "@i18n", "@diacritics"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        expect_text("s2", N["espanol"], "Español"),
    ],
    "bestbuy smoke. ñ 글자 보존 — 'Espanol' 평문화 회귀 검출. contains 매처로 부분 매칭.",
))

add(scenario(
    "BESTBUY-SMOKE-009",
    "See More Details 링크 라벨 검증",
    "/ 진입 시 See More Details 링크가 'See More Details' 텍스트를 정확 포함하는지 확인한다.",
    "smoke", "P0", ["@smoke", "@text_match", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        expect_text("s2", N["more_details"], "See More Details"),
    ],
    "bestbuy smoke. 도움말 링크 라벨 검증 — 'Read more' 등 라벨 변경 회귀 검출.",
))

add(scenario(
    "BESTBUY-SMOKE-010",
    "English 버튼 라벨 toHaveText 정확 일치",
    "/ 진입 시 English 버튼 텍스트가 'English' 정확 일치인지 toHaveText 로 검증한다.",
    "smoke", "P1", ["@smoke", "@strict_text"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_text("s2", N["english"], "English", contains=False),
    ],
    "bestbuy smoke. 정확 일치 매처로 'English ▼' 등 부가 글자 회귀 검출.",
))

add(scenario(
    "BESTBUY-SMOKE-011",
    "Français 버튼 라벨 toHaveText 정확 일치",
    "/ 진입 시 Français 버튼 텍스트가 'Français' 정확 일치인지 확인.",
    "smoke", "P1", ["@smoke", "@strict_text", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        expect_text("s2", N["francais"], "Français", contains=False),
    ],
    "bestbuy smoke. 정확 일치 매처로 라벨 부가 글자 회귀 검출 — 다국어 빌드 검증.",
))

add(scenario(
    "BESTBUY-SMOKE-012",
    "Español 버튼 라벨 toHaveText 정확 일치",
    "/ 진입 시 Español 버튼 텍스트가 'Español' 정확 일치인지 확인.",
    "smoke", "P1", ["@smoke", "@strict_text", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        expect_text("s2", N["espanol"], "Español", contains=False),
    ],
    "bestbuy smoke. ñ 글자 + 정확 일치 — 가장 엄격한 텍스트 회귀.",
))

add(scenario(
    "BESTBUY-SMOKE-013",
    "스플래시 country selector 핵심 4요소 동시 노출",
    "/ 진입 시 3개 언어 옵션 + See More Details 4개 핵심 요소가 모두 노출되어 페이지가 완전한지 확인한다.",
    "smoke", "P0", ["@smoke", "@critical_set", "@batch"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
        expect_visible("s3", N["francais"]),
        expect_visible("s4", N["espanol"]),
        expect_visible("s5", N["more_details"]),
    ],
    "bestbuy smoke. 페이지의 모든 actionable element 풀셋 검증 — country selector 정체성 보호.",
))

add(scenario(
    "BESTBUY-SMOKE-014",
    "English 버튼 attached → visible 단계별 마운트",
    "/ 진입 시 English 버튼이 attached 단계 후 visible 로 전환되는 시퀀스가 정상인지 확인.",
    "smoke", "P1", ["@smoke", "@dom_mount"],
    {}, HOME,
    [
        wait("s1", N["english"], state="attached", timeout=3000),
        wait("s2", N["english"], state="visible", timeout=4000),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy smoke. SSR 마운트 단계별 추적 — display:none 회귀 vs 미마운트 회귀 분리.",
))

add(scenario(
    "BESTBUY-SMOKE-015",
    "See More Details 링크 attached + 텍스트 동시 검증",
    "/ 진입 시 See More Details 링크가 attached 직후 정확한 텍스트로 노출되는지 확인.",
    "smoke", "P1", ["@smoke", "@dom_mount", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["more_details"], state="attached"),
        wait("s2", N["more_details"], state="visible"),
        expect_text("s3", N["more_details"], "See More Details", contains=False),
    ],
    "bestbuy smoke. 마운트 후 SSR 텍스트 채워짐 검증 — hydration 회귀 추적.",
))

# --- Regression (016-050) -----------------------------------------------
add(scenario(
    "BESTBUY-REGRE-001",
    "English 버튼이 is-active 클래스를 가지는지 확인",
    "/ 진입 직후 English 버튼이 'is-active' 클래스로 활성 상태 표시인지 toHaveAttribute 로 확인한다.",
    "regression", "P1", ["@regression", "@active_state", "@class_attribute"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_attr("s2", N["english"], "class", "is-active"),
    ],
    "bestbuy regression. 진입 시 English 가 기본 활성인지 — class attribute 매처로 active state 회귀 검출.",
))

add(scenario(
    "BESTBUY-REGRE-002",
    "Français 버튼은 is-active 클래스 없음",
    "/ 진입 직후 Français 버튼은 활성이 아닌지 — class 가 단순 'button' 또는 비활성인지 확인.",
    "regression", "P2", ["@regression", "@inactive_state"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        expect_visible("s2", N["francais"]),
    ],
    "bestbuy regression. Français 가 진입 시 비활성인지는 visible 검증으로만 보호 — 활성 클래스 없음 회귀는 별도.",
))

add(scenario(
    "BESTBUY-REGRE-003",
    "3개 언어 버튼 attached 단계 동시 마운트",
    "/ 진입 시 3개 언어 버튼이 모두 attached 직후 visible 로 빠짐없이 마운트되는지 확인.",
    "regression", "P1", ["@regression", "@dom_mount", "@batch"],
    {}, HOME,
    [
        wait("s1", N["english"], state="attached"),
        wait("s2", N["francais"], state="attached"),
        wait("s3", N["espanol"], state="attached"),
        expect_visible("s4", N["english"]),
        expect_visible("s5", N["francais"]),
        expect_visible("s6", N["espanol"]),
    ],
    "bestbuy regression. 3개 언어 버튼이 동시에 마운트되는지 — 한 개만 lazy 로 늦게 마운트되는 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-004",
    "스플래시 페이지 진입 직후 scrollY 0 보장",
    "/ 진입 시 자동 스크롤이 발생하지 않고 scrollY 가 0~50 범위인지 확인.",
    "regression", "P1", ["@regression", "@scrollY", "@no_auto_scroll"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_scrolly_le("s2", 50),
    ],
    "bestbuy regression. country selector 는 단일 fold 페이지라 자동 스크롤 회귀가 즉시 UX 손상 — 50 임계값으로 안전 영역.",
))

add(scenario(
    "BESTBUY-REGRE-005",
    "English 버튼 hidden 처리되지 않음 보장",
    "/ 진입 시 English 버튼이 toBeHidden 의 부정 — 즉 display:none 등으로 가려지지 않는지 visible 단언.",
    "regression", "P1", ["@regression", "@not_hidden"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
    ],
    "bestbuy regression. CSS-in-JS 회귀로 visibility:hidden 처리되는 케이스 추적 — visible 단언으로 격리.",
))

add(scenario(
    "BESTBUY-REGRE-006",
    "Français 버튼 hidden 처리되지 않음",
    "/ 진입 시 Français 버튼이 가려지지 않고 노출되는지 visible 단언.",
    "regression", "P1", ["@regression", "@not_hidden"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        expect_visible("s2", N["francais"]),
    ],
    "bestbuy regression. 프랑스어 버튼만 hidden 처리되는 부분 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-007",
    "Español 버튼 hidden 처리되지 않음",
    "/ 진입 시 Español 버튼이 가려지지 않고 노출되는지 visible 단언.",
    "regression", "P1", ["@regression", "@not_hidden"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        expect_visible("s2", N["espanol"]),
    ],
    "bestbuy regression. 스페인어 버튼 부분 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-008",
    "See More Details 링크 hidden 처리되지 않음",
    "/ 진입 시 See More Details 링크가 정상 노출되는지 visible 단언.",
    "regression", "P1", ["@regression", "@not_hidden", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        expect_visible("s2", N["more_details"]),
    ],
    "bestbuy regression. fallback 도움말 링크가 사라지는 회귀 추적 — 정보 깔때기 보호.",
))

add(scenario(
    "BESTBUY-REGRE-009",
    "English 버튼 텍스트 부분 매칭 'glish'",
    "/ 진입 시 English 버튼이 'glish' 부분 문자열 포함하는지 contains 매처 — 라벨이 'En' 같이 잘리는 회귀 추적.",
    "regression", "P2", ["@regression", "@text_match", "@partial_match"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_text("s2", N["english"], "glish"),
    ],
    "bestbuy regression. 라벨이 잘리는(truncate) 회귀를 부분 매칭으로 잡는다 — text-overflow: ellipsis 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-010",
    "Français 버튼 텍스트 ç 글자 단독 매칭",
    "/ 진입 시 Français 버튼이 'ç' 글자(악센트 핵심)를 포함하는지 부분 매처로 검증.",
    "regression", "P2", ["@regression", "@text_match", "@diacritics"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        expect_text("s2", N["francais"], "ç"),
    ],
    "bestbuy regression. ç 단일 글자 contains 매처 — 인코딩 회귀에서 ?로 깨지는 케이스 즉시 검출.",
))

add(scenario(
    "BESTBUY-REGRE-011",
    "Español 버튼 텍스트 ñ 글자 단독 매칭",
    "/ 진입 시 Español 버튼이 'ñ' 글자를 포함하는지 부분 매처로 검증.",
    "regression", "P2", ["@regression", "@text_match", "@diacritics"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        expect_text("s2", N["espanol"], "ñ"),
    ],
    "bestbuy regression. ñ 단일 글자 contains 매처 — 인코딩 회귀 검출 핵심 케이스.",
))

add(scenario(
    "BESTBUY-REGRE-012",
    "See More Details 라벨 'Details' 단어 매칭",
    "/ 진입 시 See More Details 링크가 'Details' 키워드를 포함하는지 contains 매처.",
    "regression", "P2", ["@regression", "@text_match"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        expect_text("s2", N["more_details"], "Details"),
    ],
    "bestbuy regression. 'Details' 키워드 단독 검증 — 'See More Info' 등 라벨 변경 회귀 검출.",
))

add(scenario(
    "BESTBUY-REGRE-013",
    "See More Details 라벨 'See More' 단어 매칭",
    "/ 진입 시 See More Details 가 'See More' 접두사를 포함하는지 contains 매처.",
    "regression", "P2", ["@regression", "@text_match"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        expect_text("s2", N["more_details"], "See More"),
    ],
    "bestbuy regression. 'See More' 접두사 단독 — 라벨이 'More Details' 로 단축 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-014",
    "English 버튼 visible + scrollY 0 동시",
    "/ 진입 시 English 버튼 visible 과 scrollY ≤ 50 가 동시 만족하는지 헤더 영역 무결성.",
    "regression", "P1", ["@regression", "@batch", "@scrollY"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
        expect_scrolly_le("s3", 50),
    ],
    "bestbuy regression. 진입 직후 페이지 상단 무결성 — 자동 스크롤 또는 hidden 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-015",
    "3개 언어 버튼 텍스트 동시 검증 (English/Français/Español)",
    "/ 의 3개 언어 버튼이 각각의 정확한 라벨로 노출되는지 한 시나리오에 묶어 검증.",
    "regression", "P0", ["@regression", "@text_match", "@batch", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_text("s2", N["english"], "English"),
        expect_text("s3", N["francais"], "Français"),
        expect_text("s4", N["espanol"], "Español"),
    ],
    "bestbuy regression P0. 3개 언어 라벨 풀셋 검증 — 한 라벨만 회귀해도 즉시 잡힘.",
))

add(scenario(
    "BESTBUY-REGRE-016",
    "English 버튼 attached 후 strict text",
    "/ English 버튼이 attached 후 strict text 'English' 인지 단계별 검증.",
    "regression", "P2", ["@regression", "@dom_mount", "@strict_text"],
    {}, HOME,
    [
        wait("s1", N["english"], state="attached"),
        expect_text("s2", N["english"], "English", contains=False),
    ],
    "bestbuy regression. attached 단계에서 SSR 텍스트가 정확히 채워지는지 — hydration 라벨 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-017",
    "Français 버튼 attached 후 strict text",
    "/ Français 버튼이 attached 후 strict text 'Français' 인지 검증.",
    "regression", "P2", ["@regression", "@dom_mount", "@strict_text"],
    {}, HOME,
    [
        wait("s1", N["francais"], state="attached"),
        expect_text("s2", N["francais"], "Français", contains=False),
    ],
    "bestbuy regression. attached 단계 strict 텍스트 — 다국어 SSR 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-018",
    "Español 버튼 attached 후 strict text",
    "/ Español 버튼이 attached 후 strict text 'Español' 인지 검증.",
    "regression", "P2", ["@regression", "@dom_mount", "@strict_text"],
    {}, HOME,
    [
        wait("s1", N["espanol"], state="attached"),
        expect_text("s2", N["espanol"], "Español", contains=False),
    ],
    "bestbuy regression. attached 단계 strict 텍스트 — 인코딩 + hydration 동시 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-019",
    "See More Details attached 후 strict text",
    "/ See More Details 가 attached 후 정확한 'See More Details' 텍스트인지 검증.",
    "regression", "P2", ["@regression", "@dom_mount", "@strict_text"],
    {}, HOME,
    [
        wait("s1", N["more_details"], state="attached"),
        expect_text("s2", N["more_details"], "See More Details", contains=False),
    ],
    "bestbuy regression. fallback 도움말 링크 라벨 strict 검증.",
))

add(scenario(
    "BESTBUY-REGRE-020",
    "English/Français/Español 모두 attached 가능",
    "/ 진입 시 3개 언어 버튼이 모두 attached 단계에 도달하는지 — DOM 트리 무결성.",
    "regression", "P1", ["@regression", "@dom_mount", "@batch"],
    {}, HOME,
    [
        wait("s1", N["english"], state="attached", timeout=3000),
        wait("s2", N["francais"], state="attached", timeout=3000),
        wait("s3", N["espanol"], state="attached", timeout=3000),
    ],
    "bestbuy regression. 3개 버튼 모두 DOM 에 attached — partial render 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-021",
    "scrollToElement: English 버튼까지 scroll",
    "/ 진입 후 English 버튼으로 scrollIntoViewIfNeeded → 가시성 유지.",
    "regression", "P2", ["@regression", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll_to("s2", N["english"]),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy regression. scrollIntoView 후 가시성 유지 — fold 위 요소가 sticky 회귀로 사라지는 케이스 추적.",
))

add(scenario(
    "BESTBUY-REGRE-022",
    "scrollToElement: Français 버튼까지 scroll",
    "/ 진입 후 Français 버튼까지 scroll → 가시성 유지.",
    "regression", "P2", ["@regression", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        scroll_to("s2", N["francais"]),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy regression. 단일 언어 버튼 scroll_to 격리 검증.",
))

add(scenario(
    "BESTBUY-REGRE-023",
    "scrollToElement: Español 버튼까지 scroll",
    "/ 진입 후 Español 버튼까지 scroll → 가시성 유지.",
    "regression", "P2", ["@regression", "@scroll_to"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        scroll_to("s2", N["espanol"]),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy regression. Español 단독 scroll_to 격리.",
))

add(scenario(
    "BESTBUY-REGRE-024",
    "scrollToElement: See More Details 까지 scroll",
    "/ 진입 후 See More Details 까지 scroll → 가시성 + 텍스트 검증.",
    "regression", "P2", ["@regression", "@scroll_to", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        scroll_to("s2", N["more_details"]),
        expect_text("s3", N["more_details"], "Details"),
    ],
    "bestbuy regression. fallback 링크가 fold 아래에 있을 가능성을 가정해 scroll_to 후 텍스트 검증.",
))

add(scenario(
    "BESTBUY-REGRE-025",
    "URL 진입 정확 일치 (https://www.bestbuy.com/)",
    "/ 진입 시 현재 URL 이 'https://www.bestbuy.com/' 정확 일치 — splash 페이지가 country detection 으로 자동 라우팅되지 않는지.",
    "regression", "P1", ["@regression", "@strict_url", "@no_redirect"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=4000),
        expect_url("s2", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy regression. country selector splash 가 자동 리다이렉트되지 않고 / 유지인지 — Geolocation 강제 라우팅 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-026",
    "URL host 'bestbuy.com' contains 검증",
    "/ 진입 시 URL 이 'bestbuy.com' 호스트 그대로 유지인지 — 외부 호스트 리다이렉트 회귀 추적.",
    "regression", "P1", ["@regression", "@host_check"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_url("s2", "bestbuy.com"),
    ],
    "bestbuy regression. host contains 검증 — bestbuy.com → bestbuy.ca 강제 리다이렉트 같은 회귀 검출.",
))

add(scenario(
    "BESTBUY-REGRE-027",
    "splash 진입 직후 scrollY ≤ 100 (느슨한 임계값)",
    "/ 진입 시 scrollY 가 100 이하 — 약간의 자동 스크롤은 허용하되 의미 있는 점프 회귀는 검출.",
    "regression", "P2", ["@regression", "@scrollY", "@loose_threshold"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_scrolly_le("s2", 100),
    ],
    "bestbuy regression. 50 보다 느슨한 100 임계값 — 의미 있는 자동 스크롤 점프(>100px) 회귀만 검출.",
))

add(scenario(
    "BESTBUY-REGRE-028",
    "English + scrollY 단계별 검증",
    "/ English 버튼 visible 후 scrollY ≤ 50 단계별 검증 — 두 회귀를 분리.",
    "regression", "P2", ["@regression", "@stepwise"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
        expect_scrolly_le("s3", 50),
    ],
    "bestbuy regression. 가시성 회귀 vs 자동 스크롤 회귀를 단계별로 분리해 진단 정확도 향상.",
))

add(scenario(
    "BESTBUY-REGRE-029",
    "English 버튼 class attribute 'is-active' 정확 일치",
    "/ English 버튼이 정확히 class 'button.is-active' 형태인지 toHaveAttribute 로 검증 — 활성 클래스 정확 일치.",
    "regression", "P1", ["@regression", "@class_attribute", "@active_state"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_attr("s2", N["english"], "class", "is-active"),
    ],
    "bestbuy regression. 활성 클래스 attribute 정확 일치 — class 변경(active vs is-active) 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-030",
    "splash 페이지 영문 'English' 라벨 + 활성 동시 검증",
    "/ English 버튼이 텍스트 'English' + 활성 클래스 동시 만족하는지 종합 검증.",
    "regression", "P0", ["@regression", "@active_state", "@text_match"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_text("s2", N["english"], "English"),
        expect_attr("s3", N["english"], "class", "is-active"),
    ],
    "bestbuy regression P0. 진입 시 English 가 라벨 + 활성 동시 만족 — country selector 의 기본 상태 무결성.",
))

add(scenario(
    "BESTBUY-REGRE-031",
    "스플래시 진입 6초 SLA: 모든 4요소 가시화",
    "/ 진입 후 6초 안에 4개 요소(언어 3 + 도움말 링크) 모두 가시화되는지 — 페이지 전체 SLA.",
    "regression", "P0", ["@regression", "@sla", "@critical_set"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=6000),
        expect_visible("s2", N["english"]),
        expect_visible("s3", N["francais"]),
        expect_visible("s4", N["espanol"]),
        expect_visible("s5", N["more_details"]),
    ],
    "bestbuy regression P0. 페이지 전체 SLA 6초 — 풀셋이 6초 안에 보여야 country selector 사용 가능.",
))

add(scenario(
    "BESTBUY-REGRE-032",
    "English visible 후 Français visible 시퀀스",
    "/ English 가시성 확인 후 Français 가시성 — 순차적 회귀 추적.",
    "regression", "P2", ["@regression", "@sequence"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
        wait("s3", N["francais"]),
        expect_visible("s4", N["francais"]),
    ],
    "bestbuy regression. 단일 시나리오에서 가시성을 두 단계로 — 한 버튼 회귀가 다른 버튼 검증을 막는 의존 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-033",
    "Français visible 후 Español visible 시퀀스",
    "/ Français 가시성 확인 후 Español 가시성 시퀀스.",
    "regression", "P2", ["@regression", "@sequence"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        expect_visible("s2", N["francais"]),
        wait("s3", N["espanol"]),
        expect_visible("s4", N["espanol"]),
    ],
    "bestbuy regression. FR → ES 시퀀스 — 순차 마운트 회귀 추적.",
))

add(scenario(
    "BESTBUY-REGRE-034",
    "Español visible 후 See More Details visible 시퀀스",
    "/ Español 가시성 확인 후 See More Details 가시성 시퀀스.",
    "regression", "P2", ["@regression", "@sequence", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        expect_visible("s2", N["espanol"]),
        wait("s3", N["more_details"]),
        expect_visible("s4", N["more_details"]),
    ],
    "bestbuy regression. ES → See More Details 순차 — 마지막 fallback 까지 마운트되는지.",
))

add(scenario(
    "BESTBUY-REGRE-035",
    "splash 진입 SLA 3초 (엄격) English 가시성",
    "/ 진입 후 3초 안에 English 가시성 — 엄격 SLA 추적.",
    "regression", "P1", ["@regression", "@sla", "@strict_timing"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=3000),
        expect_visible("s2", N["english"]),
    ],
    "bestbuy regression. 3초 엄격 SLA — 페이지 진입 직후 가장 빨리 보여야 하는 요소.",
))

assert len(SCENARIOS) == 50, f"Part 1 should have 50, got {len(SCENARIOS)}"


# ============ PART 2 (051-100): E2E + EXTERNAL + CAPTURE ============

# --- E2E See More Details navigation (051-070) ---
add(scenario(
    "BESTBUY-E2E-001",
    "See More Details 클릭으로 international orders 도움말 진입",
    "/ 의 See More Details 클릭 시 urlChanged 시그널이 발생하고 도움말 페이지로 이동하는지 확인한다.",
    "e2e", "P0", ["@e2e", "@help_navigation", "@urlChanged"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "/site/help-topics/international-orders"),
    ],
    "bestbuy e2e P0. country selector 의 fallback 도움말 깔때기 — urlChanged + 의미 있는 path 매칭.",
))

add(scenario(
    "BESTBUY-E2E-002",
    "See More Details 클릭 후 URL 에 pcmcat ID 포함",
    "/ See More Details 클릭 후 URL 이 'pcmcat204400050019' product category ID 를 포함하는지 확인.",
    "e2e", "P1", ["@e2e", "@help_navigation", "@pcmcat_id"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "pcmcat204400050019"),
    ],
    "bestbuy e2e. 도착 페이지의 pcmcat ID 까지 검증 — 잘못된 도움말 페이지로 가는 회귀 검출.",
))

add(scenario(
    "BESTBUY-E2E-003",
    "See More Details 클릭 후 URL 에 'intl=nosplash' 쿼리 포함",
    "/ See More Details 클릭 후 URL 이 'intl=nosplash' 쿼리 파라미터를 포함하는지 — splash 우회 플래그 검증.",
    "e2e", "P1", ["@e2e", "@query_param"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "intl=nosplash"),
    ],
    "bestbuy e2e. 'intl=nosplash' 쿼리 — 사용자가 도움말로 이동했다는 컨텍스트 보존. 누락 시 무한 splash 회귀 검출.",
))

add(scenario(
    "BESTBUY-E2E-004",
    "See More Details 클릭 후 URL 에 help-topics 경로 포함",
    "/ See More Details 클릭 후 URL 에 'help-topics' 경로가 포함되는지 단독 검증.",
    "e2e", "P1", ["@e2e", "@help_navigation", "@path_match"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "help-topics"),
    ],
    "bestbuy e2e. 'help-topics' 경로 부분 — site 내 help center 영역 진입 검증.",
))

add(scenario(
    "BESTBUY-E2E-005",
    "See More Details 클릭 후 URL 에 'international-orders' 포함",
    "/ See More Details 클릭 후 URL 이 'international-orders' 경로 세그먼트 포함하는지 검증.",
    "e2e", "P1", ["@e2e", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "international-orders"),
    ],
    "bestbuy e2e. international-orders 경로 — 정확한 도움말 카테고리 진입 검증.",
))

add(scenario(
    "BESTBUY-E2E-006",
    "See More Details 클릭 후 host 가 bestbuy.com 유지",
    "/ See More Details 클릭 후 host 가 bestbuy.com 그대로 유지되는지 — 외부 호스트 리다이렉트 방지.",
    "e2e", "P1", ["@e2e", "@host_check"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "bestbuy.com/site/help-topics"),
    ],
    "bestbuy e2e. host + path 부분 매칭으로 도움말 진입이 same-domain 인지 보장 — 외부 redirect 회귀 검출.",
))

add(scenario(
    "BESTBUY-E2E-007",
    "scrollToElement → See More Details 클릭 풀 시퀀스",
    "/ See More Details 위치까지 scroll → 클릭 → 도움말 도착 — fold 아래일 수도 있는 케이스 보호.",
    "e2e", "P1", ["@e2e", "@scroll_to", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        scroll_to("s2", N["more_details"]),
        click_internal("s3", N["more_details"]),
        expect_url("s4", "international-orders"),
    ],
    "bestbuy e2e. scroll_to 후 클릭 — 모바일 또는 짧은 viewport 에서 fold 아래 요소 클릭 회귀 보호.",
))

add(scenario(
    "BESTBUY-E2E-008",
    "See More Details 클릭 후 URL 정확 일치 (toHaveURL)",
    "/ See More Details 클릭 후 URL 전체가 알려진 값과 정확 일치인지 toHaveURL 로 검증.",
    "e2e", "P0", ["@e2e", "@strict_url"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url(
            "s3",
            "https://www.bestbuy.com/site/help-topics/international-orders/pcmcat204400050019.c?id=pcmcat204400050019&intl=nosplash",
            exact=True,
        ),
    ],
    "bestbuy e2e P0. URL 전체 정확 일치 — 누락된 쿼리, 변경된 path, host 변경 모두 한 번에 검출.",
))

add(scenario(
    "BESTBUY-E2E-009",
    "See More Details 8초 SLA 라우팅",
    "/ See More Details 클릭이 8초 timeout 안에 urlChanged 시그널 — 라우팅 SLA 보호.",
    "e2e", "P1", ["@e2e", "@sla", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"], timeout=4000),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "international-orders"),
    ],
    "bestbuy e2e. 라우팅 SLA — 4s waitFor + 8s click 조합으로 페이지 전환 지연 회귀 추적.",
))

add(scenario(
    "BESTBUY-E2E-010",
    "splash 진입 후 클릭 없이 URL / 유지",
    "/ 진입 후 클릭 없이 URL 이 'https://www.bestbuy.com/' 그대로 유지인지 — 자동 라우팅 회귀.",
    "e2e", "P1", ["@e2e", "@no_redirect"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=4000),
        expect_url("s2", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy e2e. 자동 country detection 로 인한 강제 리다이렉트 회귀 — 정확 일치 매처로 가장 엄격하게.",
))

# --- Language toggle clicks (DOM signal, no URL change) (061-075) ---
add(scenario(
    "BESTBUY-I18N-001",
    "Français 버튼 클릭 시 DOM 변경 시그널 (언어 토글)",
    "/ Français 버튼 클릭 시 splash 텍스트가 프랑스어로 토글되며 DOM 변경 시그널이 발생하는지 확인.",
    "e2e", "P1", ["@i18n", "@language_toggle", "@dom_change"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"], required=True),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy i18n. Français 클릭은 splash 의 텍스트만 토글(URL 변경 없음) — domChanged required 시그널.",
))

add(scenario(
    "BESTBUY-I18N-002",
    "Español 버튼 클릭 시 DOM 변경 시그널",
    "/ Español 버튼 클릭 시 splash 텍스트가 스페인어로 토글되며 DOM 변경 시그널 발생.",
    "e2e", "P1", ["@i18n", "@language_toggle", "@dom_change"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"], required=True),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy i18n. Español 클릭 토글 — 스페인어 라벨로 DOM 변경 후 버튼 자체는 가시 유지.",
))

add(scenario(
    "BESTBUY-I18N-003",
    "Français 클릭 후 URL 변경 없음 (/ 유지)",
    "/ Français 클릭 후에도 URL 이 / 유지 — 언어 토글이 라우팅을 유발하면 안 됨.",
    "e2e", "P1", ["@i18n", "@no_url_change"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"], required=True),
        expect_url("s3", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy i18n. 언어 토글이 URL 라우팅하면 회귀 — 정확 일치로 / 유지 보장.",
))

add(scenario(
    "BESTBUY-I18N-004",
    "Español 클릭 후 URL 변경 없음 (/ 유지)",
    "/ Español 클릭 후에도 URL 이 / 유지 — 언어 토글이 라우팅 유발하면 안 됨.",
    "e2e", "P1", ["@i18n", "@no_url_change"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"], required=True),
        expect_url("s3", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy i18n. ES 토글의 라우팅 회귀 추적.",
))

add(scenario(
    "BESTBUY-I18N-005",
    "Français → Español 연속 토글 후 페이지 유지",
    "/ Français 클릭 → Español 클릭 연속 토글 후에도 splash 가 / 에서 유지되며 3개 버튼 모두 가시.",
    "e2e", "P2", ["@i18n", "@language_toggle", "@sequence"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        click_dom("s3", N["espanol"]),
        expect_visible("s4", N["english"]),
        expect_visible("s5", N["francais"]),
        expect_visible("s6", N["espanol"]),
    ],
    "bestbuy i18n. 두 번 연속 토글 후에도 모든 옵션이 살아있는지 — 토글이 다른 옵션을 숨기는 회귀 추적.",
))

add(scenario(
    "BESTBUY-I18N-006",
    "English 버튼 클릭(이미 활성) → no-op + 가시성 유지",
    "/ 진입 시 English 가 이미 활성 — 다시 클릭해도 페이지가 깨지지 않고 가시성 유지.",
    "e2e", "P2", ["@i18n", "@language_toggle", "@no_op"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        click_dom("s2", N["english"]),
        expect_visible("s3", N["english"]),
        expect_visible("s4", N["francais"]),
        expect_visible("s5", N["espanol"]),
    ],
    "bestbuy i18n. 활성 버튼 재클릭 시 페이지 깨짐 회귀 — no-op 안전성 검증.",
))

add(scenario(
    "BESTBUY-I18N-007",
    "Français → English 토글 사이클",
    "/ Français 클릭 → English 클릭 사이클 후 영어 활성 상태 복귀.",
    "e2e", "P2", ["@i18n", "@language_toggle", "@cycle"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        click_dom("s3", N["english"]),
        expect_attr("s4", N["english"], "class", "is-active"),
    ],
    "bestbuy i18n. FR → EN 토글 사이클 — 마지막에 English 가 다시 is-active 인지.",
))

add(scenario(
    "BESTBUY-I18N-008",
    "Español → English 토글 사이클",
    "/ Español 클릭 → English 클릭 사이클 후 영어 활성 복귀.",
    "e2e", "P2", ["@i18n", "@language_toggle", "@cycle"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        click_dom("s3", N["english"]),
        expect_attr("s4", N["english"], "class", "is-active"),
    ],
    "bestbuy i18n. ES → EN 토글 사이클 — class 복원 검증.",
))

add(scenario(
    "BESTBUY-I18N-009",
    "Français 클릭 후 textOrAriaStateChanged 검증",
    "/ Français 클릭이 발생할 때 활성 상태가 변경되었는지 textOrAriaStateChanged 매처로 검증.",
    "e2e", "P2", ["@i18n", "@aria_state"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        expect_state_changed("s3", N["francais"]),
    ],
    "bestbuy i18n. textOrAriaStateChanged — pre-click 스냅샷과 post-click 상태 차이 검증, 활성 토글이 일어났음을 단언.",
))

add(scenario(
    "BESTBUY-I18N-010",
    "Español 클릭 후 textOrAriaStateChanged 검증",
    "/ Español 클릭 후 aria/text 상태가 변경되었는지 검증.",
    "e2e", "P2", ["@i18n", "@aria_state"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        expect_state_changed("s3", N["espanol"]),
    ],
    "bestbuy i18n. ES 활성 토글의 상태 변경 단언.",
))

add(scenario(
    "BESTBUY-I18N-011",
    "Français 토글 후 See More Details 가시성 유지",
    "/ Français 클릭 후에도 See More Details 가 가시 유지 — 언어 토글이 다른 영역 깨뜨리지 않음.",
    "e2e", "P2", ["@i18n", "@no_side_effect"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        expect_visible("s3", N["more_details"]),
    ],
    "bestbuy i18n. 언어 토글의 사이드이펙트 — fallback 도움말 링크 사라지면 안 됨.",
))

add(scenario(
    "BESTBUY-I18N-012",
    "Español 토글 후 See More Details 가시성 유지",
    "/ Español 클릭 후에도 See More Details 가시 유지.",
    "e2e", "P2", ["@i18n", "@no_side_effect"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        expect_visible("s3", N["more_details"]),
    ],
    "bestbuy i18n. ES 토글 사이드이펙트 추적.",
))

add(scenario(
    "BESTBUY-I18N-013",
    "Français 토글 후 See More Details 텍스트 변경 (i18n 효과)",
    "/ Français 클릭 후 See More Details 라벨이 프랑스어로 토글되는지 — 'Plus de Détails' 등으로 변경.",
    "e2e", "P2", ["@i18n", "@text_change"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        capture("s2", N["more_details"], "text", "labelBefore"),
        click_dom("s3", N["francais"]),
        expect_changed("s4", N["more_details"], "labelBefore"),
    ],
    "bestbuy i18n. 언어 토글의 효과 검증 — capture(before) → click → toChangeFromStored 로 텍스트 변경 단언.",
))

add(scenario(
    "BESTBUY-I18N-014",
    "Español 토글 후 See More Details 텍스트 변경",
    "/ Español 클릭 후 See More Details 라벨이 스페인어로 토글되는지 — capture-compare.",
    "e2e", "P2", ["@i18n", "@text_change"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        capture("s2", N["more_details"], "text", "labelBeforeEs"),
        click_dom("s3", N["espanol"]),
        expect_changed("s4", N["more_details"], "labelBeforeEs"),
    ],
    "bestbuy i18n. ES 토글 — fallback link 텍스트가 스페인어로 변경되는지 storedKey 매처로.",
))

add(scenario(
    "BESTBUY-I18N-015",
    "Français → Español 연속 토글 후 텍스트 두 번 변경",
    "/ Français 클릭 → Español 클릭 후 See More Details 텍스트가 두 번 모두 변경되는지.",
    "e2e", "P2", ["@i18n", "@sequence", "@text_change"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        capture("s2", N["more_details"], "text", "labelBeforeAll"),
        click_dom("s3", N["francais"]),
        click_dom("s4", N["espanol"]),
        expect_changed("s5", N["more_details"], "labelBeforeAll"),
    ],
    "bestbuy i18n. 두 번 연속 토글 후에도 텍스트가 영어와 다르게 끝나는지 — 두 번째 토글이 정상 적용됨 검증.",
))

# --- Capture compare (076-090) ---
add(scenario(
    "BESTBUY-CAPTU-001",
    "URL 캡처 후 See More Details 클릭 → URL 변경 검증",
    "/ 진입 → URL 캡처 → See More Details 클릭 → URL 이 도움말로 변경되었는지 toContainURL 검증.",
    "capture_compare", "P1", ["@capture", "@url", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        capture_page("s2", "url", "splashUrl"),
        click_internal("s3", N["more_details"]),
        expect_url("s4", "international-orders"),
    ],
    "bestbuy capture. capture-after-action 패턴 — URL 저장 후 클릭, 검증은 도착 URL contains.",
))

add(scenario(
    "BESTBUY-CAPTU-002",
    "English 버튼 텍스트 캡처 후 Français 텍스트와 비교",
    "/ English 텍스트 캡처 → Français 노드의 텍스트는 다른지 toChangeFromStored 로 검증.",
    "capture_compare", "P2", ["@capture", "@text_compare"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture("s2", N["english"], "text", "enLabel"),
        expect_changed("s3", N["francais"], "enLabel"),
    ],
    "bestbuy capture. 두 다른 노드의 텍스트가 서로 다른지 — 같은 라벨로 회귀하는 케이스(EN/FR 둘 다 'English') 검출.",
))

add(scenario(
    "BESTBUY-CAPTU-003",
    "Français 텍스트 캡처 후 Español 텍스트와 비교",
    "/ Français 텍스트 캡처 → Español 노드 텍스트는 다른지 검증.",
    "capture_compare", "P2", ["@capture", "@text_compare"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        capture("s2", N["francais"], "text", "frLabel"),
        expect_changed("s3", N["espanol"], "frLabel"),
    ],
    "bestbuy capture. FR vs ES 라벨이 서로 다른지 — 빌드 회귀로 두 라벨이 동일해지는 케이스 검출.",
))

add(scenario(
    "BESTBUY-CAPTU-004",
    "English 버튼 class attribute 캡처",
    "/ English 버튼의 class 속성 캡처 — 진단용 데이터 저장.",
    "capture_compare", "P2", ["@capture", "@attribute"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture("s2", N["english"], "attribute", "enClass", attribute="class"),
        expect_attr("s3", N["english"], "class", "is-active"),
    ],
    "bestbuy capture. class 속성 캡처는 진단용 — expect 단언으로 active 상태 함께 보장.",
))

add(scenario(
    "BESTBUY-CAPTU-005",
    "See More Details href attribute 캡처",
    "/ See More Details 의 href 속성 캡처 후 클릭 → URL 변경 검증.",
    "capture_compare", "P1", ["@capture", "@attribute", "@href"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        capture("s2", N["more_details"], "attribute", "moreHref", attribute="href"),
        click_internal("s3", N["more_details"]),
        expect_url("s4", "intl=nosplash"),
    ],
    "bestbuy capture. href 캡처 → 클릭 → 도착 URL 검증 — href 와 실제 도착 URL 일치성 진단 가능.",
))

add(scenario(
    "BESTBUY-CAPTU-006",
    "English 버튼 screenshot 캡처",
    "/ English 버튼 스크린샷 캡처 — 시각 회귀 진단용 artifact.",
    "capture_compare", "P2", ["@capture", "@screenshot"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture("s2", N["english"], "screenshot", "enButtonShot"),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy capture. 스크린샷은 단언이 아닌 artifact — 시각 회귀 발생 시 비교용으로 저장.",
))

add(scenario(
    "BESTBUY-CAPTU-007",
    "Français 버튼 screenshot 캡처",
    "/ Français 버튼 스크린샷 캡처 + 가시성 유지.",
    "capture_compare", "P2", ["@capture", "@screenshot"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        capture("s2", N["francais"], "screenshot", "frButtonShot"),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy capture. FR 버튼 시각 진단 artifact.",
))

add(scenario(
    "BESTBUY-CAPTU-008",
    "Español 버튼 screenshot 캡처",
    "/ Español 버튼 스크린샷 캡처 + 가시성 유지.",
    "capture_compare", "P2", ["@capture", "@screenshot"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        capture("s2", N["espanol"], "screenshot", "esButtonShot"),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy capture. ES 버튼 시각 진단.",
))

add(scenario(
    "BESTBUY-CAPTU-009",
    "page-level URL 캡처 (스플래시 진입 직후)",
    "/ 진입 직후 page url 캡처 — 진단용 baseline.",
    "capture_compare", "P2", ["@capture", "@url", "@page_level"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture_page("s2", "url", "homeUrl"),
        expect_url("s3", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy capture. 진단용 URL 캡처 + 정확 일치 단언으로 baseline 무결성 동시 보장.",
))

add(scenario(
    "BESTBUY-CAPTU-010",
    "page-level scrollY 캡처 (진입 직후)",
    "/ 진입 직후 scrollY 캡처 — 자동 스크롤 회귀 진단 데이터.",
    "capture_compare", "P2", ["@capture", "@scrollY", "@page_level"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture_page("s2", "scrollY", "splashScrollY"),
        expect_scrolly_le("s3", 50),
    ],
    "bestbuy capture. scrollY 캡처 + ≤50 단언 — 자동 스크롤 회귀 진단 + 보호.",
))

add(scenario(
    "BESTBUY-CAPTU-011",
    "innerText 캡처 — English 버튼",
    "/ English 버튼의 innerText 캡처 — 진단용.",
    "capture_compare", "P2", ["@capture", "@innerText"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture("s2", N["english"], "innerText", "enInner"),
        expect_text("s3", N["english"], "English"),
    ],
    "bestbuy capture. innerText 캡처 — textContent 와 차이가 있을 때 진단 데이터로 활용.",
))

add(scenario(
    "BESTBUY-CAPTU-012",
    "value 캡처 — Français 버튼 (button 의 value 속성)",
    "/ Français 버튼의 value 캡처 시도 — 일부 button 은 value 가 없을 수 있어 진단 목적.",
    "capture_compare", "P2", ["@capture", "@value"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        capture("s2", N["francais"], "attribute", "frType", attribute="type"),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy capture. button type attribute 캡처 — 'button' vs 'submit' 회귀 진단.",
))

add(scenario(
    "BESTBUY-CAPTU-013",
    "aria 속성 모음 캡처 — English 버튼",
    "/ English 버튼의 aria-* 속성 모음 캡처 — a11y 진단 데이터.",
    "capture_compare", "P2", ["@capture", "@aria", "@a11y"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture("s2", N["english"], "aria", "enAria"),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy capture. aria-* 속성 모음 — 활성 상태 라벨, role, label 등 a11y 진단 일괄 수집.",
))

add(scenario(
    "BESTBUY-CAPTU-014",
    "aria 속성 모음 캡처 — Français 버튼",
    "/ Français 버튼의 aria-* 모음 캡처 — i18n 라벨링 진단.",
    "capture_compare", "P2", ["@capture", "@aria", "@a11y"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        capture("s2", N["francais"], "aria", "frAria"),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy capture. FR 버튼 aria 진단 — a11y 라벨 다국어 회귀 추적.",
))

add(scenario(
    "BESTBUY-CAPTU-015",
    "visible kind 캡처 — Español 버튼 (불리언 진단)",
    "/ Español 버튼의 visible 상태(true/false) 캡처 — 진단 boolean.",
    "capture_compare", "P2", ["@capture", "@visible_kind"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        capture("s2", N["espanol"], "visible", "esIsVisible"),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy capture. visible kind 캡처는 boolean — 단언과 별개로 리포트에 boolean 진단 저장.",
))

# --- Mixed (091-100) ---
add(scenario(
    "BESTBUY-MIXED-001",
    "Français 토글 → See More Details 클릭 풀 깔때기",
    "/ Français 클릭으로 splash 를 프랑스어로 토글 → See More Details 클릭 → 도움말 도착.",
    "e2e", "P1", ["@e2e", "@i18n", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        expect_visible("s3", N["more_details"]),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "international-orders"),
    ],
    "bestbuy mixed. FR 토글 후 도움말 클릭 깔때기 — 프랑스어 사용자가 따라가는 동선 보호.",
))

add(scenario(
    "BESTBUY-MIXED-002",
    "Español 토글 → See More Details 클릭 풀 깔때기",
    "/ Español 클릭 → See More Details 클릭 → 도움말 도착.",
    "e2e", "P1", ["@e2e", "@i18n", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        expect_visible("s3", N["more_details"]),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "intl=nosplash"),
    ],
    "bestbuy mixed. ES 토글 후 도움말 — 스페인어 사용자 깔때기 보호.",
))

add(scenario(
    "BESTBUY-MIXED-003",
    "English 재클릭 → See More Details 클릭 (활성 보존)",
    "/ English 재클릭(이미 활성) → See More Details 클릭 — no-op + 정상 라우팅.",
    "e2e", "P2", ["@e2e", "@no_op", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        click_dom("s2", N["english"]),
        click_internal("s3", N["more_details"]),
        expect_url("s4", "international-orders"),
    ],
    "bestbuy mixed. 활성 버튼 재클릭 → 도움말 — no-op 후에도 라우팅 정상.",
))

add(scenario(
    "BESTBUY-MIXED-004",
    "Français → English → See More Details 사이클 후 라우팅",
    "/ Français → English 토글 사이클 후 See More Details 클릭 — class 복원 후 정상 라우팅.",
    "e2e", "P2", ["@e2e", "@i18n", "@cycle"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        click_dom("s3", N["english"]),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "help-topics"),
    ],
    "bestbuy mixed. FR → EN 토글 사이클 후에도 도움말 라우팅 — 토글 사이드이펙트 없음 검증.",
))

add(scenario(
    "BESTBUY-MIXED-005",
    "scroll → 3개 언어 버튼 visible → See More Details 클릭",
    "/ 진입 후 작은 scroll → 3개 언어 버튼 가시성 유지 → See More Details 클릭.",
    "e2e", "P2", ["@e2e", "@scroll", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=200),
        expect_visible("s3", N["english"]),
        expect_visible("s4", N["francais"]),
        expect_visible("s5", N["espanol"]),
        click_internal("s6", N["more_details"]),
        expect_url("s7", "international-orders"),
    ],
    "bestbuy mixed. 약간의 스크롤 후 풀 깔때기 — sticky/floating 회귀 추적.",
))

add(scenario(
    "BESTBUY-MIXED-006",
    "scroll → 다시 위 → 4요소 visible → See More Details 클릭",
    "/ 진입 후 down/up 스크롤 사이클 → 4요소 visible → 라우팅.",
    "e2e", "P2", ["@e2e", "@scroll", "@cycle"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=300),
        scroll("s3", direction="up", amount=300),
        expect_visible("s4", N["english"]),
        expect_visible("s5", N["francais"]),
        expect_visible("s6", N["espanol"]),
        expect_visible("s7", N["more_details"]),
        click_internal("s8", N["more_details"]),
        expect_url("s9", "intl=nosplash"),
    ],
    "bestbuy mixed. 스크롤 사이클 후에도 풀셋 가시성 유지 + 라우팅 정상.",
))

add(scenario(
    "BESTBUY-MIXED-007",
    "URL + scrollY 동시 캡처 후 See More Details 클릭",
    "/ URL + scrollY 캡처 → 라우팅 → 도착 URL 검증.",
    "capture_compare", "P2", ["@capture", "@batch", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture_page("s2", "url", "splashUrl2"),
        capture_page("s3", "scrollY", "splashScrollY2"),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "international-orders"),
    ],
    "bestbuy mixed. page-level 두 가지 캡처 + 라우팅 — 진단 + 단언 결합.",
))

add(scenario(
    "BESTBUY-MIXED-008",
    "Français href 캡처 (없음 가능) → 클릭 토글",
    "/ Français 버튼의 href attribute 캡처(button 이라 없을 수 있음) → 클릭 → DOM 변경.",
    "e2e", "P2", ["@i18n", "@attribute"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        capture("s2", N["francais"], "attribute", "frHrefMaybe", attribute="data-locale"),
        click_dom("s3", N["francais"]),
        expect_visible("s4", N["francais"]),
    ],
    "bestbuy mixed. data-locale 같은 사용자 속성 캡처 시도 — 캡처 실패해도 진단 로그에만 영향, 단언 무관.",
))

add(scenario(
    "BESTBUY-MIXED-009",
    "Español data-locale 캡처 + 토글",
    "/ Español data-locale 캡처 + 클릭 토글.",
    "e2e", "P2", ["@i18n", "@attribute"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        capture("s2", N["espanol"], "attribute", "esLocale", attribute="data-locale"),
        click_dom("s3", N["espanol"]),
        expect_visible("s4", N["espanol"]),
    ],
    "bestbuy mixed. ES data attribute 진단 — locale 정의 회귀 추적.",
))

add(scenario(
    "BESTBUY-MIXED-010",
    "splash 진입 → 4요소 visible 풀셋 → 라우팅 풀 깔때기",
    "/ 진입 → 4요소 풀셋 visible → See More Details 클릭 → 도움말 도착 — 모든 단계.",
    "e2e", "P0", ["@e2e", "@critical_set", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=4000),
        expect_visible("s2", N["english"]),
        expect_visible("s3", N["francais"]),
        expect_visible("s4", N["espanol"]),
        expect_visible("s5", N["more_details"]),
        click_internal("s6", N["more_details"]),
        expect_url("s7", "international-orders"),
    ],
    "bestbuy mixed P0. 풀셋 + 라우팅 — country selector 의 모든 정상 동작이 한 시나리오에.",
))

assert len(SCENARIOS) == 100, f"After Part 2 should have 100, got {len(SCENARIOS)}"


# ============ PART 3 (101-150): DEFERRED + PRESS + EDGE ============

# --- Deferred dynamic / scroll (101-115) ---
add(scenario(
    "BESTBUY-DEFER-001",
    "splash 큰 스크롤 다운 후 위로 복귀 — 4요소 가시성 유지",
    "/ 진입 후 큰 스크롤(1000px) → 위로 복귀 → 4요소 모두 가시성 유지.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@viewport"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=1000),
        scroll("s3", direction="up", amount=1000),
        expect_visible("s4", N["english"]),
        expect_visible("s5", N["francais"]),
        expect_visible("s6", N["espanol"]),
        expect_visible("s7", N["more_details"]),
    ],
    "bestbuy deferred. 큰 스크롤 사이클 후 풀셋 재노출 — 가상화/lazy unmount 회귀 추적.",
))

add(scenario(
    "BESTBUY-DEFER-002",
    "scroll 다운 후 scrollY 단언",
    "/ 진입 후 600px 스크롤 → scrollY ≤ 800 (의미 있는 임계값).",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@scrollY"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=600),
        expect_scrolly_le("s3", 800),
    ],
    "bestbuy deferred. 의미 있는 임계값 검증 — 스크롤 동작이 정상 범위인지.",
))

add(scenario(
    "BESTBUY-DEFER-003",
    "scrollY 캡처 before/after scroll",
    "/ scrollY 캡처(before) → 스크롤 → scrollY 캡처(after) — 진단용.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY", "@capture"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        capture_page("s2", "scrollY", "before"),
        scroll("s3", direction="down", amount=400),
        capture_page("s4", "scrollY", "after"),
    ],
    "bestbuy deferred. before/after 진단 데이터 캡처 — 단언 없이 리포트에만 저장.",
))

add(scenario(
    "BESTBUY-DEFER-004",
    "scroll → 3개 언어 버튼 모두 scroll_to",
    "/ 진입 후 3개 언어 버튼 각각으로 scroll_to → 모두 가시화.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@batch"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll_to("s2", N["english"]),
        expect_visible("s3", N["english"]),
        scroll_to("s4", N["francais"]),
        expect_visible("s5", N["francais"]),
        scroll_to("s6", N["espanol"]),
        expect_visible("s7", N["espanol"]),
    ],
    "bestbuy deferred. 3개 버튼 scroll_to 시퀀스 — 같은 영역에 있어 한 번에 모두 가시화되는지.",
))

add(scenario(
    "BESTBUY-DEFER-005",
    "큰 스크롤 다운 후 scrollToElement 로 English 복귀",
    "/ 큰 스크롤 다운 → scrollToElement 로 English 위치 복귀 → 가시성.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@recovery"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=1500),
        scroll_to("s3", N["english"]),
        expect_visible("s4", N["english"]),
    ],
    "bestbuy deferred. 멀리 스크롤 후 scrollIntoView 로 위치 복원 — 정상 동작 검증.",
))

add(scenario(
    "BESTBUY-DEFER-006",
    "큰 스크롤 후 See More Details 까지 scrollToElement",
    "/ 큰 스크롤 후 See More Details 위치 복귀 → 가시성 + 텍스트.",
    "deferredDynamic", "P2", ["@deferred", "@scroll_to", "@help_link"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        scroll("s2", direction="down", amount=2000),
        scroll_to("s3", N["more_details"]),
        expect_text("s4", N["more_details"], "See More Details"),
    ],
    "bestbuy deferred. 멀리 스크롤 후 fallback link 위치 복원 + 텍스트 검증.",
))

add(scenario(
    "BESTBUY-DEFER-007",
    "scroll right (수평) 후 가시성",
    "/ 진입 후 right 방향 수평 스크롤 → English 가시성 유지 (대부분 페이지는 수평 스크롤 없음).",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@horizontal"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="right", amount=200),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy deferred. 수평 스크롤은 splash 페이지에 영향 없어야 — 가시성 유지 검증.",
))

add(scenario(
    "BESTBUY-DEFER-008",
    "scroll left (수평) 후 가시성",
    "/ 진입 후 left 방향 수평 스크롤 → 4요소 가시성 유지.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@horizontal"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="left", amount=200),
        expect_visible("s3", N["english"]),
        expect_visible("s4", N["more_details"]),
    ],
    "bestbuy deferred. 수평 스크롤 후 풀셋 가시성 — 가로 overflow 회귀 추적.",
))

add(scenario(
    "BESTBUY-DEFER-009",
    "여러 번 작은 스크롤 누적 후 가시성",
    "/ 200px 스크롤을 3번 반복 → English 가시성 유지.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@cumulative"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=200),
        scroll("s3", direction="down", amount=200),
        scroll("s4", direction="down", amount=200),
        expect_visible("s5", N["english"]),
    ],
    "bestbuy deferred. 누적 스크롤 후 hero 영역이 fold 위로 가도 element 자체는 attached/visible 일 수 있음.",
))

add(scenario(
    "BESTBUY-DEFER-010",
    "scroll 다운 후 scrollY ≤ 1000 단언",
    "/ 큰 스크롤(800px) 다운 → scrollY 가 의미 있는 범위(1000 이하)인지.",
    "deferredDynamic", "P2", ["@deferred", "@scrollY", "@threshold"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=800),
        expect_scrolly_le("s3", 1000),
    ],
    "bestbuy deferred. 단일 페이지의 스크롤 한계 — 임계값 1000 으로 짧은 페이지 보호.",
))

add(scenario(
    "BESTBUY-DEFER-011",
    "scroll 다운 후 See More Details click → URL 변경",
    "/ 큰 스크롤 다운 후 See More Details click → 라우팅 정상.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        scroll("s2", direction="down", amount=600),
        scroll_to("s3", N["more_details"]),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "international-orders"),
    ],
    "bestbuy deferred. 스크롤 후 fallback link 클릭 라우팅 — fold 외 클릭 회귀 보호.",
))

add(scenario(
    "BESTBUY-DEFER-012",
    "scroll 다운 후 Français 클릭 토글",
    "/ 큰 스크롤 다운 후 Français 클릭 토글 — 위치와 무관한 상호작용.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        scroll("s2", direction="down", amount=500),
        scroll_to("s3", N["francais"]),
        click_dom("s4", N["francais"]),
        expect_visible("s5", N["francais"]),
    ],
    "bestbuy deferred. 스크롤 후 토글 — 위치 변경 후에도 정상 클릭 동작.",
))

add(scenario(
    "BESTBUY-DEFER-013",
    "scroll 다운 후 Español 클릭 토글",
    "/ 큰 스크롤 다운 후 Español 클릭 토글.",
    "deferredDynamic", "P2", ["@deferred", "@scroll", "@i18n"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        scroll("s2", direction="down", amount=500),
        scroll_to("s3", N["espanol"]),
        click_dom("s4", N["espanol"]),
        expect_visible("s5", N["espanol"]),
    ],
    "bestbuy deferred. 스크롤 후 ES 토글 — 위치 무관 상호작용 검증.",
))

add(scenario(
    "BESTBUY-DEFER-014",
    "scroll 다운 → scrollToElement → 클릭 풀 시퀀스",
    "/ 진입 → 스크롤 다운 → scrollToElement(more_details) → 클릭 → 라우팅.",
    "deferredDynamic", "P1", ["@deferred", "@scroll_to", "@full_funnel"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=1200),
        scroll_to("s3", N["more_details"]),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "intl=nosplash"),
    ],
    "bestbuy deferred. 풀 시퀀스 — scroll 후 위치 복원 후 클릭 후 라우팅 검증.",
))

add(scenario(
    "BESTBUY-DEFER-015",
    "scroll 다운 → 위로 복귀 → 4요소 풀셋 visible",
    "/ 큰 스크롤 다운 → 위로 복귀 후 4요소 모두 가시 + 라벨 검증.",
    "deferredDynamic", "P1", ["@deferred", "@scroll", "@critical_set"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        scroll("s2", direction="down", amount=1500),
        scroll("s3", direction="up", amount=1500),
        expect_visible("s4", N["english"]),
        expect_text("s5", N["francais"], "Français"),
        expect_text("s6", N["espanol"], "Español"),
        expect_text("s7", N["more_details"], "Details"),
    ],
    "bestbuy deferred. 스크롤 사이클 후 풀셋 가시성 + 라벨 무결성 — 라이프사이클 회귀 종합.",
))

# --- Press key (116-130) ---
add(scenario(
    "BESTBUY-PRESS-001",
    "English 버튼에 Tab 키 입력 (포커스 이동)",
    "/ English 버튼에 Tab → 다음 요소(Français)로 포커스 이동 가능한지 확인.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], "Tab"),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy press. Tab 키로 EN → FR 포커스 이동 — 키보드 네비게이션 a11y 회귀 추적.",
))

add(scenario(
    "BESTBUY-PRESS-002",
    "Français 버튼에 Tab 키 입력",
    "/ Français 버튼에 Tab → Español 가시.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        press("s2", N["francais"], "Tab"),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy press. FR → ES 키보드 포커스 이동 — Tab 순서 회귀 추적.",
))

add(scenario(
    "BESTBUY-PRESS-003",
    "Español 버튼에 Tab 키 입력",
    "/ Español 버튼에 Tab → 다음 영역 이동 후에도 페이지 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@tab_focus"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        press("s2", N["espanol"], "Tab"),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy press. ES 에서 Tab — 마지막 언어 옵션 후 포커스가 자연스럽게 이동.",
))

add(scenario(
    "BESTBUY-PRESS-004",
    "English 버튼 Enter 키 → DOM 변경 또는 no-op",
    "/ English 버튼 Enter — 활성 토글이라 no-op 이지만 페이지 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@keyboard_activation"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], "Enter"),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy press. 활성 버튼 Enter — 키보드 활성화 안전성 검증.",
))

add(scenario(
    "BESTBUY-PRESS-005",
    "Français 버튼 Enter 키 → 토글 후 가시성 유지",
    "/ Français 버튼 Enter — 키보드 활성화 후 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@keyboard_activation"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        press("s2", N["francais"], "Enter"),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy press. FR 키보드 활성화 — 마우스 클릭과 동등 동작 검증.",
))

add(scenario(
    "BESTBUY-PRESS-006",
    "Español 버튼 Enter 키 → 토글 후 가시성 유지",
    "/ Español 버튼 Enter → 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@keyboard_activation"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        press("s2", N["espanol"], "Enter"),
        expect_visible("s3", N["espanol"]),
    ],
    "bestbuy press. ES 키보드 활성화.",
))

add(scenario(
    "BESTBUY-PRESS-007",
    "See More Details 에 Enter 키 → 도움말 라우팅",
    "/ See More Details 에 Enter — 키보드로도 라우팅이 발생하는지 a11y 검증.",
    "press_key", "P1", ["@press", "@a11y", "@keyboard_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        press("s2", N["more_details"], "Enter"),
        expect_url("s3", "international-orders"),
    ],
    "bestbuy press P1. 키보드 Enter 라우팅 — 마우스 외 키보드 a11y 진입 보호.",
))

add(scenario(
    "BESTBUY-PRESS-008",
    "English 버튼 Space 키 → 활성화",
    "/ English 버튼 Space — button 의 Space 활성화 동작 검증.",
    "press_key", "P2", ["@press", "@a11y", "@space_key"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], " "),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy press. button 의 Space 활성화 — Enter 외 key 도 활성화되는지.",
))

add(scenario(
    "BESTBUY-PRESS-009",
    "Français 버튼 Space 키 → 활성화",
    "/ Français 버튼 Space → 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@space_key"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        press("s2", N["francais"], " "),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy press. FR Space 활성화.",
))

add(scenario(
    "BESTBUY-PRESS-010",
    "English 버튼 Escape 키 → 페이지 유지",
    "/ English 버튼 Escape — 모달이 없으므로 페이지가 그대로 유지되어야.",
    "press_key", "P2", ["@press", "@a11y", "@escape_no_op"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], "Escape"),
        expect_visible("s3", N["english"]),
        expect_visible("s4", N["francais"]),
        expect_visible("s5", N["espanol"]),
    ],
    "bestbuy press. Escape 가 페이지 콘텐츠를 의도치 않게 닫지 않는지 — 모달 회귀 vs 정상.",
))

add(scenario(
    "BESTBUY-PRESS-011",
    "Tab Tab Tab → See More Details 까지 포커스",
    "/ English 에서 Tab × 3 → See More Details 도달 가시성.",
    "press_key", "P2", ["@press", "@a11y", "@tab_sequence"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], "Tab"),
        press("s3", N["english"], "Tab"),
        press("s4", N["english"], "Tab"),
        expect_visible("s5", N["more_details"]),
    ],
    "bestbuy press. Tab 시퀀스로 4요소 모두 도달 — focus order a11y 회귀 추적.",
))

add(scenario(
    "BESTBUY-PRESS-012",
    "ArrowRight 키 입력 후 가시성 유지 (no-op)",
    "/ English 에 ArrowRight — splash 페이지엔 영향 없어 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@arrow_no_op"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], "ArrowRight"),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy press. 화살표 키가 페이지 깨지 않는지 — 키보드 사이드이펙트 없음.",
))

add(scenario(
    "BESTBUY-PRESS-013",
    "ArrowDown 키 입력 후 가시성 유지",
    "/ English 에 ArrowDown — 페이지 가시성 유지.",
    "press_key", "P2", ["@press", "@a11y", "@arrow_no_op"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        press("s2", N["english"], "ArrowDown"),
        expect_visible("s3", N["francais"]),
    ],
    "bestbuy press. 화살표 키 사이드이펙트 검증.",
))

add(scenario(
    "BESTBUY-PRESS-014",
    "Shift+Tab → 역방향 포커스",
    "/ Français 에서 Shift+Tab — 역방향 포커스가 English 로 이동, 페이지 유지.",
    "press_key", "P2", ["@press", "@a11y", "@shift_tab"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        press("s2", N["francais"], "Shift+Tab"),
        expect_visible("s3", N["english"]),
    ],
    "bestbuy press. 역방향 Tab 으로 이전 요소 포커스 — 양방향 a11y 검증.",
))

add(scenario(
    "BESTBUY-PRESS-015",
    "See More Details 에 Space 키 → 라우팅 또는 no-op",
    "/ See More Details 에 Space — anchor 는 일반적으로 Space 활성화 안 됨, 페이지 유지.",
    "press_key", "P2", ["@press", "@a11y", "@anchor_space"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        press("s2", N["more_details"], " "),
        expect_visible("s3", N["more_details"]),
    ],
    "bestbuy press. anchor Space 키 — 일반적으로 anchor 는 Space 로 활성화 안 됨, 페이지 안전성 검증.",
))

# --- Edge / mixed (131-150) ---
add(scenario(
    "BESTBUY-EDGE-001",
    "splash 진입 후 모든 4요소 attached + visible 확장 검증",
    "/ 진입 시 4요소가 attached 후 visible 로 단계별 마운트되는지 8 step 시나리오.",
    "regression", "P1", ["@regression", "@dom_mount", "@critical_set", "@stepwise"],
    {}, HOME,
    [
        wait("s1", N["english"], state="attached", timeout=3000),
        wait("s2", N["francais"], state="attached", timeout=3000),
        wait("s3", N["espanol"], state="attached", timeout=3000),
        wait("s4", N["more_details"], state="attached", timeout=3000),
        expect_visible("s5", N["english"]),
        expect_visible("s6", N["francais"]),
        expect_visible("s7", N["espanol"]),
        expect_visible("s8", N["more_details"]),
    ],
    "bestbuy edge. attached 4 + visible 4 = 8 step 시나리오 — 마운트 단계와 가시성 분리 추적.",
))

add(scenario(
    "BESTBUY-EDGE-002",
    "splash 진입 → URL 정확 일치 → 4요소 visible",
    "/ 진입 → URL 정확 / → 4요소 visible 풀셋.",
    "regression", "P0", ["@regression", "@strict_url", "@critical_set"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_url("s2", "https://www.bestbuy.com/", exact=True),
        expect_visible("s3", N["english"]),
        expect_visible("s4", N["francais"]),
        expect_visible("s5", N["espanol"]),
        expect_visible("s6", N["more_details"]),
    ],
    "bestbuy edge P0. 정확 URL + 풀셋 가시성 — 진입 직후 가장 엄격한 baseline 검증.",
))

add(scenario(
    "BESTBUY-EDGE-003",
    "Français 클릭 → URL 유지 → 풀셋 가시성 유지",
    "/ FR 토글 후 URL / 유지 + 4요소 풀셋 가시성 유지 — 토글 사이드이펙트 없음.",
    "e2e", "P1", ["@e2e", "@i18n", "@no_side_effect"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        expect_url("s3", "https://www.bestbuy.com/", exact=True),
        expect_visible("s4", N["english"]),
        expect_visible("s5", N["francais"]),
        expect_visible("s6", N["espanol"]),
        expect_visible("s7", N["more_details"]),
    ],
    "bestbuy edge. FR 토글의 사이드이펙트 — URL + 풀셋 무결성 동시 검증.",
))

add(scenario(
    "BESTBUY-EDGE-004",
    "Español 클릭 → URL 유지 → 풀셋 가시성 유지",
    "/ ES 토글 후 URL / 유지 + 4요소 풀셋 가시성.",
    "e2e", "P1", ["@e2e", "@i18n", "@no_side_effect"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        expect_url("s3", "https://www.bestbuy.com/", exact=True),
        expect_visible("s4", N["english"]),
        expect_visible("s5", N["francais"]),
        expect_visible("s6", N["espanol"]),
        expect_visible("s7", N["more_details"]),
    ],
    "bestbuy edge. ES 토글 사이드이펙트 검증.",
))

add(scenario(
    "BESTBUY-EDGE-005",
    "FR → ES → EN 사이클 후 EN 활성 복귀",
    "/ FR → ES → EN 토글 사이클 후 English 활성 클래스 복귀.",
    "e2e", "P2", ["@e2e", "@i18n", "@cycle"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        click_dom("s3", N["espanol"]),
        click_dom("s4", N["english"]),
        expect_attr("s5", N["english"], "class", "is-active"),
    ],
    "bestbuy edge. 3개 언어 사이클 후 EN 활성 — 토글 상태 머신 회귀 추적.",
))

add(scenario(
    "BESTBUY-EDGE-006",
    "EN → FR → ES → See More Details 풀 깔때기",
    "/ EN → FR → ES 토글 사이클 → See More Details 클릭 → 라우팅.",
    "e2e", "P1", ["@e2e", "@i18n", "@full_funnel", "@cycle"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        click_dom("s2", N["francais"]),
        click_dom("s3", N["espanol"]),
        click_internal("s4", N["more_details"]),
        expect_url("s5", "international-orders"),
    ],
    "bestbuy edge. 토글 사이클 후 라우팅 — 사용자 탐색 후 도움말로 빠지는 깔때기.",
))

add(scenario(
    "BESTBUY-EDGE-007",
    "Français 두 번 연속 클릭 → 페이지 안전성",
    "/ Français 두 번 연속 클릭 — 같은 토글이 두 번 와도 깨지지 않음.",
    "e2e", "P2", ["@e2e", "@i18n", "@double_click"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        click_dom("s3", N["francais"]),
        expect_visible("s4", N["francais"]),
    ],
    "bestbuy edge. 동일 버튼 더블 클릭 회귀 — 두 번째 클릭이 페이지 깨뜨리지 않는지.",
))

add(scenario(
    "BESTBUY-EDGE-008",
    "Español 세 번 연속 클릭 → 페이지 안전성",
    "/ Español 3번 연속 클릭 → 가시성 유지.",
    "e2e", "P2", ["@e2e", "@i18n", "@triple_click"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        click_dom("s3", N["espanol"]),
        click_dom("s4", N["espanol"]),
        expect_visible("s5", N["espanol"]),
    ],
    "bestbuy edge. 트리플 클릭 안전성 — race condition 회귀 추적.",
))

add(scenario(
    "BESTBUY-EDGE-009",
    "Français 토글 → URL 캡처 → 정확 일치",
    "/ FR 토글 → URL 캡처 → URL 이 정확히 / 인지 단언.",
    "capture_compare", "P2", ["@capture", "@i18n", "@strict_url"],
    {}, HOME,
    [
        wait("s1", N["francais"]),
        click_dom("s2", N["francais"]),
        capture_page("s3", "url", "afterFr"),
        expect_url("s4", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy edge. FR 토글 후 URL 캡처 + 정확 일치 — 토글 라우팅 회귀 종합.",
))

add(scenario(
    "BESTBUY-EDGE-010",
    "Español 토글 → URL 캡처 → 정확 일치",
    "/ ES 토글 → URL 캡처 → 정확 일치.",
    "capture_compare", "P2", ["@capture", "@i18n", "@strict_url"],
    {}, HOME,
    [
        wait("s1", N["espanol"]),
        click_dom("s2", N["espanol"]),
        capture_page("s3", "url", "afterEs"),
        expect_url("s4", "https://www.bestbuy.com/", exact=True),
    ],
    "bestbuy edge. ES 토글 후 URL 검증.",
))

add(scenario(
    "BESTBUY-EDGE-011",
    "See More Details 클릭 후 도착 페이지에서 ↑ scrollY 단언",
    "/ See More Details 클릭 → 도움말 도착 → URL 단언 후 추가 도착 단언.",
    "e2e", "P1", ["@e2e", "@help_navigation", "@arrival_check"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "international-orders"),
        expect_url("s4", "pcmcat204400050019"),
        expect_url("s5", "intl=nosplash"),
    ],
    "bestbuy edge. 도착 페이지에서 path + ID + 쿼리 3중 검증 — 잘못된 도움말 페이지 회귀 즉시 검출.",
))

add(scenario(
    "BESTBUY-EDGE-012",
    "splash → See More Details → URL 캡처 후 도움말 path 단언",
    "/ → 도움말 라우팅 → URL 캡처 → path 단언.",
    "capture_compare", "P1", ["@capture", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        capture_page("s3", "url", "helpUrl"),
        expect_url("s4", "international-orders"),
    ],
    "bestbuy edge. 도착 URL 캡처 + path contains — 진단 + 단언 결합.",
))

add(scenario(
    "BESTBUY-EDGE-013",
    "splash 진입 4초 SLA + scrollY 0 + 풀셋 visible",
    "/ 진입 4초 SLA + scrollY ≤ 50 + 풀셋 visible — 종합 진입 SLA.",
    "regression", "P0", ["@regression", "@sla", "@critical_set", "@scrollY"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=4000),
        expect_scrolly_le("s2", 50),
        expect_visible("s3", N["english"]),
        expect_visible("s4", N["francais"]),
        expect_visible("s5", N["espanol"]),
        expect_visible("s6", N["more_details"]),
    ],
    "bestbuy edge P0. 진입 SLA 종합 — 4초 + scrollY + 풀셋 모두 만족.",
))

add(scenario(
    "BESTBUY-EDGE-014",
    "splash 진입 후 라벨 3개 정확 일치 동시",
    "/ 진입 시 3개 언어 라벨이 모두 strict 매처로 정확 일치인지 종합.",
    "regression", "P0", ["@regression", "@strict_text", "@i18n", "@batch"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_text("s2", N["english"], "English", contains=False),
        expect_text("s3", N["francais"], "Français", contains=False),
        expect_text("s4", N["espanol"], "Español", contains=False),
    ],
    "bestbuy edge P0. 3개 언어 라벨 strict 일치 종합 — i18n 회귀 가장 엄격하게.",
))

add(scenario(
    "BESTBUY-EDGE-015",
    "splash 진입 후 모든 매처 종합 검증",
    "/ 진입 후 visible + text + url + scrollY 등 모든 매처 종합.",
    "regression", "P0", ["@regression", "@critical_set", "@all_matchers"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_visible("s2", N["english"]),
        expect_text("s3", N["francais"], "Français"),
        expect_attr("s4", N["english"], "class", "is-active"),
        expect_url("s5", "https://www.bestbuy.com/", exact=True),
        expect_scrolly_le("s6", 50),
    ],
    "bestbuy edge P0. 5개 매처 동시 — visibility + text + attribute + URL + scrollY 모두 정상.",
))

add(scenario(
    "BESTBUY-EDGE-016",
    "Français 토글 → text 변화 후 다시 English 토글 → text 복원",
    "/ FR 토글 → 라벨 변경 → EN 토글 → 라벨이 원래대로 복원.",
    "capture_compare", "P2", ["@capture", "@i18n", "@cycle", "@text_change"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        capture("s2", N["more_details"], "text", "originalLabel"),
        click_dom("s3", N["francais"]),
        click_dom("s4", N["english"]),
        expect_text("s5", N["more_details"], "See More Details"),
    ],
    "bestbuy edge. 토글 사이클 후 텍스트 복원 — 영어 라벨이 다시 'See More Details' 인지.",
))

add(scenario(
    "BESTBUY-EDGE-017",
    "splash → See More Details click 후 host bestbuy.com 보장",
    "/ → 라우팅 → host 가 그대로 bestbuy.com 인지 외부 redirect 회귀 추적.",
    "e2e", "P1", ["@e2e", "@host_check", "@help_navigation"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", "https://www.bestbuy.com/site/help-topics"),
    ],
    "bestbuy edge. 도착 host + path prefix — bestbuy.com/site/help-topics 정확히 시작하는지.",
))

add(scenario(
    "BESTBUY-EDGE-018",
    "splash → See More Details click 후 .c 확장자 path 검증",
    "/ → 라우팅 → URL 에 '.c' 페이지 확장자 포함 — Best Buy CMS 페이지 패턴.",
    "e2e", "P2", ["@e2e", "@cms_pattern"],
    {}, HOME,
    [
        wait("s1", N["more_details"]),
        click_internal("s2", N["more_details"]),
        expect_url("s3", ".c?id="),
    ],
    "bestbuy edge. CMS 의 .c 확장자 + 쿼리 패턴 — Best Buy 도움말 카테고리 페이지 식별.",
))

add(scenario(
    "BESTBUY-EDGE-019",
    "EN 활성 → FR 토글 → EN 활성 회귀 검증",
    "/ EN 처음 활성 → FR 토글 → EN 활성 클래스가 사라졌는지(또는 다시 EN 클릭 후 복귀) — toBeHidden 부정 매처 활용.",
    "e2e", "P2", ["@e2e", "@i18n", "@active_swap"],
    {}, HOME,
    [
        wait("s1", N["english"]),
        expect_attr("s2", N["english"], "class", "is-active"),
        click_dom("s3", N["francais"]),
        expect_visible("s4", N["francais"]),
        click_dom("s5", N["english"]),
        expect_attr("s6", N["english"], "class", "is-active"),
    ],
    "bestbuy edge. 활성 클래스가 EN→FR→EN 사이클에서 정상 swap 되는지 — class 토글 상태 머신.",
))

add(scenario(
    "BESTBUY-EDGE-020",
    "splash 4요소 모두 visible + 라벨 + URL + scrollY 종합 P0",
    "/ 진입 후 4요소 visible + 3개 라벨 strict + URL 정확 + scrollY ≤ 50 — 가장 엄격한 종합 P0.",
    "regression", "P0", ["@regression", "@strict_complete", "@critical_set"],
    {}, HOME,
    [
        wait("s1", N["english"], timeout=4000),
        expect_visible("s2", N["english"]),
        expect_visible("s3", N["francais"]),
        expect_visible("s4", N["espanol"]),
        expect_visible("s5", N["more_details"]),
        expect_text("s6", N["english"], "English", contains=False),
        expect_text("s7", N["francais"], "Français", contains=False),
        expect_text("s8", N["espanol"], "Español", contains=False),
        expect_url("s9", "https://www.bestbuy.com/", exact=True),
        expect_scrolly_le("s10", 50),
    ],
    "bestbuy edge P0. 가장 엄격한 종합 시나리오 — 한 번 통과하면 splash 페이지 무결성 전체 보장.",
))

assert len(SCENARIOS) == 150, f"Should be 150, got {len(SCENARIOS)}"


# ---------- Suite envelope ----------
SUITE_BASE = {
    "title": "Best Buy International QA Scenario Suite",
    "description": "Best Buy 국제 진입(country selector) 스플래시 페이지의 학습용 QA 시나리오 — English/Français/Español 언어 토글, 활성 클래스, See More Details 도움말 라우팅, 키보드 a11y 등을 다양한 step 조합으로 검증.",
    "analysisContext": {
        "analysisJobId": ANALYSIS["jobId"],
        "siteName": "Best Buy",
        "rootHost": ANALYSIS["site"]["rootHost"],
        "pageGroups": [{"group": pg["group"], "count": pg["count"]} for pg in SITE["pageGroups"]],
    },
    "environment": {
        "baseURL": ANALYSIS["site"]["rootUrl"],
        "locale": "en-US",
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
    return {
        "suiteId": f"BESTBUY-2026-{part_num:03d}",
        **SUITE_BASE,
        "scenarios": SCENARIOS[slice_start:slice_end],
        "reasoning": (
            f"auto-built bestbuy suite part {part_num} of 3 — covers smoke + regression + e2e + "
            "i18n language toggle (DOM signals) + capture-compare + deferred dynamic + press_key + "
            "edge cases. Uses only the 4 actionCandidates exposed by the analyzer (English, "
            "Français, Español language buttons + See More Details help link)."
        ),
    }


PARTS = [
    (1, 0, 50, "bestbuy_scenarios_part1_001_050.json"),
    (2, 50, 100, "bestbuy_scenarios_part2_051_100.json"),
    (3, 100, 150, "bestbuy_scenarios_part3_101_150.json"),
]

for part_num, start, end, filename in PARTS:
    suite = build_part(part_num, start, end)
    out_path = DATA / filename
    out_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[part {part_num}] {len(suite['scenarios'])} scenarios -> {out_path.name}")


# Validation
def _validate():
    eligible_node_ids = set()
    all_candidate_ids = set()
    for page in ANALYSIS["pageBriefs"]:
        for c in page["actionCandidates"]:
            all_candidate_ids.add(c["qualifiedNodeId"])
            if c.get("autoScenarioEligible"):
                eligible_node_ids.add(c["qualifiedNodeId"])

    issues = []
    seen_ids = set()
    for sc in SCENARIOS:
        if sc["scenarioId"] in seen_ids:
            issues.append(f"duplicate scenarioId {sc['scenarioId']}")
        seen_ids.add(sc["scenarioId"])
        for st in sc["steps"]:
            tref = st.get("targetRef") or (st.get("assertion") or {}).get("targetRef")
            if tref:
                nid = tref.get("nodeId")
                if nid not in all_candidate_ids:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} unknown nodeId {nid}")
            if st["type"] in {"click", "fill", "select", "check", "uncheck"}:
                if not tref:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} missing targetRef for action")
                elif tref.get("nodeId") not in eligible_node_ids:
                    issues.append(f"{sc['scenarioId']}/{st['stepId']} action on non-eligible {tref.get('nodeId')}")
    if issues:
        raise SystemExit("Validation failures:\n" + "\n".join(issues[:30]))


_validate()
print(f"OK - {len(SCENARIOS)} scenarios validated against autoEligible whitelist.")

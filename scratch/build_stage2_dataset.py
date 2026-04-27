#!/usr/bin/env python3
"""
Stage 2 학습 데이터 빌더 (v2 — 11개 사이트 확장).

입력:
  - testInput/final-report-{site}.json (11개)
  - scratch/reference-qa-{site}.json (11개, 사용자 검증 통과)
  - files/qa-sft-train.jsonl + qa-sft-val.jsonl (기존 26개)

증강:
  1. full_suite: 11 (한 사이트당 1)
  2. subset: 사이트당 ~3 focus 그룹 = ~30
  3. single_scenario: 사이트당 ~5 카테고리 (@virtual 제외) = ~55
  4. paraphrase: 각 예제마다 instruction 3가지로 증강 (×3)
  5. 기존 26 예제 합산

출력:
  scratch/qa-sft-train.jsonl
  scratch/qa-sft-val.jsonl
  scratch/qa-sft-train.with-meta.jsonl
  scratch/qa-sft-val.with-meta.jsonl
"""
from __future__ import annotations
import copy
import hashlib
import json
import random
from pathlib import Path

random.seed(42)

BASE = Path(r"c:/Users/SSAFY/Documents/A101 테스트/vertex_Gemma4")
TEST_INPUT = BASE / "testInput"
SCRATCH = BASE / "scratch"
EXISTING = BASE / "files"

SITES = ["toss", "zigbang", "sendbird", "baemin", "dunamu", "daangn",
         "moloco", "yanolja", "line", "kakao", "naver"]


# ─────────────────────────────────────────────────────────────
# 1. Instruction 템플릿 (paraphrase 증강용 — full_suite 4종)
# ─────────────────────────────────────────────────────────────
INSTR_FULL_V1 = """당신은 QA 자동화 전문가입니다. 아래 웹페이지 분석 결과(final-report JSON)를 입력으로 받아, Playwright 기반 QA 실행 계약 v2.0에 따른 실행 가능한 QA 시나리오 스위트를 JSON으로 생성하세요.

[계약 요약]
- 스텝 타입(12): goto, fill, click, expect, capture, scroll, scrollToElement, waitFor, select, check, uncheck, press
- 매처(13): toHaveURL, toContainURL, toBeVisible, toBeHidden, toHaveText, toContainText, toHaveValue, toHaveAttribute, toHaveCountGreaterThan, toChangeFromStored, textOrAriaStateChanged, toHaveScrollYLessThanOrEqual, toSatisfyAny
- 캡처 kind(10): text, innerText, textContent, value, attribute, aria, screenshot, visible, url, scrollY
- 시그널(7): urlChanged, urlChangedOptional, networkRequest, domChanged, domChangedOptional, scrollChanged, elementVisible
- 네임스페이스(4): data.*, captured.*, credential.*, runtime.*
- 로케이터 해석: targetRef.nodeId → analysisRef(우선) → locatorFallback → failed

[입력 final-report]
{input_json}

[지시]
계약 전체(12 스텝·13 매처·10 캡처·7 시그널)를 커버하는 종합 QA 스위트 JSON을 생성하세요. analysisContext.analysisJobId는 입력의 jobId와 일치시키고, 분석에서 발견된 locator를 locatorFallback으로 사용하세요. JSON 외 다른 설명은 포함하지 마세요."""

INSTR_FULL_V2 = """다음은 Playwright 기반 웹페이지 분석 산출물(final-report)입니다. 이를 입력으로 사용하여 QA 실행 계약 v2.0 스키마를 따르는 종합 테스트 스위트를 JSON 형식으로 작성해주세요.

준수 사항:
- 12개 스텝 타입(goto/fill/click/expect/capture/scroll/scrollToElement/waitFor/select/check/uncheck/press)을 적절히 사용
- 13개 매처와 10개 capture kind, 7개 expectedSignal 화이트리스트만 사용
- targetRef.nodeId는 입력 final-report의 elements 목록에서 가져온 실측 ID여야 함
- analysisContext.analysisJobId는 입력 jobId와 정확히 일치시킴
- 출력은 순수 JSON 객체 하나만 (마크다운 코드 펜스/설명 텍스트 금지)

[final-report 입력]
{input_json}"""

INSTR_FULL_V3 = """Web QA 시나리오 자동 생성 작업입니다.

목표: 아래 final-report.json (Playwright 분석 결과) 을 보고, 이 페이지에 대한 회귀 테스트 스위트를 v2.0 계약에 맞춰 작성하세요.

요구사항:
1. 8~12개 시나리오로 구성 (priority P0/P1/P2/P3 골고루)
2. 12 step type / 13 matcher / 10 capture kind / 7 signal 화이트리스트 준수
3. 실제 페이지에 없는 인터랙션(폼 등)은 @virtual 태그로 명시
4. defaults.safety._note 에 사이트별 외부 도메인 정책 설명
5. 출력은 JSON 한 개만, 다른 텍스트 금지

[final-report]
{input_json}"""

INSTR_FULL_V4 = """Playwright QA 실행 계약 v2.0 기반 시나리오 스위트 생성 태스크.

[입력]
final-report (웹페이지 구조 분석):
{input_json}

[출력 규약]
- 단일 JSON 객체. 루트 키: suiteId, title, description, analysisContext, environment, defaults, scenarios
- analysisContext.analysisJobId 는 입력 jobId와 동일
- environment.baseURL = "https://" + 입력 page.hostname
- 각 시나리오는 _comment, _covers, scenarioId, title, priority, tags, preconditions, steps 포함
- 화이트리스트 준수 (스텝/매처/캡처/시그널)
- JSON 외 텍스트 출력 금지"""


INSTR_SUBSET_V1 = """당신은 QA 자동화 전문가입니다. 아래 웹페이지 분석 결과를 바탕으로 Playwright 기반 QA 실행 계약 v2.0에 따른 QA 시나리오 스위트를 JSON으로 생성하세요.

[입력 final-report]
{input_json}

[집중 영역]
{focus}

[지시]
위 집중 영역에 해당하는 시나리오만 포함한 QA 스위트 JSON을 생성하세요. JSON 외 다른 설명은 포함하지 마세요."""

INSTR_SUBSET_V2 = """다음 final-report 을 분석하여 **{focus}** 에 집중한 QA 스위트를 작성하세요. 계약 v2.0 화이트리스트(12 스텝/13 매처/10 capture/7 signal)만 사용하고, 순수 JSON 한 개만 출력하세요.

[final-report]
{input_json}"""

INSTR_SUBSET_V3 = """[task]
이 페이지(final-report 첨부)에서 {focus} 영역만 검증하는 회귀 스위트가 필요합니다. v2.0 스키마 준수, JSON 단일 출력.

[final-report]
{input_json}"""


INSTR_SINGLE_V1 = """당신은 QA 자동화 전문가입니다. 아래 웹페이지 분석 결과를 보고, Playwright 기반 QA 실행 계약 v2.0에 맞는 시나리오 **하나**를 JSON으로 생성하세요.

[입력 final-report]
{input_json}

[목표 시나리오]
{goal}

[지시]
위 목표를 검증하는 단일 시나리오 객체를 JSON으로 출력하세요. 형식은 {{"scenarioId": ..., "title": ..., "priority": ..., "tags": [...], "preconditions": [...], "steps": [...]}} 입니다. JSON 외 다른 설명은 포함하지 마세요."""

INSTR_SINGLE_V2 = """final-report 입력을 보고 "{goal}" 을 검증하는 단일 QA 시나리오 객체(JSON)를 작성하세요. 계약 v2.0 화이트리스트 준수. 시나리오 객체 외 다른 텍스트 금지.

[final-report]
{input_json}"""

INSTR_SINGLE_V3 = """[목표] {goal}
[입력 final-report]
{input_json}

[출력] 위 목표 한 가지만 검증하는 시나리오 객체 한 개. JSON 단일 객체만, 코드 펜스 없이."""


FULL_TEMPLATES = [INSTR_FULL_V1, INSTR_FULL_V2, INSTR_FULL_V3, INSTR_FULL_V4]
SUBSET_TEMPLATES = [INSTR_SUBSET_V1, INSTR_SUBSET_V2, INSTR_SUBSET_V3]
SINGLE_TEMPLATES = [INSTR_SINGLE_V1, INSTR_SINGLE_V2, INSTR_SINGLE_V3]


# ─────────────────────────────────────────────────────────────
# 2. 시나리오 분류 (subset/single 분할용)
# ─────────────────────────────────────────────────────────────
def classify_scenario(scenario_id: str) -> str:
    sid = scenario_id.upper()
    if "SEARCH" in sid: return "search"
    if "NEGATIVE" in sid or "NEG" in sid: return "negative"
    if "LOGIN" in sid or "AUTH" in sid: return "login"
    if "NAV" in sid or "GNB" in sid or "TAB" in sid or "MENU" in sid: return "navigation"
    if "SCROLL" in sid: return "scroll"
    if "DROPDOWN" in sid or "TOG" in sid or "TOGGLE" in sid: return "dropdown"
    if "MODAL" in sid: return "modal"
    if "CAROUSEL" in sid: return "carousel"
    if "FOOTER" in sid: return "footer"
    if "EXTERNAL" in sid: return "external_link"
    if "FORM" in sid: return "form"
    if "I18N" in sid or "LANG" in sid: return "i18n"
    if "HERO" in sid: return "hero"
    if "CTA" in sid or "DOWNLOAD" in sid: return "cta"
    if "META" in sid or "SEO" in sid: return "meta"
    if "A11Y" in sid or "ACCESS" in sid: return "a11y"
    if "SECTION" in sid or "HDR" in sid or "HEADER" in sid: return "section"
    if "STATE" in sid or "CHANGE" in sid: return "state_change"
    if "NEWS" in sid or "ARTICLE" in sid: return "content"
    return "misc"


CATEGORY_GOAL = {
    "search": "검색 input fill 및 결과 페이지 이동 검증",
    "negative": "결제/거래 폼 부재 + 핵심 요소 노출 보장 (네거티브)",
    "login": "로그인 진입 또는 외부 auth-host 이동 검증",
    "navigation": "헤더/GNB 메뉴 navigation 동작 검증",
    "scroll": "스크롤 동작 + scrollY 매처 검증",
    "dropdown": "드롭다운 토글 aria/text 상태 변화 검증",
    "modal": "트리거 클릭 후 모달 노출 검증",
    "carousel": "캐러셀 prev/next 버튼 동작 검증",
    "footer": "푸터 영역 링크/버튼 검증",
    "external_link": "외부 도메인 링크 href + 이동 검증",
    "form": "폼 입력 (fill/select/check/uncheck/press) 동작",
    "i18n": "다국어 토글 (KOR/ENG) URL 변경 검증",
    "hero": "히어로 헤딩 다층 캡처 + 매처 검증",
    "cta": "CTA 버튼 가시성 + 클릭 검증",
    "meta": "페이지 메타 (title/타이틀) 검증",
    "a11y": "접근성 skip-link 검증",
    "section": "섹션/헤더 가시성 + 스크린샷 캡처",
    "state_change": "상태 변화 (textOrAriaStateChanged/toChangeFromStored)",
    "content": "콘텐츠 (뉴스/카테고리) 리스트 검증",
    "misc": "기타 인터랙션 검증",
}


# ─────────────────────────────────────────────────────────────
# 3. Subset 그룹 정의 (focus 그룹별 카테고리 매핑)
# ─────────────────────────────────────────────────────────────
SUBSET_GROUPS = [
    ("검색 및 네거티브 케이스", {"search", "negative"}),
    ("네비게이션 및 헤더 영역", {"navigation", "section", "hero", "i18n"}),
    ("CTA 및 외부 도메인 링크", {"cta", "external_link", "download"}),
    ("드롭다운/모달/캐러셀 인터랙션", {"dropdown", "modal", "carousel", "state_change"}),
    ("폼 입력 및 푸터/접근성", {"form", "footer", "a11y", "meta"}),
    ("로그인 및 콘텐츠 영역", {"login", "content"}),
]


# ─────────────────────────────────────────────────────────────
# 4. 빌더
# ─────────────────────────────────────────────────────────────
def make_example(instr: str, output: dict | object, meta: dict) -> dict:
    return {
        "messages": [
            {"role": "user", "content": instr},
            {"role": "assistant", "content": json.dumps(output, ensure_ascii=False, indent=2)},
        ],
        "meta": meta,
    }


def build_for_site(site: str) -> list[dict]:
    """Build all examples for one site."""
    report = json.loads((TEST_INPUT / f"final-report-{site}.json").read_text(encoding="utf-8"))
    suite = json.loads((SCRATCH / f"reference-qa-{site}.json").read_text(encoding="utf-8"))
    report_str = json.dumps(report, ensure_ascii=False, indent=2)
    examples: list[dict] = []

    # (A) full_suite — paraphrase 4종
    for tpl_idx, tpl in enumerate(FULL_TEMPLATES):
        examples.append(make_example(
            tpl.format(input_json=report_str),
            suite,
            {"site": site, "example_type": "full_suite", "template": f"v{tpl_idx+1}",
             "num_scenarios": len(suite["scenarios"])},
        ))

    # (B) subset — focus 그룹별
    for focus_desc, categories in SUBSET_GROUPS:
        sub_scenarios = [s for s in suite["scenarios"]
                         if classify_scenario(s["scenarioId"]) in categories]
        if not sub_scenarios:
            continue
        sub_suite = copy.deepcopy(suite)
        sub_suite["scenarios"] = sub_scenarios
        sub_suite["suiteId"] = sub_suite["suiteId"].replace("COMPREHENSIVE", "SUBSET")
        sub_suite["title"] = f"{sub_suite['title']} [subset: {focus_desc}]"
        sub_suite["description"] = f"Subset focused on: {focus_desc}. Scenarios: {len(sub_scenarios)}"
        for tpl_idx, tpl in enumerate(SUBSET_TEMPLATES):
            examples.append(make_example(
                tpl.format(input_json=report_str, focus=focus_desc),
                sub_suite,
                {"site": site, "example_type": "subset", "template": f"v{tpl_idx+1}",
                 "focus": focus_desc, "num_scenarios": len(sub_scenarios)},
            ))

    # (C) single_scenario — @virtual 제외, 카테고리당 1개씩
    seen_cats: set[str] = set()
    picks: list[tuple[str, dict]] = []
    for sc in suite["scenarios"]:
        if "@virtual" in sc.get("tags", []):
            continue
        cat = classify_scenario(sc["scenarioId"])
        if cat in seen_cats:
            continue
        seen_cats.add(cat)
        picks.append((cat, sc))

    for cat, scenario in picks:
        goal = CATEGORY_GOAL.get(cat, cat)
        for tpl_idx, tpl in enumerate(SINGLE_TEMPLATES):
            examples.append(make_example(
                tpl.format(input_json=report_str, goal=goal),
                scenario,
                {"site": site, "example_type": "single_scenario", "template": f"v{tpl_idx+1}",
                 "category": cat, "scenario_id": scenario["scenarioId"]},
            ))

    return examples


def stable_hash(s: str) -> float:
    h = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return int(h[:12], 16) / float(0xFFFFFFFFFFFF)


def main():
    all_examples: list[dict] = []

    # 11 사이트 빌드
    by_site_count = {}
    for site in SITES:
        ex = build_for_site(site)
        by_site_count[site] = len(ex)
        all_examples.extend(ex)
        print(f"{site:12s} {len(ex):4d} examples")

    print(f"신규 생성: {len(all_examples)} examples")

    # 기존 26 예제 합산 (legacy 11번가/네이버 익명화 데이터 — 도메인 다양성 + 익명화 패턴 보존)
    legacy_count = 0
    for path in [EXISTING / "qa-sft-train.with-meta.jsonl", EXISTING / "qa-sft-val.with-meta.jsonl"]:
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                # legacy 마킹
                meta = rec.get("meta", {})
                meta["site"] = "legacy_" + str(meta.get("source_pair", "?"))
                rec["meta"] = meta
                all_examples.append(rec)
                legacy_count += 1
    print(f"Legacy 합산: {legacy_count} examples")

    print(f"총합: {len(all_examples)} examples")

    # train/val split (90/10, stable hash by user content)
    random.shuffle(all_examples)
    val = []
    train = []
    for ex in all_examples:
        user_text = ex["messages"][0]["content"]
        if stable_hash(user_text) < 0.10:
            val.append(ex)
        else:
            train.append(ex)
    # 최소 보장
    if len(val) < 5:
        val.extend(train[:5 - len(val)])
        train = train[5 - len(val):]

    # example_type 균형 — val에 각 type 최소 1개
    types_needed = {"full_suite", "subset", "single_scenario"} - {ex["meta"].get("example_type") for ex in val}
    for t in types_needed:
        for i, ex in enumerate(train):
            if ex["meta"].get("example_type") == t:
                val.append(ex)
                train.pop(i)
                break

    # site 균형 통계
    site_dist_train = {}
    site_dist_val = {}
    for ex in train:
        s = ex["meta"].get("site", "?")
        site_dist_train[s] = site_dist_train.get(s, 0) + 1
    for ex in val:
        s = ex["meta"].get("site", "?")
        site_dist_val[s] = site_dist_val.get(s, 0) + 1

    print(f"\nTrain {len(train)}  /  Val {len(val)}")
    print("Site distribution (train):", dict(sorted(site_dist_train.items())))
    print("Site distribution (val):", dict(sorted(site_dist_val.items())))

    # type 분포
    type_dist = {}
    for ex in train + val:
        t = ex["meta"].get("example_type", "?")
        type_dist[t] = type_dist.get(t, 0) + 1
    print("Type distribution:", type_dist)

    # 평균 길이
    sizes_user = [len(ex["messages"][0]["content"]) for ex in train]
    sizes_assistant = [len(ex["messages"][1]["content"]) for ex in train]
    print(f"avg user_len: {sum(sizes_user)//max(1,len(sizes_user))}자")
    print(f"avg assistant_len: {sum(sizes_assistant)//max(1,len(sizes_assistant))}자")
    print(f"max user_len: {max(sizes_user)}자")
    print(f"max assistant_len: {max(sizes_assistant)}자")

    # 출력 (with-meta + clean)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    for name, rows in [("qa-sft-train", train), ("qa-sft-val", val)]:
        # with-meta
        with (SCRATCH / f"{name}.with-meta.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        # clean (meta 제거)
        with (SCRATCH / f"{name}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                clean = {"messages": r["messages"]}
                f.write(json.dumps(clean, ensure_ascii=False) + "\n")
        print(f"  → {name}.jsonl ({len(rows)} rows)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Gemma4 2단계 파인튜닝 - Stage 2 학습 데이터 생성기

목적: final-report(JSON) → QA-senario(JSON) 변환 학습
원본: 2쌍 (11번가, 네이버)
출력: 익명화 + 증강으로 확장된 JSONL 학습 데이터

설계 원칙:
  1. 익명화: 사이트 식별자(도메인/브랜드명/jobId)를 중립 placeholder로 치환
     → "SampleShop/SamplePortal/example-shop-a.com" 등
     → final-report와 QA-senario를 SAME replacement table로 함께 치환하여
        analysisJobId 등 cross-reference 정합성 유지
  2. 구조 보존: 스키마(스텝 타입, 매처, 시그널, 캡처 kind) 불변
  3. 증강: 도메인 variant × 3, subset × N, single-scenario × M
  4. 세분화: full_suite / subset / single_scenario 세 수준 믹스

재현: python3 build-qa-sft-data.py
"""

import json
import random
import copy
from pathlib import Path

random.seed(42)

UPLOADS = Path("/mnt/user-data/uploads")
OUTPUTS = Path("/mnt/user-data/outputs")
OUTPUTS.mkdir(exist_ok=True)

# ────────────────────────────────────────────────────────────
# 1. 원본 로드
# ────────────────────────────────────────────────────────────
with open(UPLOADS / "final-report1.json", encoding="utf-8") as f:
    report1 = json.load(f)
with open(UPLOADS / "final-report2.json", encoding="utf-8") as f:
    report2 = json.load(f)
with open(UPLOADS / "QA_senario1.json", encoding="utf-8") as f:
    suite1 = json.load(f)
with open(UPLOADS / "QA_senario2.json", encoding="utf-8") as f:
    suite2 = json.load(f)

print(f"원본 페어 1: report={len(json.dumps(report1))}자, suite={len(json.dumps(suite1))}자, scenarios={len(suite1['scenarios'])}")
print(f"원본 페어 2: report={len(json.dumps(report2))}자, suite={len(json.dumps(suite2))}자, scenarios={len(suite2['scenarios'])}")

# ────────────────────────────────────────────────────────────
# 2. 익명화 치환표 빌더 - 도메인 variant별로 다른 placeholder
# ────────────────────────────────────────────────────────────
# 페어 1 (이커머스) 용 치환 후보
ECOMMERCE_VARIANTS = [
    {
        "site_ko": "SampleShop",   # 원: "11번가" - 한글 조사 호환 위해 영문 유지
        "site_en": "SHOP",         # 원: "11ST"
        "domain_main": "example-shop-a.com",
        "domain_search": "search.example-shop-a.com",
        "domain_deal": "deal.example-shop-a.com",
        "domain_plan": "plan.example-shop-a.com",
        "domain_phone": "phone.example-shop-a.com",
        "domain_buy": "buy.example-shop-a.com",
        "domain_member": "member.example-shop-a.com",
        "domain_login": "login.example-shop-a.com",
        "job_id": "JOB-ANON-ECOM-A",
    },
    {
        "site_ko": "DemoMart",
        "site_en": "MART",
        "domain_main": "example-mart-b.com",
        "domain_search": "search.example-mart-b.com",
        "domain_deal": "deal.example-mart-b.com",
        "domain_plan": "plan.example-mart-b.com",
        "domain_phone": "phone.example-mart-b.com",
        "domain_buy": "buy.example-mart-b.com",
        "domain_member": "member.example-mart-b.com",
        "domain_login": "login.example-mart-b.com",
        "job_id": "JOB-ANON-ECOM-B",
    },
    {
        "site_ko": "TestBazaar",
        "site_en": "BAZAAR",
        "domain_main": "example-bazaar-c.com",
        "domain_search": "search.example-bazaar-c.com",
        "domain_deal": "deal.example-bazaar-c.com",
        "domain_plan": "plan.example-bazaar-c.com",
        "domain_phone": "phone.example-bazaar-c.com",
        "domain_buy": "buy.example-bazaar-c.com",
        "domain_member": "member.example-bazaar-c.com",
        "domain_login": "login.example-bazaar-c.com",
        "job_id": "JOB-ANON-ECOM-C",
    },
]

# 페어 2 (포털) 용 치환 후보
PORTAL_VARIANTS = [
    {
        "site_upper": "PORTALSITE",  # 원: "NAVER"
        "site_ko": "SamplePortal",   # 원: "네이버"
        "domain_main": "example-portal-a.com",
        "domain_search": "search.example-portal-a.com",
        "domain_auth": "auth.example-portal-a.com",         # 원: nid.naver.com
        "domain_news": "news.example-portal-a.com",
        "domain_newsstand": "newsstand.example-portal-a.com",
        "domain_finance": "finance.example-portal-a.com",
        "domain_weather": "weather.example-portal-a.com",
        "domain_mobile": "m.example-portal-a.com",
        "domain_corp": "example-portalcorp.com",             # 원: navercorp.com
        "job_id": "JOB-ANON-PORTAL-A",
    },
    {
        "site_upper": "DEMOPORTAL",
        "site_ko": "DemoPortal",
        "domain_main": "demo-portal-b.com",
        "domain_search": "search.demo-portal-b.com",
        "domain_auth": "auth.demo-portal-b.com",
        "domain_news": "news.demo-portal-b.com",
        "domain_newsstand": "newsstand.demo-portal-b.com",
        "domain_finance": "finance.demo-portal-b.com",
        "domain_weather": "weather.demo-portal-b.com",
        "domain_mobile": "m.demo-portal-b.com",
        "domain_corp": "demo-portalcorp.com",
        "job_id": "JOB-ANON-PORTAL-B",
    },
    {
        "site_upper": "TESTPORTAL",
        "site_ko": "TestPortal",
        "domain_main": "test-portal-c.com",
        "domain_search": "search.test-portal-c.com",
        "domain_auth": "auth.test-portal-c.com",
        "domain_news": "news.test-portal-c.com",
        "domain_newsstand": "newsstand.test-portal-c.com",
        "domain_finance": "finance.test-portal-c.com",
        "domain_weather": "weather.test-portal-c.com",
        "domain_mobile": "m.test-portal-c.com",
        "domain_corp": "test-portalcorp.com",
        "job_id": "JOB-ANON-PORTAL-C",
    },
]


def build_ecom_replacements(variant):
    """페어 1 (이커머스) 치환표. 순서가 중요: 긴 문자열 먼저 치환해야 부분 매칭 사고 방지"""
    return [
        # jobId (가장 긴 것부터)
        ("2026-04-21T04-53-05-25b585cd", variant["job_id"]),
        # 서브도메인 포함 도메인 먼저 (긴 것부터)
        ("www.11st.co.kr", f"www.{variant['domain_main']}"),
        ("search.11st.co.kr", variant["domain_search"]),
        ("deal.11st.co.kr", variant["domain_deal"]),
        ("plan.11st.co.kr", variant["domain_plan"]),
        ("phone.11st.co.kr", variant["domain_phone"]),
        ("buy.11st.co.kr", variant["domain_buy"]),
        ("member.11st.co.kr", variant["domain_member"]),
        ("login.11st.co.kr", variant["domain_login"]),
        # 범용 도메인 (서브도메인 다 치환된 후)
        ("11st.co.kr", variant["domain_main"]),
        # 브랜드명 (한글 / 영문 대소문자)
        ("11번가", variant["site_ko"]),
        ("11ST", variant["site_en"]),
    ]


def build_portal_replacements(variant):
    """페어 2 (포털) 치환표"""
    return [
        ("2026-04-21T07-35-58-4d36b1cf", variant["job_id"]),
        ("www.naver.com", f"www.{variant['domain_main']}"),
        ("search.naver.com", variant["domain_search"]),
        ("nid.naver.com", variant["domain_auth"]),
        ("news.naver.com", variant["domain_news"]),
        ("newsstand.naver.com", variant["domain_newsstand"]),
        ("finance.naver.com", variant["domain_finance"]),
        ("weather.naver.com", variant["domain_weather"]),
        ("m.naver.com", variant["domain_mobile"]),
        ("navercorp.com", variant["domain_corp"]),
        ("naver.com", variant["domain_main"]),  # 남은 범용
        # 도메인 치환 이후 단독으로 남은 영문 식별자 처리
        # (예: step id "s18-capture-navercorp-href" 같은 경우)
        ("navercorp", variant["domain_corp"].replace(".com", "").replace(".", "-").replace("-", "")),
        ("NAVER", variant["site_upper"]),
        ("네이버", variant["site_ko"]),
    ]


def deep_replace(obj, replacements):
    """중첩 JSON 내 모든 문자열에 치환표를 순서대로 적용"""
    if isinstance(obj, dict):
        return {k: deep_replace(v, replacements) for k, v in obj.items()}
    if isinstance(obj, list):
        return [deep_replace(v, replacements) for v in obj]
    if isinstance(obj, str):
        for old, new in replacements:
            obj = obj.replace(old, new)
        return obj
    return obj


# ────────────────────────────────────────────────────────────
# 3. Instruction 템플릿 (MVP — 2~3종)
# ────────────────────────────────────────────────────────────
INSTR_FULL_SUITE = """당신은 QA 자동화 전문가입니다. 아래 웹페이지 분석 결과(final-report JSON)를 입력으로 받아, Playwright 기반 QA 실행 계약 v2.0에 따른 실행 가능한 QA 시나리오 스위트를 JSON으로 생성하세요.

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

INSTR_SUBSET = """당신은 QA 자동화 전문가입니다. 아래 웹페이지 분석 결과를 바탕으로 Playwright 기반 QA 실행 계약 v2.0에 따른 QA 시나리오 스위트를 JSON으로 생성하세요.

[입력 final-report]
{input_json}

[집중 영역]
{focus}

[지시]
위 집중 영역에 해당하는 시나리오만 포함한 QA 스위트 JSON을 생성하세요. JSON 외 다른 설명은 포함하지 마세요."""

INSTR_SINGLE = """당신은 QA 자동화 전문가입니다. 아래 웹페이지 분석 결과를 보고, Playwright 기반 QA 실행 계약 v2.0에 맞는 시나리오 **하나**를 JSON으로 생성하세요.

[입력 final-report]
{input_json}

[목표 시나리오]
{goal}

[지시]
위 목표를 검증하는 단일 시나리오 객체를 JSON으로 출력하세요. 형식은 {{"scenarioId": ..., "title": ..., "priority": ..., "tags": [...], "preconditions": [...], "steps": [...]}} 입니다. JSON 외 다른 설명은 포함하지 마세요."""


# ────────────────────────────────────────────────────────────
# 4. 시나리오 분류 (subset/single 증강용)
# ────────────────────────────────────────────────────────────
# scenarioId 접미사 → 집중 영역 매핑
def classify_scenario(scenario_id):
    """시나리오 ID 패턴으로 카테고리 분류"""
    sid = scenario_id.upper()
    if "SEARCH" in sid and "NEG" not in sid:
        return "search"
    if "NEG" in sid:
        return "negative"
    if "NAV" in sid or "HEADER" in sid or "TAB" in sid:
        return "navigation"
    if "SCROLL" in sid or "TOPBTN" in sid:
        return "scroll"
    if "ELEM" in sid or "KBD" in sid:
        return "element"
    if "FORM" in sid:
        return "form"
    if "SEO" in sid:
        return "seo"
    if "A11Y" in sid or "ACCESS" in sid:
        return "a11y"
    if "PERF" in sid or "SLA" in sid:
        return "performance"
    if "FOOTER" in sid:
        return "footer"
    if "SEC-" in sid or "PROMO" in sid or "CAROUSEL" in sid or "EXPAND" in sid:
        return "section"
    if "WIDGET" in sid or "LINK" in sid or "HREF" in sid:
        return "widget_link"
    if "LOGIN" in sid:
        return "login"
    if "ARTICLE" in sid or "NEWS" in sid:
        return "content"
    return "misc"


CATEGORY_DESCRIPTIONS = {
    "search": "검색 기능 (입력, 실행, 결과 URL 검증)",
    "navigation": "헤더/탭 네비게이션 (클릭, aria 상태 변화)",
    "scroll": "스크롤 동작 (scroll, scrollToElement, 최상단 버튼)",
    "element": "엘리먼트 속성/값 검증 (attribute, value, visibility)",
    "form": "폼 인터랙션 (select, check, uncheck, credential)",
    "seo": "SEO 메타 태그 (title, description, og:*)",
    "a11y": "접근성 (lang, placeholder, alt, heading 구조)",
    "performance": "성능 SLA (주요 영역 렌더 시간)",
    "footer": "푸터 영역 (heading, 회사 링크)",
    "section": "메인 섹션/캐러셀 (heading + 이전/다음 버튼)",
    "widget_link": "위젯 링크 href 검증",
    "login": "로그인 영역 링크/인증 플로우",
    "content": "콘텐츠 링크 (뉴스 기사, 상품 등)",
    "negative": "네거티브 케이스 (빈 입력, 특수문자)",
    "misc": "기타 인터랙션",
}


# ────────────────────────────────────────────────────────────
# 5. 예제 빌더
# ────────────────────────────────────────────────────────────
EXAMPLES = []


def make_example(instruction, output_obj, meta):
    """단일 학습 예제 생성"""
    user_content = instruction
    assistant_content = json.dumps(output_obj, ensure_ascii=False, indent=2)
    return {
        "messages": [
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": assistant_content},
        ],
        "meta": meta,
    }


def anonymize_pair(report, suite, replacements):
    """report와 suite를 동일 치환표로 함께 익명화"""
    return deep_replace(report, replacements), deep_replace(suite, replacements)


# ────────────────────────────────────────────────────────────
# (A) Full suite 예제 (페어별 × 3 variant = 6개)
# ────────────────────────────────────────────────────────────
for i, variant in enumerate(ECOMMERCE_VARIANTS):
    reps = build_ecom_replacements(variant)
    rep, suite = anonymize_pair(report1, suite1, reps)
    EXAMPLES.append(make_example(
        INSTR_FULL_SUITE.format(input_json=json.dumps(rep, ensure_ascii=False, indent=2)),
        suite,
        {"source_pair": 1, "domain_variant": variant["domain_main"], "example_type": "full_suite",
         "num_scenarios": len(suite["scenarios"])},
    ))

for i, variant in enumerate(PORTAL_VARIANTS):
    reps = build_portal_replacements(variant)
    rep, suite = anonymize_pair(report2, suite2, reps)
    EXAMPLES.append(make_example(
        INSTR_FULL_SUITE.format(input_json=json.dumps(rep, ensure_ascii=False, indent=2)),
        suite,
        {"source_pair": 2, "domain_variant": variant["domain_main"], "example_type": "full_suite",
         "num_scenarios": len(suite["scenarios"])},
    ))


# ────────────────────────────────────────────────────────────
# (B) Subset 예제 — 카테고리별 집중 스위트
# ────────────────────────────────────────────────────────────
# 각 페어의 첫 번째 variant를 사용해서 subset 다양하게 만듦
SUBSET_GROUPS = [
    ("검색 및 네거티브 케이스", {"search", "negative"}),
    ("네비게이션 및 섹션/캐러셀", {"navigation", "section"}),
    ("SEO · 접근성 · 성능 SLA", {"seo", "a11y", "performance"}),
    ("위젯 링크 및 풋터 · 로그인 영역 전수 검증", {"widget_link", "footer", "login"}),
]

for pair_idx, (orig_report, orig_suite, variants, rep_builder) in enumerate([
    (report1, suite1, ECOMMERCE_VARIANTS, build_ecom_replacements),
    (report2, suite2, PORTAL_VARIANTS, build_portal_replacements),
]):
    # 각 페어에서 variant 하나씩 돌려서 subset 생성 (원본 variant[0])
    variant = variants[0]
    reps = rep_builder(variant)
    rep, suite = anonymize_pair(orig_report, orig_suite, reps)

    for focus_desc, categories in SUBSET_GROUPS:
        sub_scenarios = [s for s in suite["scenarios"] if classify_scenario(s["scenarioId"]) in categories]
        if len(sub_scenarios) == 0:
            continue
        sub_suite = copy.deepcopy(suite)
        sub_suite["scenarios"] = sub_scenarios
        sub_suite["_comment"] = f"Subset suite — focus: {focus_desc}"
        sub_suite["suiteId"] = sub_suite["suiteId"].replace("COMPREHENSIVE", "SUBSET")
        sub_suite["title"] = f"{sub_suite['title']} [subset: {focus_desc}]"
        sub_suite["description"] = f"Subset focused on: {focus_desc}. Scenarios: {len(sub_scenarios)}"

        EXAMPLES.append(make_example(
            INSTR_SUBSET.format(
                input_json=json.dumps(rep, ensure_ascii=False, indent=2),
                focus=focus_desc,
            ),
            sub_suite,
            {"source_pair": pair_idx + 1, "domain_variant": variant["domain_main"],
             "example_type": "subset", "focus": focus_desc,
             "num_scenarios": len(sub_scenarios)},
        ))


# ────────────────────────────────────────────────────────────
# (C) Single-scenario 예제 — 각 스위트에서 시나리오 골라 개별 예제화
# ────────────────────────────────────────────────────────────
# 각 페어에서 "대표성 있는" 시나리오를 카테고리별로 하나씩 뽑음
# (다양성 확보 + 각 variant 순환)
def pick_representative_scenarios(suite, max_per_category=1):
    seen = set()
    picked = []
    for sc in suite["scenarios"]:
        # @virtual 태그는 스킵 (실제 실행 불가 가상 시나리오)
        if "@virtual" in sc.get("tags", []):
            continue
        cat = classify_scenario(sc["scenarioId"])
        if cat not in seen or max_per_category > 1:
            picked.append((cat, sc))
            seen.add(cat)
    return picked


for pair_idx, (orig_report, orig_suite, variants, rep_builder) in enumerate([
    (report1, suite1, ECOMMERCE_VARIANTS, build_ecom_replacements),
    (report2, suite2, PORTAL_VARIANTS, build_portal_replacements),
]):
    picks = pick_representative_scenarios(orig_suite, max_per_category=1)
    # 각 single 예제마다 variant를 순환 — 도메인 편향 방지
    for i, (cat, original_scenario) in enumerate(picks):
        variant = variants[i % len(variants)]
        reps = rep_builder(variant)
        rep = deep_replace(orig_report, reps)
        scenario = deep_replace(original_scenario, reps)

        goal = f"{CATEGORY_DESCRIPTIONS.get(cat, cat)} 검증"
        EXAMPLES.append(make_example(
            INSTR_SINGLE.format(
                input_json=json.dumps(rep, ensure_ascii=False, indent=2),
                goal=goal,
            ),
            scenario,
            {"source_pair": pair_idx + 1, "domain_variant": variant["domain_main"],
             "example_type": "single_scenario", "category": cat,
             "scenario_id": scenario["scenarioId"]},
        ))


# ────────────────────────────────────────────────────────────
# 6. Shuffle + train/val split
# ────────────────────────────────────────────────────────────
random.shuffle(EXAMPLES)
n = len(EXAMPLES)
val_size = max(2, n // 5)  # 20% validation
val = EXAMPLES[:val_size]
train = EXAMPLES[val_size:]

# 예제 타입 균형 맞추기: val에는 각 type이 최소 1개씩 들어가도록
def rebalance_split(train, val):
    """val에 각 example_type이 최소 1개씩 들어가도록 보정"""
    types_in_val = {ex["meta"]["example_type"] for ex in val}
    needed = {"full_suite", "subset", "single_scenario"} - types_in_val
    for needed_type in needed:
        candidates = [ex for ex in train if ex["meta"]["example_type"] == needed_type]
        if candidates:
            moved = candidates[0]
            train.remove(moved)
            val.append(moved)
    return train, val

train, val = rebalance_split(train, val)

# ────────────────────────────────────────────────────────────
# 7. JSONL 출력
# ────────────────────────────────────────────────────────────
def write_jsonl(path, items, keep_meta=False):
    with open(path, "w", encoding="utf-8") as f:
        for item in items:
            record = {"messages": item["messages"]}
            if keep_meta:
                record["meta"] = item["meta"]
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

# 학습용 (meta 제외 — SFTTrainer는 messages만 사용)
write_jsonl(OUTPUTS / "qa-sft-train.jsonl", train)
write_jsonl(OUTPUTS / "qa-sft-val.jsonl", val)

# 디버그/검토용 (meta 포함)
write_jsonl(OUTPUTS / "qa-sft-train.with-meta.jsonl", train, keep_meta=True)
write_jsonl(OUTPUTS / "qa-sft-val.with-meta.jsonl", val, keep_meta=True)

# ────────────────────────────────────────────────────────────
# 8. 통계 요약
# ────────────────────────────────────────────────────────────
print()
print("=" * 70)
print(f"총 생성 예제: {len(EXAMPLES)}  (train={len(train)}, val={len(val)})")
print("=" * 70)

def summarize(items, label):
    by_type = {}
    total_user_chars = 0
    total_asst_chars = 0
    for ex in items:
        t = ex["meta"]["example_type"]
        by_type[t] = by_type.get(t, 0) + 1
        total_user_chars += len(ex["messages"][0]["content"])
        total_asst_chars += len(ex["messages"][1]["content"])
    print(f"\n[{label}]")
    for t, c in sorted(by_type.items()):
        print(f"  {t:20} : {c}")
    print(f"  평균 입력 크기 : {total_user_chars // len(items):,} 자")
    print(f"  평균 출력 크기 : {total_asst_chars // len(items):,} 자")
    # token 추정 (대략 한글+영문 혼용 시 2.5 chars/token)
    print(f"  추정 입력 토큰 : {total_user_chars // len(items) // 3:,}")
    print(f"  추정 출력 토큰 : {total_asst_chars // len(items) // 3:,}")

summarize(train, "TRAIN")
summarize(val, "VAL")

print("\n[출력 파일]")
for p in sorted(OUTPUTS.glob("qa-sft-*.jsonl")):
    print(f"  {p.name}  ({p.stat().st_size:,} bytes)")

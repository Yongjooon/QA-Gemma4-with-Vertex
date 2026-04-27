"""Stage 3 SFT JSONL builder.

Source:
  generalSenario.json                 - 500 abstract general QA scenarios
                                        (20 categories x 25, no executable steps)
  generalSenario-sft-val.jsonl        - existing 50-id val split (stratified 2-3/cat)
                                        used only to inherit the held-out scenarioIds.

Output:
  data/qa_stage3/general-sft-train.jsonl
  data/qa_stage3/general-sft-val.jsonl

Per scenario we emit N paraphrased instruction variants (default 4) sharing the same
target output, so the model learns the *task* (catalog-style scenario JSON) rather
than memorising one prompt phrasing. The held-out scenarioIds become the val set.

Output JSON is compact (single line, ensure_ascii=False) and contains ONLY the
fields the upstream system uses: scenarioId, category, title, priority, focus,
expected, tags. _comment / _covers are stripped.
"""
from __future__ import annotations
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "generalSenario.json"
EXISTING_VAL = ROOT / "generalSenario-sft-val.jsonl"
OUT_DIR = ROOT / "data" / "qa_stage3"
SEED = 42

ALLOWED_KEYS = ["scenarioId", "category", "title", "priority", "focus", "expected", "tags"]

SYSTEM_TEXT = (
    "You are a QA scenario catalog generator. Output ONLY a single valid JSON object "
    "containing exactly these fields: scenarioId, category, title, priority, focus, expected, tags. "
    "No markdown fences, no commentary, no auxiliary fields like _comment or _covers."
)

# Category id -> Korean label (for prompt context)
CAT_LABEL = {
    "page_load_and_refresh": "페이지 로드와 새로고침",
    "navigation_and_links": "내비게이션과 링크",
    "buttons_and_cta": "버튼과 CTA",
    "forms_and_inputs": "폼과 입력 필드",
    "validation_and_feedback": "검증과 피드백",
    "search_filter_and_sort": "검색, 필터, 정렬",
    "content_lists_and_tables": "리스트, 카드, 테이블",
    "overlays_and_interactions": "모달, 드롭다운, 인터랙션",
    "auth_and_session": "인증과 세션",
    "responsive_and_layout": "반응형과 레이아웃",
    "accessibility_and_i18n": "접근성과 국제화",
    "resilience_and_recovery": "장애 복원과 복구",
    "performance_and_web_vitals": "성능과 웹 바이탈",
    "security_and_privacy": "보안과 프라이버시",
    "seo_and_metadata": "SEO와 메타데이터",
    "analytics_and_tracking": "분석과 이벤트 추적",
    "file_upload_and_download": "파일 업로드와 다운로드",
    "data_persistence_and_cache": "데이터 영속성과 캐시",
    "roles_and_authorization": "역할과 권한",
    "browser_compatibility": "브라우저 호환성",
}


def make_instructions(scenario: dict) -> list[str]:
    sid = scenario["scenarioId"]
    cat = scenario["category"]
    cat_kr = CAT_LABEL.get(cat, cat)
    title = scenario["title"]
    priority = scenario["priority"]
    focus = scenario["focus"]
    expected = scenario["expected"]
    tags = ", ".join(scenario.get("tags", []))

    common_req = (
        f"- scenarioId: {sid}\n"
        f"- category: {cat}\n"
        f"- title: {title}\n"
        f"- priority: {priority}\n"
        f"- focus: {focus}\n"
        f"- expected: {expected}\n"
        f"- tags: {tags}"
    )

    p1 = (
        "당신은 범용 QA 자동화 어시스턴트입니다. 아래 요구사항을 바탕으로 특정 사이트의 nodeId나 locator에 묶이지 않은 "
        "범용 QA 시나리오 객체 하나를 JSON으로 생성하세요.\n\n"
        "[출력 규칙]\n"
        "- 단일 JSON 객체만 출력하세요.\n"
        "- 필드는 scenarioId, category, title, priority, focus, expected, tags 만 사용하세요.\n"
        "- Playwright 실행 단계가 아니라 범용 QA 카탈로그 항목으로 작성하세요.\n\n"
        f"[카탈로그 컨텍스트]\n- suiteId: GENERAL-QA-SCENARIO-CATALOG-001\n- suiteTitle: 범용 웹 QA 시나리오 카탈로그\n- category: {cat} ({cat_kr})\n\n"
        f"[요구사항]\n{common_req}"
    )

    p2 = (
        "Generate a generic, site-agnostic QA scenario as a single JSON object. The scenario must NOT depend on any "
        "specific site's nodeId or locator — it is a catalog entry, not an executable Playwright suite.\n\n"
        "Output rules:\n"
        "- Output exactly one JSON object, no markdown fences, no extra text.\n"
        "- Use only these fields: scenarioId, category, title, priority, focus, expected, tags.\n"
        f"- Catalog suiteId: GENERAL-QA-SCENARIO-CATALOG-001 (category: {cat} / {cat_kr}).\n\n"
        f"Requirements:\n{common_req}"
    )

    p3 = (
        f"카테고리 '{cat_kr}'({cat})에 속하는 범용 QA 시나리오 항목을 만들어주세요. 결과는 단일 JSON 객체이며 "
        "마크다운 코드 펜스, 설명, _comment/_covers 같은 부가 필드를 포함하지 마세요. 필드는 "
        "scenarioId, category, title, priority, focus, expected, tags 7개만 사용합니다. "
        "특정 사이트에 종속되지 않는 일반 회귀 카탈로그 항목으로 서술하세요.\n\n"
        f"[항목 정의]\n{common_req}"
    )

    p4 = (
        "Produce one entry of the generic web QA scenario catalog. The output is a single JSON object with the "
        "fields scenarioId, category, title, priority, focus, expected, tags — and nothing else. Do not embed "
        "selectors, URLs, or environment-specific values. Keep it abstract enough to apply to any site within the "
        f"category '{cat}' ({cat_kr}).\n\n"
        f"Spec:\n{common_req}"
    )

    return [p1, p2, p3, p4]


def clean_target(scenario: dict) -> dict:
    return {k: scenario[k] for k in ALLOWED_KEYS if k in scenario}


def load_val_ids() -> set[str]:
    ids: set[str] = set()
    with EXISTING_VAL.open(encoding="utf-8") as f:
        for line in f:
            ex = json.loads(line)
            asst = json.loads(ex["messages"][1]["content"])
            ids.add(asst["scenarioId"])
    return ids


def main():
    random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    src = json.loads(SRC.read_text(encoding="utf-8"))
    scenarios = src["scenarios"]
    val_ids = load_val_ids()
    assert len(val_ids) == 50, f"expected 50 val ids, got {len(val_ids)}"

    train_examples = []
    val_examples = []
    char_stats = []

    for sc in scenarios:
        target_obj = clean_target(sc)
        target_str = json.dumps(target_obj, ensure_ascii=False)
        instructions = make_instructions(sc)
        for idx, instr in enumerate(instructions):
            ex = {
                "messages": [
                    {"role": "system", "content": SYSTEM_TEXT},
                    {"role": "user", "content": instr},
                    {"role": "assistant", "content": target_str},
                ],
                "meta": {"scenarioId": sc["scenarioId"], "category": sc["category"], "instructionIdx": idx},
            }
            total = len(SYSTEM_TEXT) + len(instr) + len(target_str)
            char_stats.append(total)
            (val_examples if sc["scenarioId"] in val_ids else train_examples).append(ex)

    random.shuffle(train_examples)
    random.shuffle(val_examples)

    train_p = OUT_DIR / "general-sft-train.jsonl"
    val_p = OUT_DIR / "general-sft-val.jsonl"
    with train_p.open("w", encoding="utf-8") as f:
        for ex in train_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")
    with val_p.open("w", encoding="utf-8") as f:
        for ex in val_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    char_stats.sort()
    n = len(char_stats)
    p50, p90, p99 = char_stats[n // 2], char_stats[int(n * 0.9)], char_stats[min(int(n * 0.99), n - 1)]
    print(f"scenarios: {len(scenarios)}  paraphrases/scenario: 4  -> total examples: {len(train_examples)+len(val_examples)}")
    print(f"train={len(train_examples)}  val={len(val_examples)}  (held-out scenarioIds={len(val_ids)})")
    print(f"char/example: p50={p50} p90={p90} p99={p99} max={char_stats[-1]}")
    print(f"~tok (x0.45): p50={int(p50*0.45)} p90={int(p90*0.45)} p99={int(p99*0.45)} max={int(char_stats[-1]*0.45)}")
    print(f"out: {train_p}")
    print(f"out: {val_p}")


if __name__ == "__main__":
    main()

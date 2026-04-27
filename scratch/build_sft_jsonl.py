"""Stage 2 SFT JSONL builder (v2 — input-compressed).

목적: A100 40GB OOM 회피하면서 **multi-scenario suite 출력 학습 패턴 보존**.
이전 v1은 자연 토큰 max=17K로 OOM 발생. v2는 입력 압축으로 max를 ~12K로 축소.

Inputs per example:
  CONTRACT  = scratch/contract_compact.md
  SITE      = qa 분석/site-summary.json → compact_site_for_training()로 핵심 4개 필드만
              (드롭: pageGroups, functionalPatterns, scenarioClusters — site-wide
               통계라 한 페이지 학습엔 노이즈에 가까움)
  BRIEF     = qa 분석/p*/scenario-brief.json → compact_brief()로 autoEligible만
              (full 모드 폐지 — 자연 길이를 OOM 안전 영역으로)
  INSTRUCT  = one of 6 paraphrases (4 → 6으로 증강해 example 수 회복)
Target:
  reference-qa.json (전체 suite, 미니파이, no _comment/_covers)

Output:
  data/qa_stage2/qa-sft-train.jsonl  ← 동일 경로 (덮어씀)
  data/qa_stage2/qa-sft-val.jsonl
"""
from __future__ import annotations
import json, random, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / "qa 분석"
OUT_DIR = ROOT / "data" / "qa_stage2"
CONTRACT_PATH = ROOT / "scratch" / "contract_compact.md"
SITE_PATH = QA_DIR / "site-summary.json"

# 안전 char 예산. v2 목표: 자연 토큰 max ~12K.
# 실측: v1 데이터 char 57K = Gemma 토큰 17K → 비율 ~0.30 tok/char
# 12K 토큰 ≈ 40K char. 40000 cap으로 거의 모든 페이지 수용 가능.
MAX_TOTAL_CHARS = 40000
SEED = 42

INSTRUCTIONS = [
    "위 사이트 요약과 페이지 brief를 바탕으로, 계약(contract)을 100% 준수하는 QA 시나리오 스위트 JSON을 생성하라. 출력은 단일 JSON 객체이며 마크다운 코드 펜스나 설명을 포함하지 말 것. autoScenarioEligible=true 후보를 우선 사용하고, 화이트리스트(step types/matchers/capture kinds/signals)만 사용한다.",
    "Generate a QA scenario suite as a single JSON object that strictly conforms to the contract. Use only the whitelisted step types, matchers, capture kinds, and signals. Prefer candidates with autoScenarioEligible=true. Do not include markdown fences, comments, or any explanatory text — output JSON only.",
    "주어진 contract 규칙과 사이트/페이지 정보를 사용해 회귀 테스트 스위트를 만들라. 결과는 contract의 화이트리스트만 사용한 순수 JSON이어야 하며, _comment/_covers 같은 메타 필드는 포함하지 않는다. 다양한 시나리오 유형(load, 인증/검색/CTA/상태/링크 등 purpose별, count/scroll, 폼 입력, 부정 케이스)을 포괄하라.",
    "Produce a comprehensive yet contract-compliant QA suite for this page. Cover load, per-purpose action scenarios from auto-eligible candidates, count/scroll/form/negative archetypes when applicable. Output a single minified-or-pretty JSON object with no surrounding text and no auxiliary fields beyond the contract schema.",
    "이 페이지의 brief에서 추출한 후보들을 사용해 한 번에 모든 회귀 시나리오를 한 JSON 객체로 출력하라. 출력은 contract 스키마를 엄격히 따르며, 보조 필드(_comment/_covers)와 마크다운 펜스를 절대 포함하지 않는다.",
    "Output one JSON object containing the full regression suite for this page, using only the brief's auto-eligible candidates as targets. Strictly conform to the contract whitelists; emit nothing other than the JSON object.",
]

SYSTEM_TEXT = (
    "You are a web QA scenario generator. Strictly follow the QA execution contract whitelists. "
    "Output ONLY a single valid JSON object — no markdown fences, no commentary, no _comment/_covers fields."
)


def load_text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def compact_brief(brief: dict) -> dict:
    """Drop non-auto-eligible candidates and bulky elements list."""
    keep_cand = [c for c in brief.get("actionCandidates", []) if c.get("autoScenarioEligible")]
    out = {
        "briefVersion": brief.get("briefVersion"),
        "page": brief.get("page"),
        "pageReadiness": brief.get("pageReadiness"),
        "actionCandidates": keep_cand,
        "assertionTargets": brief.get("assertionTargets", []),
        "nextCandidates": brief.get("nextCandidates", []),
        "handoffPolicy": brief.get("handoffPolicy"),
        "counts": brief.get("counts"),
    }
    return {k: v for k, v in out.items() if v is not None}


def compact_site_for_training(full_site: dict) -> dict:
    """Strip site_summary to only fields useful for per-page QA generation.
    Drops large site-wide statistics (pageGroups / functionalPatterns / scenarioClusters)
    that don't help when training a single-page suite. Reduces ~5K → ~500 tokens.
    """
    return {
        "summaryVersion": full_site.get("summaryVersion"),
        "site": full_site.get("site"),
        "assertionVocabulary": full_site.get("assertionVocabulary"),
        "executionNotes": full_site.get("executionNotes"),
    }


def build_user_content(contract: str, site: str, brief_json_str: str, instruction: str) -> str:
    return (
        "[CONTRACT]\n" + contract.strip() +
        "\n\n[SITE_SUMMARY]\n" + site.strip() +
        "\n\n[SCENARIO_BRIEF]\n" + brief_json_str.strip() +
        "\n\n[INSTRUCTION]\n" + instruction.strip()
    )


def make_example(contract: str, site_compact_str: str, brief_obj: dict, ref_obj: dict, instruction: str, page_id: str):
    """v2: brief는 항상 compact, site는 미리 압축된 문자열을 사용.
    full 모드 폐지 (자연 길이 OOM 위험)."""
    brief_str = json.dumps(compact_brief(brief_obj), ensure_ascii=False)
    target = json.dumps(ref_obj, ensure_ascii=False)
    user_content = build_user_content(contract, site_compact_str, brief_str, instruction)

    total_chars = len(SYSTEM_TEXT) + len(user_content) + len(target)
    if total_chars > MAX_TOTAL_CHARS:
        return None, total_chars

    ex = {
        "messages": [
            {"role": "system", "content": SYSTEM_TEXT},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": target},
        ],
        "meta": {"pageId": page_id, "instructionIdx": INSTRUCTIONS.index(instruction)},
    }
    return ex, total_chars


def main():
    random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    contract = load_text(CONTRACT_PATH)
    site_full = json.loads(SITE_PATH.read_text(encoding="utf-8"))
    site_compact_str = json.dumps(compact_site_for_training(site_full), ensure_ascii=False)
    print(f"site context: full={len(SITE_PATH.read_text(encoding='utf-8'))} chars → compact={len(site_compact_str)} chars")

    page_dirs = sorted([d for d in QA_DIR.glob("p*") if d.is_dir()])
    page_dirs = [d for d in page_dirs if (d / "scenario-brief.json").exists() and (d / "reference-qa.json").exists()]

    examples = []
    char_stats = []
    skipped = []

    for d in page_dirs:
        brief = json.loads((d / "scenario-brief.json").read_text(encoding="utf-8"))
        ref = json.loads((d / "reference-qa.json").read_text(encoding="utf-8"))

        for instr in INSTRUCTIONS:
            ex, total = make_example(contract, site_compact_str, brief, ref, instr, d.name)
            if ex is None:
                skipped.append((d.name, INSTRUCTIONS.index(instr), total))
            else:
                examples.append(ex)
                char_stats.append(total)

    # train/val split: hold out 3 pages for val (deterministic)
    random.shuffle(examples)
    val_pages = {"p013_www_gmarket_co_kr_n_showroom_smilecard",
                 "p016_www_gmarket_co_kr_include_About02_asp",
                 "p019_www_gmarket_co_kr_n_emartmall_category"}
    train, val = [], []
    for ex in examples:
        (val if ex["meta"]["pageId"] in val_pages else train).append(ex)

    train_p = OUT_DIR / "qa-sft-train.jsonl"
    val_p = OUT_DIR / "qa-sft-val.jsonl"
    with train_p.open("w", encoding="utf-8") as f:
        for ex in train:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")
    with val_p.open("w", encoding="utf-8") as f:
        for ex in val:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    if char_stats:
        char_stats.sort()
        n = len(char_stats)
        p50 = char_stats[n // 2]
        p90 = char_stats[int(n * 0.9)]
        p99 = char_stats[min(int(n * 0.99), n - 1)]
        print(f"examples written: train={len(train)} val={len(val)} (total={len(examples)})")
        print(f"char budget MAX={MAX_TOTAL_CHARS}  p50={p50} p90={p90} p99={p99} max={char_stats[-1]}")
        print(f"~token (x0.45):  p50={int(p50*0.45)} p90={int(p90*0.45)} p99={int(p99*0.45)} max={int(char_stats[-1]*0.45)}")
    print(f"skipped (over budget): {len(skipped)}")
    for s in skipped[:10]:
        print(" ", s)
    if len(skipped) > 10:
        print(f"  ... +{len(skipped)-10} more")
    print(f"out: {train_p}")
    print(f"out: {val_p}")


if __name__ == "__main__":
    main()

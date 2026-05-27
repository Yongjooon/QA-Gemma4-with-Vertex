#!/usr/bin/env python3
"""v2 SFT JSONL builder.

teacher_outputs/{teacher}/* 의 (augmented_input, suite) 쌍을 chat-message JSONL 로 변환.

입력:
  v2/data/teacher_inputs/{site}/{aug_id}.json  — augmented brief (input)
  v2/data/teacher_outputs/{teacher}/{site}/{aug_id}.json — teacher suite (target)

출력:
  v2/data/training/v2-suite-sft-train.jsonl
  v2/data/training/v2-suite-sft-val.jsonl
  v2/data/training/v2-suite-sft-meta.json

Format (Stage 2 와 동일한 chat 메시지 구조):
  {
    "messages": [
      {"role": "system", "content": SYSTEM},
      {"role": "user", "content": "[CONTRACT]...\\n[INPUT]...\\n[INSTRUCTION]..."},
      {"role": "assistant", "content": "<minified suite JSON>"}
    ],
    "meta": {teacher, site, aug_id, quality_tier, n_scenarios}
  }
"""
from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEACHER_INPUTS = ROOT / "v2" / "data" / "teacher_inputs"
TEACHER_OUTPUTS = ROOT / "v2" / "data" / "teacher_outputs"
CONTRACT_PATH = ROOT / "scratch" / "contract_compact.md"
OUT_DIR = ROOT / "v2" / "data" / "training"

# 입력 압축 안전선 — Stage 3 와 호환되는 ~32K context
# 체험상 char/token ~3.3 (한글 다수). 90K chars ≈ 27K tokens.
MAX_TOTAL_CHARS = 90000
SEED = 42

SYSTEM_TEXT = (
    "You are a web QA scenario generator. Strictly follow the QA execution contract whitelists. "
    "Output ONLY a single valid JSON object — no markdown fences, no commentary, no extra fields."
)

INSTRUCTIONS = [
    # 다양한 표현으로 paraphrase (model 일반화 향상)
    "위 사이트의 augmented analysis_summary 와 augmentation 힌트를 바탕으로, contract 화이트리스트만 사용하는 QA 시나리오 스위트 JSON을 생성하라. mix·priority_focus·persona·perturb 정책에 부합하게 시나리오 분포를 조정하라.",
    "Generate a comprehensive QA suite JSON object that strictly conforms to the QA execution contract. Respect the augmentation hints (mix, priority_focus, persona, perturb, subset_size). Output the suite only.",
    "주어진 분석 요약과 augmentation 정책을 사용해 contract를 준수하는 시나리오 스위트를 작성하라. 출력은 단일 JSON 객체이며 마크다운 펜스나 보조 텍스트 없음.",
    "Produce a QA suite JSON using only whitelisted step types, matchers, capture kinds and signals. Use augmentation.mix to bias the scenario cluster distribution and augmentation.persona to flavor titles/descriptions/reasoning. Output JSON only.",
    "이 페이지 그룹에 대해 augmented input과 contract만으로 학습된 형태의 회귀 스위트 JSON을 생성하라. 출력은 JSON 한 개이며 어떠한 마크다운/주석도 없도록 한다.",
    "Output one JSON object containing the full augmented QA suite for these pages, conforming to the contract. Apply the augmentation hints faithfully — they must shape the scenario distribution and reasoning style.",
]


def load_contract() -> str:
    return CONTRACT_PATH.read_text(encoding="utf-8")


def collect_referenced_pages(suite: dict) -> set[str]:
    """Suite 에 등장하는 모든 nodeId 의 page artifactSafeName 집합."""
    refs: set[str] = set()
    def walk(o):
        if isinstance(o, dict):
            if "nodeId" in o and isinstance(o["nodeId"], str):
                refs.add(o["nodeId"].split(":")[0])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(suite.get("scenarios", []))
    return refs


def compact_input(aug_input: dict, referenced_pages: set[str] | None = None) -> dict:
    """teacher_input 의 학습용 압축 형태.

    - augmentation 힌트는 그대로
    - analysis_summary 는 페이지 brief 만 유지하되 elements/assertionTargets 만 사용
    - referenced_pages 가 주어지면 해당 페이지만 유지 (대규모 multi-page 입력 압축)
    """
    aug = aug_input.get("augmentation", {})
    summary = aug_input.get("analysis_summary", {}) or {}
    site = aug_input.get("site")
    pbs_compact = []
    for pb in summary.get("pageBriefs", []):
        name = pb.get("artifactSafeName")
        if referenced_pages is not None and name not in referenced_pages:
            # 후보로 등장하지 않는 페이지는 가벼운 스텁만 남김
            pbs_compact.append({
                "artifactSafeName": name,
                "normalizedPath": pb.get("normalizedPath"),
                "title": (pb.get("title") or "")[:60],
                "elementCount": len(pb.get("elements") or []),
                "assertionTargetCount": len(pb.get("assertionTargets") or []),
            })
            continue
        elems = [
            {
                "nodeId": e["nodeId"],
                "category": e.get("category"),
                "importance": e.get("importance"),
                "purpose": e.get("purpose"),
                "text": (e.get("text") or "")[:60],
            }
            for e in (pb.get("elements") or [])
        ]
        asserts = [
            {
                "nodeId": a["nodeId"],
                "category": a.get("category"),
                "text": (a.get("text") or "")[:60],
                "tag": a.get("tag"),
            }
            for a in (pb.get("assertionTargets") or [])
        ]
        pbs_compact.append({
            "artifactSafeName": name,
            "url": pb.get("url"),
            "normalizedPath": pb.get("normalizedPath"),
            "title": (pb.get("title") or "")[:60],
            "elements": elems,
            "assertionTargets": asserts,
        })
    return {
        "site": site,
        "augmentation": aug,
        "analysisContext": {
            "analysisJobId": summary.get("site"),
            "rootHost": summary.get("rootHost"),
            "pageCount": len(pbs_compact),
        },
        "pageBriefs": pbs_compact,
    }


def compact_suite_for_target(suite: dict) -> dict:
    """suite 를 학습 타겟용으로 정돈 — 미니파이 시 toString."""
    # 그대로 사용 (이미 spec 준수). 필요시 _comment 등 제거.
    keys_keep = {
        "suiteId", "title", "description", "analysisContext", "environment",
        "defaults", "scenarios", "reasoning",
    }
    return {k: v for k, v in suite.items() if k in keys_keep}


def build_user_content(contract: str, input_obj: dict, instruction: str) -> str:
    return (
        "[CONTRACT]\n" + contract.strip() +
        "\n\n[INPUT]\n" + json.dumps(input_obj, ensure_ascii=False, separators=(',', ':')) +
        "\n\n[INSTRUCTION]\n" + instruction.strip()
    )


def make_example(contract: str, aug_input: dict, suite: dict, teacher: str, instruction: str,
                 quality_tier: str, n_scenarios: int) -> tuple[dict | None, int]:
    target_obj = compact_suite_for_target(suite)
    target_str = json.dumps(target_obj, ensure_ascii=False, separators=(',', ':'))
    # 1차: 모든 페이지 풀 brief
    input_compact = compact_input(aug_input)
    user_content = build_user_content(contract, input_compact, instruction)
    total_chars = len(SYSTEM_TEXT) + len(user_content) + len(target_str)
    # 너무 크면 referenced 페이지만 풀 brief, 나머지는 stub
    if total_chars > MAX_TOTAL_CHARS:
        refs = collect_referenced_pages(suite)
        if refs:
            input_compact = compact_input(aug_input, referenced_pages=refs)
            user_content = build_user_content(contract, input_compact, instruction)
            total_chars = len(SYSTEM_TEXT) + len(user_content) + len(target_str)
    if total_chars > MAX_TOTAL_CHARS:
        return None, total_chars
    ex = {
        "messages": [
            {"role": "system", "content": SYSTEM_TEXT},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": target_str},
        ],
        "meta": {
            "teacher": teacher,
            "site": aug_input.get("site"),
            "aug_id": aug_input.get("input_id") or aug_input.get("augId"),
            "quality_tier": quality_tier,
            "n_scenarios": n_scenarios,
            "instructionIdx": INSTRUCTIONS.index(instruction),
        },
    }
    return ex, total_chars


def quality_tier(avg_r: float) -> str:
    if avg_r >= 100:
        return "manual"
    if avg_r >= 60:
        return "auto-rich"
    if avg_r >= 30:
        return "auto-lean"
    return "minimal"


def iter_pairs():
    """teacher_outputs 를 순회하며 (input_path, output_record, teacher) 생성."""
    for teacher in ("claude", "codex"):
        out_dir = TEACHER_OUTPUTS / teacher
        if not out_dir.exists():
            continue
        for op in sorted(out_dir.glob("**/*.json")):
            if "_progress" in op.name:
                continue
            try:
                rec = json.loads(op.read_text(encoding="utf-8"))
            except Exception:
                continue
            site = rec.get("site")
            aug_id = rec.get("aug_id")
            if not (site and aug_id):
                continue
            ip = TEACHER_INPUTS / site / f"{aug_id}.json"
            if not ip.exists():
                continue
            yield ip, rec, teacher


def main():
    random.seed(SEED)
    contract = load_contract()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    examples = []
    skipped_too_long = 0
    skipped_no_suite = 0
    skipped_failed_validator = 0

    for ip, out_rec, teacher in iter_pairs():
        if not out_rec.get("validation", {}).get("ok"):
            skipped_failed_validator += 1
            continue
        suite = out_rec.get("suite") or {}
        scns = suite.get("scenarios") or []
        if not scns:
            skipped_no_suite += 1
            continue
        avg_r = sum(len(s.get("reasoning", "") or "") for s in scns) / len(scns)
        qt = quality_tier(avg_r)
        try:
            aug_input = json.loads(ip.read_text(encoding="utf-8"))
        except Exception:
            continue

        # paraphrase across 2 instructions per pair (token budget vs. variety tradeoff)
        for instr in random.sample(INSTRUCTIONS, k=2):
            ex, total = make_example(contract, aug_input, suite, teacher, instr, qt, len(scns))
            if ex is None:
                skipped_too_long += 1
                continue
            examples.append(ex)

    random.shuffle(examples)

    # split 90/10
    n_val = max(1, len(examples) // 10)
    val = examples[:n_val]
    train = examples[n_val:]

    train_path = OUT_DIR / "v2-suite-sft-train.jsonl"
    val_path = OUT_DIR / "v2-suite-sft-val.jsonl"
    meta_path = OUT_DIR / "v2-suite-sft-meta.json"

    with train_path.open("w", encoding="utf-8") as fh:
        for ex in train:
            fh.write(json.dumps(ex, ensure_ascii=False) + "\n")
    with val_path.open("w", encoding="utf-8") as fh:
        for ex in val:
            fh.write(json.dumps(ex, ensure_ascii=False) + "\n")

    # Per-teacher / per-quality stats
    stats: dict = {"by_teacher": {}, "by_quality": {}}
    for ex in train + val:
        t = ex["meta"]["teacher"]
        q = ex["meta"]["quality_tier"]
        stats["by_teacher"][t] = stats["by_teacher"].get(t, 0) + 1
        stats["by_quality"][q] = stats["by_quality"].get(q, 0) + 1

    meta = {
        "train_count": len(train),
        "val_count": len(val),
        "total_examples": len(examples),
        "skipped_too_long": skipped_too_long,
        "skipped_no_suite": skipped_no_suite,
        "skipped_failed_validator": skipped_failed_validator,
        "max_total_chars": MAX_TOTAL_CHARS,
        "stats": stats,
        "system_text": SYSTEM_TEXT,
        "instructions": INSTRUCTIONS,
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"wrote {train_path} ({len(train)} examples)")
    print(f"wrote {val_path} ({len(val)} examples)")
    print(f"wrote {meta_path}")
    print(f"  total examples: {len(examples)}")
    print(f"  skipped (too long): {skipped_too_long}")
    print(f"  skipped (no suite): {skipped_no_suite}")
    print(f"  skipped (val fail): {skipped_failed_validator}")
    print(f"  by teacher: {stats['by_teacher']}")
    print(f"  by quality: {stats['by_quality']}")


if __name__ == "__main__":
    main()

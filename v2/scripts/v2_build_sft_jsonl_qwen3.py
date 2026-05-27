#!/usr/bin/env python3
"""Qwen3 thinking-aware SFT JSONL 빌더 (Fix 1-5 적용된 augmented 데이터에서 산출).

Fix 3 (Sample weighting) 통합:
  - manual          : weight 3.0
  - codex (Fix 1)   : weight 2.5  (reasoning 합성됨)
  - auto-rich Claude: weight 1.0
  - auto-lean       : weight 0.5

Mixed-mode thinking 분포 (Qwen3 공식 권장):
  - manual          : 100% thinking on
  - codex_synth     :  50% thinking on (합성된 reasoning 신뢰도 중간)
  - auto-rich       :  70% thinking on
  - auto-lean       :  30% thinking on

입력:
  v2/data/teacher_outputs_augmented/{teacher}/{site}/aug{NNN}.json (Fix 1-5 적용)
  v2/data/teacher_inputs/{site}/aug{NNN}.json (학습 input 의 augmented analysis_summary 소스)
  v2/data/services/{site}/site-summary.json (학습 input 의 [SITE-SUMMARY] 소스)
  v2/docs/contract_compact.md ([CONTRACT] 소스)

출력:
  v2/data/sft/qwen3-thinking-train.jsonl
  v2/data/sft/qwen3-thinking-val.jsonl
  v2/data/sft/qwen3-thinking-test.jsonl
  v2/data/sft/qwen3-thinking-meta.json
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from v2_compact_inputs import (
    MojibakeStats,
    fix_mojibake,
    compact_site_summary,
    compact_analysis_summary,
    collect_referenced_pages,
    format_policy_section,
    normalize_augmentation,
)
SRC_DIRS = [
    ROOT / "v2" / "data" / "teacher_outputs_augmented" / "claude",
    ROOT / "v2" / "data" / "teacher_outputs_augmented" / "codex",
]
INPUTS = ROOT / "v2" / "data" / "teacher_inputs"
SERVICES = ROOT / "v2" / "data" / "services"
CONTRACT_PATH = ROOT / "v2" / "docs" / "contract_compact.md"
DST = ROOT / "v2" / "data" / "sft"

# 학습 컨텍스트 안전선 (Qwen3 24K context, 출력 6K 마진)
MAX_TOTAL_CHARS = 90000  # ≈ 27K tokens (한글 비율 고려 char/token ≈ 3.3)
SEED = 42

# Held-out 사이트 (test split, 도메인 + 품질 다양성 — 7 사이트)
# - 커뮤니티/위키: clien, en_wiki (manual 보유)
# - 학습/미디어: fastcampus, youtube
# - 금융: wooribank, kakaobank
# - SaaS/도서: slack
HOLDOUT_TEST_SITES = ["clien", "en_wiki", "fastcampus", "youtube",
                     "wooribank", "kakaobank", "slack"]
# val split (manual + auto 혼합 — best checkpoint 신뢰성 위해 manual 포함)
HOLDOUT_VAL_SITES = ["dabang", "brunch", "myrealtrip", "musinsa"]

# 티어별 sample weight
TIER_WEIGHTS = {
    "manual":     3.0,
    "codex":      2.5,
    "auto-rich":  1.0,
    "auto-lean":  0.5,
    "minimal":    0.5,
}

# 티어별 thinking 활성 비율
# 모든 데이터가 enrichment 후 reasoning 갖고 있으므로 auto-lean 도 50%로 상향
# (Qwen 권장 mixed 50/50 분포 유지)
THINK_RATIOS = {
    "manual":     1.00,
    "codex":      0.60,
    "auto-rich":  0.70,
    "auto-lean":  0.50,
    "minimal":    0.00,
}

SYSTEM_TEXT = (
    "You are a web QA scenario generator that strictly follows the QA execution contract. "
    "Output ONLY a single valid JSON object — no markdown fences, no extra text."
)

INSTRUCTIONS = [
    "위 사이트의 site-summary 와 analysis-summary 를 바탕으로 contract 화이트리스트만 사용하는 QA 시나리오 스위트 JSON을 생성하라.",
    "Generate a comprehensive QA suite JSON object that strictly conforms to the contract whitelists. Output the suite only.",
    "주어진 사이트 요약과 페이지 분석 결과를 사용해 contract 를 준수하는 시나리오 스위트를 작성하라. 출력은 단일 JSON 객체.",
    "Produce a QA suite JSON using only whitelisted step types, matchers, capture kinds and signals. Output JSON only.",
    "이 사이트에 대한 회귀 시나리오 스위트 JSON을 생성하라. 마크다운 펜스나 보조 텍스트 없음.",
    "Output one JSON object containing the full QA suite for this site, conforming to the contract.",
]

# ─── helpers ──────────────────────────────────────

def load_contract() -> str:
    return CONTRACT_PATH.read_text(encoding="utf-8")


def avg_reasoning_len(suite: dict) -> float:
    scns = suite.get("scenarios") or []
    if not scns:
        return 0.0
    return sum(len((s.get("reasoning") or "")) for s in scns) / len(scns)


def quality_tier(rec: dict) -> str:
    """원래 (Fix 1-5 적용 전) 티어 판정.

    enrichment 메타의 scenarios_full_resynth 비율이 높으면 원래 auto-built 였음을 의미.
    scenarios_header_only 비율이 높으면 원래 manual quality 였음을 의미.
    codex 는 별도 티어로 묶음.
    """
    teacher = rec.get("teacher")
    if teacher == "codex":
        return "codex"
    enrich = rec.get("enrichment") or {}
    full_resynth = enrich.get("scenarios_full_resynth") or 0
    header_only = enrich.get("scenarios_header_only") or 0
    total = full_resynth + header_only
    if total == 0:
        # enrichment 안 거친 케이스 → reasoning 길이 fallback
        suite = rec.get("suite") or {}
        avg_r = avg_reasoning_len(suite)
        if avg_r >= 100: return "manual"
        if avg_r >= 60:  return "auto-rich"
        if avg_r >= 30:  return "auto-lean"
        return "minimal"
    header_ratio = header_only / total
    if header_ratio >= 0.5:
        return "manual"           # 절반 이상 manual reasoning 보존
    if header_ratio >= 0.2:
        return "auto-rich"        # 일부 보존 + 다수 재합성
    return "auto-lean"            # 거의 전부 generic 이라 재합성


# ─── 입력 압축은 v2_compact_inputs 모듈 사용 ──────


def compact_suite(suite: dict) -> dict:
    """학습 타겟 — 내부 메타 제거, 미니파이 직전."""
    keep = {"suiteId","title","description","analysisContext","environment",
            "defaults","scenarios","reasoning"}
    return {k: v for k, v in suite.items() if k in keep}


# ─── thinking 블록 합성 ───────────────────────────

def build_site_thinking(rec: dict) -> str:
    """suite 전체에 대한 site-level thinking 블록.
    각 시나리오 reasoning 을 site-level 로 합쳐 모델이 분포 결정 근거를 학습."""
    aug = rec.get("augmentation") or {}
    site = rec.get("site") or ""
    suite = rec.get("suite") or {}
    scns = suite.get("scenarios") or []
    cat_counts = Counter(s.get("category") for s in scns)
    pri_counts = Counter(s.get("priority") for s in scns)
    n_scn = len(scns)

    head = (
        f"augmentation: mix={aug.get('mix','-')}, persona={aug.get('suggested_persona','-')}, "
        f"priority_focus={aug.get('priority_focus','-')}, perturb={aug.get('perturb','none')}, "
        f"subset={aug.get('subset_size','-')} (n_pages={aug.get('n_pages','?')}).\n"
        f"site={site}, n_scenarios={n_scn}, "
        f"clusters={dict(cat_counts)}, priorities={dict(pri_counts)}."
    )

    # 페이지별 시나리오 sample 6 — 각 시나리오의 합성된 reasoning 첫 줄/문장만
    seen_pages = set()
    page_lines = []
    for s in scns:
        if len(page_lines) >= 6:
            break
        pre = (s.get("preconditions") or [{}])[0]
        path = pre.get("url", "") if pre.get("type") == "goto" else ""
        if path in seen_pages:
            continue
        seen_pages.add(path)
        title = (s.get("title") or "").strip()[:60]
        cat = s.get("category", "")
        page_lines.append(f"- [{cat}] {path or '/'} : {title}")

    return head + "\n\n" + "\n".join(page_lines)


# ─── example builder ─────────────────────────────

def build_user_content(contract: str, site_summary_compact: dict, analysis_compact: dict,
                       policy_text: str, instruction: str) -> str:
    return (
        "[CONTRACT]\n" + contract.strip() +
        "\n\n[POLICY]\n" + policy_text +
        "\n\n[SITE-SUMMARY]\n" + json.dumps(site_summary_compact, ensure_ascii=False, separators=(",", ":")) +
        "\n\n[ANALYSIS-SUMMARY]\n" + json.dumps(analysis_compact, ensure_ascii=False, separators=(",", ":")) +
        "\n\n[INSTRUCTION]\n" + instruction.strip()
    )


def build_assistant_content(suite_min: str, thinking_text: str | None) -> str:
    """thinking_text 가 있으면 <think>...</think>\\n{suite} 형태로."""
    if thinking_text:
        return f"<think>\n{thinking_text}\n</think>\n\n{suite_min}"
    return suite_min


def make_example(contract: str, rec: dict, ti: dict, ss: dict,
                 instruction: str, use_thinking: bool, tier: str,
                 mojibake_stats: MojibakeStats) -> tuple[dict | None, int]:
    suite = rec.get("suite") or {}
    if not suite.get("scenarios"):
        return None, 0

    target_obj = compact_suite(suite)
    target_str = json.dumps(target_obj, ensure_ascii=False, separators=(",", ":"))
    site_compact = compact_site_summary(ss, stats=mojibake_stats)
    policy_text = format_policy_section(rec.get("augmentation"))

    # 1차: 모든 페이지 풀 brief
    an_compact = compact_analysis_summary(ti.get("analysis_summary") or {}, stats=mojibake_stats)
    user_content = build_user_content(contract, site_compact, an_compact, policy_text, instruction)
    thinking_text = build_site_thinking(rec) if use_thinking else None
    assistant_content = build_assistant_content(target_str, thinking_text)
    total = len(SYSTEM_TEXT) + len(user_content) + len(assistant_content)

    # 2차: 너무 크면 referenced 페이지만 풀 brief
    if total > MAX_TOTAL_CHARS:
        refs = collect_referenced_pages(suite)
        if refs:
            an_compact = compact_analysis_summary(
                ti.get("analysis_summary") or {},
                referenced_pages=refs,
                stats=mojibake_stats,
            )
            user_content = build_user_content(contract, site_compact, an_compact, policy_text, instruction)
            assistant_content = build_assistant_content(target_str, thinking_text)
            total = len(SYSTEM_TEXT) + len(user_content) + len(assistant_content)

    if total > MAX_TOTAL_CHARS:
        return None, total

    ex = {
        "messages": [
            {"role": "system", "content": SYSTEM_TEXT},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": assistant_content},
        ],
        "meta": {
            "teacher": rec.get("teacher"),
            "site": rec.get("site"),
            "aug_id": rec.get("aug_id"),
            "tier": tier,
            "use_thinking": use_thinking,
            "sample_weight": TIER_WEIGHTS.get(tier, 1.0),
            "n_scenarios": len(suite.get("scenarios") or []),
            "instructionIdx": INSTRUCTIONS.index(instruction),
        },
    }
    return ex, total


def split_site(site: str) -> str:
    if site in HOLDOUT_TEST_SITES:
        return "test"
    if site in HOLDOUT_VAL_SITES:
        return "val"
    return "train"


def main():
    rng = random.Random(SEED)
    contract = load_contract()
    DST.mkdir(parents=True, exist_ok=True)
    mojibake_stats = MojibakeStats()

    # site-summary 캐시
    site_summary_cache: dict[str, dict] = {}
    def get_ss(site: str) -> dict | None:
        if site in site_summary_cache:
            return site_summary_cache[site]
        p = SERVICES / site / "site-summary.json"
        if not p.exists():
            site_summary_cache[site] = None
            return None
        try:
            ss = json.loads(p.read_text(encoding="utf-8"))
            site_summary_cache[site] = ss
            return ss
        except Exception:
            site_summary_cache[site] = None
            return None

    splits: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    skipped_too_long = 0
    skipped_no_input = 0
    skipped_no_ss = 0
    n_total_pairs = 0

    tier_counts: Counter = Counter()
    by_split_teacher: dict[str, Counter] = defaultdict(Counter)

    # overlap 처리: claude 우선
    seen_keys: set[tuple[str, str]] = set()
    files: list[Path] = []
    for src in SRC_DIRS:
        for f in sorted(src.glob("**/*.json")):
            files.append(f)

    # Pre-process to dedupe overlaps (claude wins)
    selected: list[Path] = []
    by_key: dict[tuple, Path] = {}
    for f in files:
        teacher = f.parent.parent.name
        site = f.parent.name
        aug_id = f.stem
        key = (site, aug_id)
        if key in by_key:
            existing = by_key[key]
            if "claude" in str(f) and "codex" in str(existing):
                by_key[key] = f
        else:
            by_key[key] = f
    selected = list(by_key.values())

    for f in selected:
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        site = rec.get("site")
        aug_id = rec.get("aug_id")
        in_path = INPUTS / site / f"{aug_id}.json"
        if not in_path.exists():
            skipped_no_input += 1
            continue
        try:
            ti = json.loads(in_path.read_text(encoding="utf-8"))
        except Exception:
            skipped_no_input += 1
            continue
        ss = get_ss(site)
        if not ss:
            skipped_no_ss += 1
            continue

        tier = quality_tier(rec)
        tier_counts[tier] += 1
        split = split_site(site)
        think_ratio = THINK_RATIOS.get(tier, 0.0)

        # paraphrase 2 instruction × thinking 모드 결정
        # paraphrase ×4 (이전 ×2): 같은 input 에 다른 instruction 4종 → 모델이 instruction 변화에 robust
        # + 데이터 양 2배 증가. 같은 분포 유지, char-budget over 만 skip.
        chosen_instructions = rng.sample(INSTRUCTIONS, k=4)
        for instr in chosen_instructions:
            use_thinking = rng.random() < think_ratio
            ex, total = make_example(contract, rec, ti, ss, instr, use_thinking, tier, mojibake_stats)
            if ex is None:
                skipped_too_long += 1
                continue
            splits[split].append(ex)
            n_total_pairs += 1
            by_split_teacher[split][rec.get("teacher")] += 1

    # shuffle train/val (test 는 ordered keep)
    rng.shuffle(splits["train"])
    rng.shuffle(splits["val"])

    # 출력
    paths = {
        "train": DST / "qwen3-thinking-train.jsonl",
        "val":   DST / "qwen3-thinking-val.jsonl",
        "test":  DST / "qwen3-thinking-test.jsonl",
    }
    for split, exs in splits.items():
        with paths[split].open("w", encoding="utf-8") as fh:
            for ex in exs:
                fh.write(json.dumps(ex, ensure_ascii=False) + "\n")

    # split 별 thinking 비율 / weight 분포
    split_stats: dict[str, dict] = {}
    for split, exs in splits.items():
        thinking_on = sum(1 for e in exs if e["meta"]["use_thinking"])
        weight_avg = sum(e["meta"]["sample_weight"] for e in exs) / max(len(exs), 1)
        tiers = Counter(e["meta"]["tier"] for e in exs)
        split_stats[split] = {
            "count": len(exs),
            "thinking_on": thinking_on,
            "thinking_off": len(exs) - thinking_on,
            "thinking_on_pct": round(100 * thinking_on / max(len(exs), 1), 1),
            "avg_sample_weight": round(weight_avg, 2),
            "by_tier": dict(tiers),
            "by_teacher": dict(by_split_teacher[split]),
        }

    meta = {
        "version": "qwen3_thinking_v2",
        "ts": int(time.time()),
        "max_total_chars": MAX_TOTAL_CHARS,
        "seed": SEED,
        "system_text": SYSTEM_TEXT,
        "instructions": INSTRUCTIONS,
        "tier_weights": TIER_WEIGHTS,
        "thinking_ratios": THINK_RATIOS,
        "holdout_test_sites": HOLDOUT_TEST_SITES,
        "holdout_val_sites": HOLDOUT_VAL_SITES,
        "skipped_too_long": skipped_too_long,
        "skipped_no_input": skipped_no_input,
        "skipped_no_ss": skipped_no_ss,
        "n_total_pairs": n_total_pairs,
        "tier_file_counts": dict(tier_counts),
        "split_stats": split_stats,
        "outputs": {k: str(v.relative_to(ROOT)).replace("\\", "/") for k, v in paths.items()},
        "mojibake_stats": mojibake_stats.to_dict(),
        "user_message_includes_policy": True,
        "compact_module": "v2/scripts/v2_compact_inputs.py",
    }
    (DST / "qwen3-thinking-meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== Qwen3 thinking-aware SFT JSONL builder (v2) ===")
    print(f"src dirs : {[str(d) for d in SRC_DIRS]}")
    print(f"dst dir  : {DST}")
    print(f"total examples         : {n_total_pairs}")
    print(f"skipped too long       : {skipped_too_long}")
    print(f"skipped no input       : {skipped_no_input}")
    print(f"skipped no site-summary: {skipped_no_ss}")
    print(f"tier (file counts)     : {dict(tier_counts)}")
    for split in ("train", "val", "test"):
        s = split_stats[split]
        print(f"  {split:5s}: {s['count']:4d} ex (thinking_on {s['thinking_on_pct']}%, "
              f"avg_weight {s['avg_sample_weight']}, tiers={s['by_tier']}, teachers={s['by_teacher']})")
    print()
    print(f"--- mojibake stats ---")
    ms = mojibake_stats.to_dict()
    print(f"  detected : {ms['detected']}")
    print(f"  recovered: {ms['recovered']} ({100*ms['recovery_rate']:.1f}%)")
    print(f"  failed   : {ms['failed']}")
    if ms['failed_samples']:
        print(f"  fail samples (first 3):")
        for s in ms['failed_samples'][:3]:
            print(f"    - {s[:60]}")
    print()
    print(f"--- new in v2: ---")
    print(f"  user message [POLICY] section: enabled (augmentation 노출)")
    print(f"  shared compact module        : v2/scripts/v2_compact_inputs.py")
    print(f"  test holdout sites           : {len(HOLDOUT_TEST_SITES)} (확대됨)")


if __name__ == "__main__":
    main()

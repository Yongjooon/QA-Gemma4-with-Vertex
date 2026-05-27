"""v3 Phase 3 — build SFT JSONL for Qwen3-8B Stage A training.

Reads:
  - v3/data_clean/{site}/{site}_scenarios_part*.json  (base, sample_weight=1.0)
  - v3/data_clean/{site}/compact-input.json           (from Phase 1 T2)
  - v3/data_teacher/{site}/*.json                     (Phase 2-α, sample_weight=2.5)
  - v3/data_teacher_paraphrased/{site}/*.json         (Phase 2-β haiku, sample_weight=0.5) [optional]

Outputs:
  - v3/data/sft/qwen3-stage-a-v1.jsonl  (TRL SFTTrainer 'messages' format)

Per-suite processing:
  - Facet detected from suite content (part1=core_flows / part2=interactive / part3=cross_cutting)
  - Chunking: if output >14K tokens, split into 2-3 chunks (with [CHUNK] hint)
  - Instruction paraphrase: ×4 per suite (v2 pattern)
  - thinking 50% on / 50% off
  - Site-level holdout: train / val / test split

Usage:
  python v3/scripts/v3_build_sft_jsonl.py [--include-teacher] [--include-paraphrase]
"""
from __future__ import annotations
import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

try:
    import tiktoken
    _enc = tiktoken.get_encoding("cl100k_base")
    def tok_count(s): return len(_enc.encode(s))
except Exception:
    def tok_count(s): return len(s) // 3

V3_ROOT = Path(__file__).resolve().parent.parent
RNG = random.Random(20260512)

# ----- Holdout sites (v2 lesson — same sites in val/test, not train) -----
HOLDOUT_VAL = {"clien", "en_wikipedia", "fastcampus", "youtube", "wooribank",
               "kakaobank", "slack", "dropbox", "shopify", "notion"}
HOLDOUT_TEST = {"baemin", "11st", "naver", "amazon", "github", "stripe",
                "calendly", "asana", "figma", "salesforce", "wanted",
                "yes24", "musinsa", "stackoverflow", "ebay", "samsungcard",
                "shinhan", "yna", "oliveyoung"}

# ----- Facet detection from categories -----
FACET_CATS = {
    "core_flows": {"smoke", "regression", "e2e"},
    "interactive": {"authSensitive", "contentDiscovery", "form_fill",
                    "data_variable", "press_key", "select_check"},
    "cross_cutting": {"capture_compare", "deferredDynamic", "externalNavigation"},
}

# ----- Instruction paraphrase variants (v2 pattern) -----
INSTRUCTIONS = [
    "Generate a comprehensive QA suite JSON object that strictly conforms to the contract whitelists. Output the suite only.",
    "Produce a QA suite JSON using only whitelisted step types, matchers, capture kinds and signals. Output JSON only.",
    "Output one JSON object containing the full QA suite for this site, conforming to the contract.",
    "Create a single QA suite JSON for this site. Use only contract-whitelisted enums. JSON only, no explanation.",
]

SYSTEM_TEXT = (
    "You are a senior web QA engineer who generates production-quality QA scenario suites "
    "for Playwright automation. Output a single valid JSON object only. Use only whitelisted "
    "step types, matchers, capture kinds, signals. All nodeId references must come from the "
    "provided input. Use only autoScenarioEligible=true candidates for action steps. "
    "preconditions[0].url must match target nodeId's page path."
)

# Suite output budget per training row (tokens). Above this → chunk.
CHUNK_THRESHOLD = 14000


def detect_facet(scenarios: list[dict]) -> str:
    """Determine facet by category majority."""
    cats = Counter(sc.get("category") for sc in scenarios)
    scores = {f: sum(cats.get(c, 0) for c in cs) for f, cs in FACET_CATS.items()}
    return max(scores, key=scores.get)


def split_site(site: str) -> str:
    if site in HOLDOUT_TEST:
        return "test"
    if site in HOLDOUT_VAL:
        return "val"
    return "train"


def load_compact_input(site: str) -> str:
    """Load compact input for site (Phase 1 output)."""
    p = V3_ROOT / "data_clean" / site / "compact-input.json"
    if not p.exists():
        return ""
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        ss = json.dumps(d.get("site_summary") or {}, ensure_ascii=False)
        an = json.dumps(d.get("analysis_summary") or {}, ensure_ascii=False)
        return f"[SITE-SUMMARY]\n{ss}\n\n[ANALYSIS-SUMMARY]\n{an}"
    except Exception:
        return ""


CONTRACT_BLOCK = (
    "[CONTRACT]\n"
    "Step types (12): goto, fill, click, expect, capture, scroll, scrollToElement, "
    "waitFor, select, check, uncheck, press\n"
    "Matchers (13): toHaveURL, toContainURL, toBeVisible, toBeHidden, toHaveText, "
    "toContainText, toHaveValue, toHaveAttribute, toHaveCountGreaterThan, "
    "toChangeFromStored, textOrAriaStateChanged, toHaveScrollYLessThanOrEqual, toSatisfyAny\n"
    "Capture kinds (10): text, innerText, textContent, value, attribute, aria, "
    "screenshot, visible, url, scrollY\n"
    "Signals (8): urlChanged, urlChangedOptional, networkRequest, domChanged, "
    "domChangedOptional, scrollChanged, elementVisible, popupUrlContains"
)


def build_user_prompt(site: str, facet: str, chunk_idx: int, chunk_total: int,
                      compact_input: str, instruction: str) -> str:
    chunk_hint = (
        f"[CHUNK] {chunk_idx}of{chunk_total}\n" if chunk_total > 1 else ""
    )
    return (
        f"{CONTRACT_BLOCK}\n\n"
        f"[FACET] {facet}\n"
        f"{chunk_hint}"
        f"[SITE] {site}\n\n"
        f"{compact_input}\n\n"
        f"[INSTRUCTION] {instruction}"
    )


def chunk_scenarios(scenarios: list[dict], target_tokens: int = CHUNK_THRESHOLD) -> list[list[dict]]:
    """Split scenarios into chunks where each chunk's serialized JSON fits."""
    chunks = []
    current = []
    current_tokens = 0
    for sc in scenarios:
        sc_tokens = tok_count(json.dumps(sc, ensure_ascii=False))
        if current_tokens + sc_tokens > target_tokens and current:
            chunks.append(current)
            current = [sc]
            current_tokens = sc_tokens
        else:
            current.append(sc)
            current_tokens += sc_tokens
    if current:
        chunks.append(current)
    return chunks


def build_suite_skeleton(base_suite: dict, scenarios: list[dict]) -> dict:
    """Replicate suite metadata + replace scenarios with the chunk's subset."""
    out = {k: v for k, v in base_suite.items() if k != "scenarios"}
    out["scenarios"] = scenarios
    return out


def build_example(site: str, base_suite: dict, scenarios: list[dict],
                  source: str, facet: str, chunk_idx: int, chunk_total: int,
                  use_thinking: bool, sample_weight: float,
                  compact_input: str, instruction: str) -> dict:
    user_content = build_user_prompt(site, facet, chunk_idx, chunk_total,
                                     compact_input, instruction)
    suite_out = build_suite_skeleton(base_suite, scenarios)
    suite_json = json.dumps(suite_out, ensure_ascii=False, separators=(",", ":"))

    if use_thinking:
        thinking = (
            f"<think>\n"
            f"site={site}, facet={facet}, chunk={chunk_idx}/{chunk_total}, "
            f"n_scenarios={len(scenarios)}, source={source}\n"
            f"Categories: {dict(Counter(sc.get('category') for sc in scenarios))}\n"
            f"</think>\n\n"
        )
        assistant_content = thinking + suite_json
    else:
        assistant_content = suite_json

    return {
        "messages": [
            {"role": "system", "content": SYSTEM_TEXT},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": assistant_content},
        ],
        "meta": {
            "site": site,
            "facet": facet,
            "chunk": f"{chunk_idx}of{chunk_total}",
            "source": source,
            "use_thinking": use_thinking,
            "sample_weight": sample_weight,
            "n_scenarios": len(scenarios),
        },
    }


def process_suite_file(suite_path: Path, source: str, sample_weight: float,
                       compact_input: str, site: str) -> list[dict]:
    """Build SFT examples from one suite file (chunked + paraphrased)."""
    try:
        data = json.loads(suite_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    base_suite = data if "scenarios" in data else (data.get("suite") or data)
    scenarios = base_suite.get("scenarios") or []
    if not scenarios:
        return []
    facet = detect_facet(scenarios)
    chunks = chunk_scenarios(scenarios)
    chunk_total = len(chunks)

    examples = []
    for ci, chunk in enumerate(chunks, 1):
        chunk_weight = sample_weight * (1.0 if ci == 1 else 0.8)
        for instr in RNG.sample(INSTRUCTIONS, k=4):
            use_thinking = RNG.random() < 0.5  # 50/50
            ex = build_example(site, base_suite, chunk, source, facet, ci, chunk_total,
                               use_thinking, chunk_weight, compact_input, instr)
            examples.append(ex)
    return examples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path,
                        default=V3_ROOT / "data" / "sft")
    parser.add_argument("--include-teacher", action="store_true",
                        help="Include v3/data_teacher/ outputs (Phase 2-α)")
    parser.add_argument("--include-paraphrase", action="store_true",
                        help="Include v3/data_teacher_paraphrased/ (Phase 2-β haiku)")
    parser.add_argument("--max-seq-tokens", type=int, default=32768,
                        help="Skip examples whose total (system+user+assistant) tokens exceed this")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Cache compact inputs per site (loaded once)
    compact_cache: dict[str, str] = {}
    def get_compact(site: str) -> str:
        if site not in compact_cache:
            compact_cache[site] = load_compact_input(site)
        return compact_cache[site]

    splits: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    skipped_too_long = 0
    skipped_no_input = 0
    n_total = 0

    # Source: data_clean (sample_weight=1.0)
    for site_dir in sorted((V3_ROOT / "data_clean").iterdir()):
        if not site_dir.is_dir():
            continue
        site = site_dir.name
        ci = get_compact(site)
        if not ci:
            skipped_no_input += 1
            continue
        split = split_site(site)
        for sf in sorted(site_dir.glob(f"{site}_scenarios_part*.json")):
            for ex in process_suite_file(sf, "clean", 1.0, ci, site):
                total_tok = sum(tok_count(m["content"]) for m in ex["messages"])
                if total_tok > args.max_seq_tokens:
                    skipped_too_long += 1
                    continue
                ex["meta"]["seq_tokens"] = total_tok
                splits[split].append(ex)
                n_total += 1

    # Source: data_teacher (sample_weight=2.5)
    if args.include_teacher:
        td = V3_ROOT / "data_teacher"
        for site_dir in sorted(td.iterdir()) if td.exists() else []:
            if not site_dir.is_dir():
                continue
            site = site_dir.name
            ci = get_compact(site)
            if not ci:
                continue
            split = split_site(site)
            for sf in sorted(site_dir.glob("*.json")):
                # data_teacher format wraps the actual suite in "suite" key
                try:
                    raw = json.loads(sf.read_text(encoding="utf-8"))
                    if not raw.get("valid"):
                        continue
                    base_suite = raw.get("suite") or raw
                except Exception:
                    continue
                # Write to a temp suite path; pass as data
                scenarios = base_suite.get("scenarios") or []
                if not scenarios:
                    continue
                facet = detect_facet(scenarios)
                chunks = chunk_scenarios(scenarios)
                for ci_idx, chunk in enumerate(chunks, 1):
                    weight = 2.5 * (1.0 if ci_idx == 1 else 0.8)
                    for instr in RNG.sample(INSTRUCTIONS, k=4):
                        use_thinking = RNG.random() < 0.5
                        ex = build_example(site, base_suite, chunk, "teacher",
                                           facet, ci_idx, len(chunks),
                                           use_thinking, weight, ci, instr)
                        total_tok = sum(tok_count(m["content"]) for m in ex["messages"])
                        if total_tok > args.max_seq_tokens:
                            skipped_too_long += 1
                            continue
                        ex["meta"]["seq_tokens"] = total_tok
                        splits[split].append(ex)
                        n_total += 1

    # Shuffle train/val (test ordered)
    RNG.shuffle(splits["train"])
    RNG.shuffle(splits["val"])

    # Write
    paths = {
        "train": args.output_dir / "qwen3-stage-a-v1-train.jsonl",
        "val":   args.output_dir / "qwen3-stage-a-v1-val.jsonl",
        "test":  args.output_dir / "qwen3-stage-a-v1-test.jsonl",
    }
    for split, exs in splits.items():
        with paths[split].open("w", encoding="utf-8") as fh:
            for ex in exs:
                fh.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"\n=== Summary ===")
    print(f"  train: {len(splits['train']):,} rows")
    print(f"  val:   {len(splits['val']):,} rows")
    print(f"  test:  {len(splits['test']):,} rows")
    print(f"  total: {n_total:,} rows")
    print(f"  skipped (too long): {skipped_too_long}")
    print(f"  skipped (no compact input): {skipped_no_input} sites")

    for split, exs in splits.items():
        if not exs:
            continue
        seq_toks = [e["meta"]["seq_tokens"] for e in exs]
        sources = Counter(e["meta"]["source"] for e in exs)
        weights = Counter(round(e["meta"]["sample_weight"], 1) for e in exs)
        thinking_on = sum(1 for e in exs if e["meta"]["use_thinking"])
        facets = Counter(e["meta"]["facet"] for e in exs)
        print(f"\n[{split}] seq_tokens p50={sorted(seq_toks)[len(seq_toks)//2]:,} "
              f"p90={sorted(seq_toks)[int(len(seq_toks)*0.9)]:,} "
              f"max={max(seq_toks):,}")
        print(f"         sources={dict(sources)}")
        print(f"         weights={dict(weights)}")
        print(f"         facets={dict(facets)}")
        print(f"         thinking_on={thinking_on}/{len(exs)}")


if __name__ == "__main__":
    main()

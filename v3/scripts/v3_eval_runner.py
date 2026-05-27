"""v3.2 — evaluation runner for Stage A / Stage C / Stage D.

Differences from v2 eval runner:
  - max_new_tokens=20000 (v2 평가로그 lesson — 5K cutoff caused 0% validator)
  - vLLM 0.7.3 with optional guided_decoding (json schema)
  - raw_output saved per scenario (debug = essential per v2 lesson)
  - New metrics: contract_violation_rate, avoid_pattern_rate, output_truncation_rate

Modes:
  --no-guided: bare model output (Stage A 평가 — 학습 자체 능력 측정)
  --guided:    vLLM guided_json (Stage D — production inference)

Usage:
  python v3/scripts/v3_eval_runner.py \\
      --model gs://.../v3/outputs/qwen3-stage-a-v1/best \\
      --test-jsonl v3/data/sft/qwen3-stage-a-v1-test.jsonl \\
      --output v3/eval/qwen3-stage-a-v1.json \\
      [--guided]
"""
from __future__ import annotations
import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

V3_ROOT = Path(__file__).resolve().parent.parent


def load_test_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for ln in f:
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    return rows


def load_schema() -> dict:
    return json.loads((V3_ROOT / "docs" / "suite_schema.json").read_text(encoding="utf-8"))


def _normalize_json_text(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        end = text.find("```", 3)
        if end > 0:
            body = text[3:end]
            if body.startswith("json"):
                body = body[4:]
            text = body.strip()
    return text


def _balanced_json_objects(text: str):
    """Yield balanced JSON-looking object strings found in text."""
    for start, ch0 in enumerate(text):
        if ch0 != "{":
            continue
        depth = 0
        in_str = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        yield text[start:i + 1], start, i + 1
                        break


def _repair_top_level_key_boundaries(text: str) -> str:
    """Fix common long-generation mistakes between top-level suite fields."""
    repaired = text
    for key in ("environment", "defaults", "reasoning", "scenarios"):
        # Example: ... "analysisContext": {...}}, "environment": ...
        repaired = re.sub(r'\}\s*\}\s*,\s*"' + key + r'"\s*:',
                          r'},"' + key + r'":', repaired, count=1)
        # Example: ... "analysisContext": {...}, {"environment": ...
        repaired = re.sub(r'\}\s*,\s*\{\s*"' + key + r'"\s*:',
                          r'},"' + key + r'":', repaired, count=1)
    return repaired


def _extract_complete_scenario_objects(text: str) -> list[dict]:
    """Extract complete scenario objects from a possibly unfinished scenarios array."""
    m = re.search(r'"scenarios"\s*:\s*\[', text)
    if not m:
        return []
    start = m.end()
    scenarios: list[dict] = []
    obj_start: Optional[int] = None
    depth = 0
    in_str = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                obj_start = i
            depth += 1
        elif ch == "}":
            if depth <= 0:
                continue
            depth -= 1
            if depth == 0 and obj_start is not None:
                obj_text = text[obj_start:i + 1]
                try:
                    obj = json.loads(obj_text)
                except Exception:
                    obj_start = None
                    continue
                if isinstance(obj, dict):
                    scenarios.append(obj)
                obj_start = None
        elif ch == "]" and depth == 0:
            break
    return scenarios


def _suite_from_partial_scenarios(text: str) -> Optional[dict]:
    scenarios = _extract_complete_scenario_objects(text)
    if not scenarios:
        return None
    suite: dict = {"scenarios": scenarios}
    for key in ("suiteId", "title", "description"):
        m = re.search(r'"' + key + r'"\s*:\s*"((?:\\.|[^"\\])*)"', text)
        if m:
            try:
                suite[key] = json.loads('"' + m.group(1) + '"')
            except Exception:
                suite[key] = m.group(1)
    return suite


def extract_json_suite(text: str) -> tuple[Optional[dict], dict]:
    """Extract a QA suite, preferring objects with a non-empty scenarios list.

    Long unguided generations sometimes emit a malformed top-level object while
    still containing many complete scenario objects. In that case we return a
    partial suite and mark the extraction method explicitly.
    """
    text = _normalize_json_text(text)
    best_no_scenarios: Optional[dict] = None
    for variant_name, variant in (
        ("strict", text),
        ("top_level_repaired", _repair_top_level_key_boundaries(text)),
    ):
        for json_text, start, end in _balanced_json_objects(variant):
            try:
                obj = json.loads(json_text)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            scns = obj.get("scenarios")
            if isinstance(scns, list) and scns:
                return obj, {
                    "method": variant_name,
                    "strict_json_ok": variant_name == "strict",
                    "json_str_len": len(json_text),
                    "json_start": start,
                    "json_end": end,
                    "partial_scenarios": False,
                }
            if best_no_scenarios is None:
                best_no_scenarios = obj

    repaired = _repair_top_level_key_boundaries(text)
    partial = _suite_from_partial_scenarios(repaired) or _suite_from_partial_scenarios(text)
    if partial is not None:
        return partial, {
            "method": "partial_scenarios",
            "strict_json_ok": False,
            "json_str_len": None,
            "json_start": None,
            "json_end": None,
            "partial_scenarios": True,
            "partial_scenario_count": len(partial.get("scenarios") or []),
        }

    if best_no_scenarios is not None:
        return best_no_scenarios, {
            "method": "object_without_scenarios",
            "strict_json_ok": True,
            "json_str_len": None,
            "json_start": None,
            "json_end": None,
            "partial_scenarios": False,
        }
    return None, {
        "method": "none",
        "strict_json_ok": False,
        "json_str_len": None,
        "json_start": None,
        "json_end": None,
        "partial_scenarios": False,
    }


def extract_json_object(text: str) -> Optional[str]:
    """Backward-compatible JSON extraction helper."""
    suite, _info = extract_json_suite(text)
    if suite is None:
        return None
    return json.dumps(suite, ensure_ascii=False)


def strip_thinking(text: str) -> str:
    """Remove <think>...</think> blocks from assistant output."""
    return re.sub(r"<think>.*?</think>\s*", "", text, flags=re.DOTALL)


def collect_eligible_nodes_from_prompt(user_text: str) -> set[str]:
    """Parse the user prompt to extract eligible nodeIds (e=1 in compact form)."""
    eligible: set[str] = set()
    # Match compact input: "n": "...", or {n:..., e:1, ...}
    # Pattern: find each candidate object with e=1
    obj_pat = re.compile(r'\{[^{}]*"e"\s*:\s*1[^{}]*\}')
    n_pat = re.compile(r'"n"\s*:\s*"([^"]+)"')
    artifact_pat = re.compile(r'"artifact"\s*:\s*"([^"]+)"')
    # Track current page artifact (state machine over text)
    pos = 0
    while pos < len(user_text):
        # Find next artifact or candidate
        art_m = artifact_pat.search(user_text, pos)
        if not art_m:
            break
        artifact = art_m.group(1)
        # Find candidates until next artifact
        next_art = artifact_pat.search(user_text, art_m.end())
        end = next_art.start() if next_art else len(user_text)
        sub = user_text[art_m.end():end]
        for obj in obj_pat.findall(sub):
            n_m = n_pat.search(obj)
            if not n_m:
                continue
            n_val = n_m.group(1)
            if n_val.startswith("p"):  # already full qualifiedNodeId
                eligible.add(n_val)
            else:
                eligible.add(f"{artifact}:node-{n_val}")
        pos = end
    return eligible


def validate_against_contract(suite: dict, schema: dict, eligible_nids: set[str]) -> dict:
    """Return per-scenario validation results + aggregate metrics."""
    step_types = set(schema["definitions"]["step"]["properties"]["type"]["enum"])
    matchers = set(schema["definitions"]["assertion"]["properties"]["matcher"]["enum"])
    signals = set(schema["definitions"]["signal"]["properties"]["type"]["enum"])
    cap_kinds = set(schema["definitions"]["capture"]["properties"]["kind"]["enum"])
    if not isinstance(suite, dict):
        return {
            "n_scenarios": 0,
            "n_pass": 0,
            "pass_rate": 0.0,
            "n_violations": 0,
            "violation_rate": 0.0,
            "n_hallu_steps": 0,
            "hallu_rate": 0.0,
            "categories": {},
            "per_scenario": [],
            "ok": False,
            "errors": ["suite_not_object"],
        }
    scns = (suite or {}).get("scenarios") or []
    if not scns:
        return {
            "n_scenarios": 0,
            "n_pass": 0,
            "pass_rate": 0.0,
            "n_violations": 0,
            "violation_rate": 0.0,
            "n_hallu_steps": 0,
            "hallu_rate": 0.0,
            "categories": {},
            "per_scenario": [],
            "ok": False,
            "errors": ["no_scenarios"],
        }

    n_violations = 0
    n_hallu = 0
    n_steps = 0
    per_scn = []
    for sc in scns:
        errs = []
        for st in (sc.get("preconditions") or []) + (sc.get("steps") or []):
            n_steps += 1
            t = st.get("type")
            if t not in step_types:
                errs.append(f"step_type:{t!r}")
                n_violations += 1
            if t == "expect":
                m = (st.get("assertion") or {}).get("matcher")
                if m not in matchers:
                    errs.append(f"matcher:{m!r}")
                    n_violations += 1
            if t == "capture":
                k = (st.get("capture") or {}).get("kind")
                if k not in cap_kinds:
                    errs.append(f"capture_kind:{k!r}")
                    n_violations += 1
            for sig in (st.get("expectedSignals") or []):
                if sig.get("type") not in signals:
                    errs.append(f"signal:{sig.get('type')!r}")
                    n_violations += 1
            ref = st.get("targetRef") or {}
            nid = ref.get("nodeId")
            if nid and eligible_nids and nid not in eligible_nids:
                errs.append(f"hallu:{nid}")
                n_hallu += 1
        per_scn.append({"id": sc.get("scenarioId"), "ok": not errs, "errs": errs[:5]})

    n_pass = sum(1 for s in per_scn if s["ok"])
    return {
        "n_scenarios": len(scns),
        "n_pass": n_pass,
        "pass_rate": n_pass / len(scns),
        "n_violations": n_violations,
        "violation_rate": n_violations / max(n_steps, 1),
        "n_hallu_steps": n_hallu,
        "hallu_rate": n_hallu / max(n_steps, 1),
        "categories": dict(Counter(s.get("category") for s in scns)),
        "per_scenario": per_scn,
    }


def run_inference_vllm(model_path: str, prompts: list[str],
                       max_new_tokens: int, guided_schema: Optional[dict],
                       temperature: float = 0.2, top_p: float = 0.9,
                       max_model_len: int = 28672,
                       gpu_memory_utilization: float = 0.82,
                       max_num_seqs: int = 1,
                       batch_size: int = 1,
                       enforce_eager: bool = True,
                       stop: Optional[list[str]] = None) -> list[str]:
    """Run inference via vLLM. Returns list of generated strings (one per prompt)."""
    from vllm import LLM, SamplingParams
    extras = {}
    if guided_schema is not None:
        from vllm.sampling_params import GuidedDecodingParams
        extras["guided_decoding"] = GuidedDecodingParams(json=guided_schema)
    llm = LLM(model=model_path, dtype="bfloat16",
              max_model_len=max_model_len,
              gpu_memory_utilization=gpu_memory_utilization,
              max_num_seqs=max_num_seqs,
              enforce_eager=enforce_eager)
    sp = SamplingParams(
        temperature=temperature, top_p=top_p,
        max_tokens=max_new_tokens,
        stop=stop or ["<|im_end|>", "<|endoftext|>"],
        **extras,
    )
    results = []
    batch_size = max(1, batch_size)
    for start in range(0, len(prompts), batch_size):
        batch = prompts[start:start + batch_size]
        outputs = llm.generate(batch, sp)
        results.extend(out.outputs[0].text for out in outputs)
        print(f"Generated {len(results)}/{len(prompts)}", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="HF model path or GCS URI")
    parser.add_argument("--test-jsonl", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--guided", action="store_true",
                        help="Enable vLLM guided_json (Stage D production inference)")
    parser.add_argument("--max-new-tokens", type=int, default=20000)
    parser.add_argument("--max-model-len", type=int, default=28672)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.82)
    parser.add_argument("--max-num-seqs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--enforce-eager", action="store_true", default=True)
    parser.add_argument("--no-enforce-eager", dest="enforce_eager", action="store_false")
    parser.add_argument("--stop", action="append", default=None,
                        help="Stop sequence. Can be supplied multiple times.")
    parser.add_argument("--limit", type=int, default=0, help="Eval only N samples")
    parser.add_argument("--save-raw", action="store_true", default=True,
                        help="Save raw outputs per scenario (v2 lesson)")
    parser.add_argument("--raw-chars", type=int, default=500,
                        help="Number of raw output chars to save. 0 saves full raw output.")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    schema = load_schema()
    rows = load_test_jsonl(args.test_jsonl)
    if args.limit:
        rows = rows[:args.limit]
    print(f"Loaded {len(rows)} test rows")

    # Build prompts (the user message — assistant is what model must produce)
    prompts = []
    for r in rows:
        msgs = r["messages"]
        sys_msg = next((m["content"] for m in msgs if m["role"] == "system"), "")
        user_msg = next((m["content"] for m in msgs if m["role"] == "user"), "")
        prompts.append(f"<|im_start|>system\n{sys_msg}<|im_end|>\n"
                       f"<|im_start|>user\n{user_msg}<|im_end|>\n"
                       f"<|im_start|>assistant\n")

    print(f"Running inference: model={args.model}, guided={args.guided}, "
          f"max_new_tokens={args.max_new_tokens}, max_model_len={args.max_model_len}, "
          f"gpu_memory_utilization={args.gpu_memory_utilization}, "
          f"max_num_seqs={args.max_num_seqs}, batch_size={args.batch_size}, "
          f"enforce_eager={args.enforce_eager}, stop={args.stop}")
    t0 = time.time()
    outputs = run_inference_vllm(args.model, prompts, args.max_new_tokens,
                                  schema if args.guided else None,
                                  max_model_len=args.max_model_len,
                                  gpu_memory_utilization=args.gpu_memory_utilization,
                                  max_num_seqs=args.max_num_seqs,
                                  batch_size=args.batch_size,
                                  enforce_eager=args.enforce_eager,
                                  stop=args.stop)
    elapsed = time.time() - t0
    print(f"Inference done in {elapsed:.1f}s ({elapsed/len(rows):.2f}s/sample)")

    # Validate each output
    results = []
    aggregate = defaultdict(int)
    for i, (row, raw) in enumerate(zip(rows, outputs)):
        out_stripped = strip_thinking(raw)
        suite, extraction = extract_json_suite(out_stripped)
        truncated = len(raw) >= (args.max_new_tokens * 3.5 - 100)  # rough char threshold
        if suite is None:
            results.append({
                "site": row["meta"].get("site"),
                "ok": False,
                "error": "no_json_parsed",
                "extraction": extraction,
                "truncated": truncated,
                "raw_len": len(raw),
            })
            aggregate["parse_fail"] += 1
            continue

        user_msg = next(m["content"] for m in row["messages"] if m["role"] == "user")
        eligible = collect_eligible_nodes_from_prompt(user_msg)
        v = validate_against_contract(suite, schema, eligible)
        pass_rate = v.get("pass_rate", 0.0)
        rec = {
            "site": row["meta"].get("site"),
            "facet": row["meta"].get("facet"),
            "ok": pass_rate >= 0.9,  # validator pass if 90%+ scenarios pass
            "metrics": v,
            "extraction": extraction,
            "truncated": truncated,
            "raw_len": len(raw),
        }
        if args.save_raw:
            rec["raw_output"] = raw if args.raw_chars == 0 else raw[:args.raw_chars]
        results.append(rec)
        if rec["ok"]:
            aggregate["validator_pass"] += 1
        if truncated:
            aggregate["truncated"] += 1
        if not extraction.get("strict_json_ok"):
            aggregate["non_strict_json"] += 1
        if extraction.get("partial_scenarios"):
            aggregate["partial_scenarios"] += 1
        n_violations = v.get("n_violations", 0)
        n_hallu = v.get("n_hallu_steps", 0)
        n_scenarios = v.get("n_scenarios", 0)
        aggregate["total_violations"] += n_violations
        aggregate["total_hallu"] += n_hallu
        aggregate["total_steps"] += n_violations + (n_scenarios * 4)  # rough

    n_total = len(rows)
    summary = {
        "model": args.model,
        "guided": args.guided,
        "n_total": n_total,
        "validator_pass_rate": aggregate["validator_pass"] / n_total if n_total else 0,
        "parse_fail_rate": aggregate["parse_fail"] / n_total if n_total else 0,
        "non_strict_json_rate": aggregate["non_strict_json"] / n_total if n_total else 0,
        "partial_scenarios_rate": aggregate["partial_scenarios"] / n_total if n_total else 0,
        "truncation_rate": aggregate["truncated"] / n_total if n_total else 0,
        "violation_rate": aggregate["total_violations"] / max(aggregate["total_steps"], 1),
        "hallu_rate": aggregate["total_hallu"] / max(aggregate["total_steps"], 1),
        "elapsed_sec": elapsed,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "summary": summary,
        "per_row": results,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== Summary ===")
    for k, v in summary.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")
        else:
            print(f"  {k}: {v}")
    print(f"\nSaved: {args.output}")


if __name__ == "__main__":
    main()

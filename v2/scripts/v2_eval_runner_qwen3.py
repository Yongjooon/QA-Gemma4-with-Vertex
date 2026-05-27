#!/usr/bin/env python3
"""Qwen3 Stage A 학습 후 후반 N개 checkpoint 를 vLLM 으로 평가.

학습 끝나고 GCS 의 LoRA adapter checkpoint 들을 vLLM (base 모델 + LoRA attach) 으로
held-out test set 444 examples 위에 inference → JSON 파싱 / validator / 종합 점수 산정 →
best checkpoint 선정.

평가 데이터: site-level holdout (clien, en_wiki, fastcampus, youtube, wooribank,
kakaobank, slack — 학습에서 한 번도 안 본 7 사이트의 444 examples).

사용:
  python v2/scripts/v2_eval_runner_qwen3.py \
    --base_model Qwen/Qwen3-8B \
    --gcs_output_prefix gs://...-gemma4-training/outputs/qwen3-stage-a-v1 \
    --test_jsonl gs://...-gemma4-training/qwen3-stage-a-v1/qwen3-thinking-test.jsonl \
    --eval_output gs://...-gemma4-training/eval/qwen3-stage-a-results.json \
    --checkpoints last_15

종합 점수 (v3 plan §7.4):
  score = 0.40 * validator_pass_rate
        + 0.20 * min(avg_scenario_count / 30, 1.0)
        + 0.20 * cluster_coverage
        + 0.10 * step_type_entropy_normalized
        + 0.10 * (1 - nodeid_hallucination_rate)

타이밍 로그: 컨테이너 시작부터 inference 시작/완료까지 모든 walltime 기록.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# v2_validate_suite 같은 디렉토리에 같이 COPY 됨 (Dockerfile.qwen3_eval)
sys.path.insert(0, "/workspace")
from v2_validate_suite import validate_suite  # type: ignore


# ───────────────────────────────────────────────
# 타이밍
# ───────────────────────────────────────────────

T0 = time.time()


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(tag: str, msg: str = "") -> None:
    elapsed = time.time() - T0
    print(f"[TIMER {elapsed:7.1f}s | {_ts()}] {tag} {msg}", flush=True)


def timer(label: str):
    """with timer('foo'): ... → [TIMER ... ] foo took Xs"""
    class _T:
        def __enter__(self):
            self.t = time.time()
            log(f"{label}-start")
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            self.dt = time.time() - self.t
            log(f"{label}-done", f"took {self.dt:.1f}s")
    return _T()


# ───────────────────────────────────────────────
# CLI
# ───────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--base_model", default="Qwen/Qwen3-8B")
    p.add_argument("--gcs_output_prefix", required=True,
                   help="학습 output GCS prefix (checkpoint-N 들이 있는 곳)")
    p.add_argument("--test_jsonl", required=True,
                   help="held-out test set jsonl (gs:// 또는 local)")
    p.add_argument("--eval_output", required=True,
                   help="결과 JSON 저장 위치 (gs:// 또는 local)")
    p.add_argument("--checkpoints", default="last_15",
                   help="last_N (default last_15) 또는 step,step,... 콤마 구분")
    p.add_argument("--max_model_len", type=int, default=24576)
    p.add_argument("--max_new_tokens", type=int, default=6000)
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--top_p", type=float, default=0.8)
    p.add_argument("--gpu_memory_utilization", type=float, default=0.92)
    p.add_argument("--max_lora_rank", type=int, default=32)
    p.add_argument("--max_examples_per_ckpt", type=int, default=0,
                   help="0=전체 (444). 빠른 sanity check 시 작게 (예: 32)")
    p.add_argument("--batch_size", type=int, default=2,
                   help="HF generate batch size. 작을수록 long-output sample 의 batch lockup 영향 줄어듦.")
    return p.parse_args()


# ───────────────────────────────────────────────
# GCS helpers
# ───────────────────────────────────────────────

def _is_gcs(p: str) -> bool:
    return p.startswith("gs://")


def gsutil_run(args: list[str], **kw):
    return subprocess.run(["gsutil", *args], check=True, **kw)


def gcs_ls_checkpoints(gcs_prefix: str) -> list[tuple[int, str]]:
    """gs://.../checkpoint-{N}/ 디렉토리들 → [(N, gs_path), ...] sorted by N."""
    res = subprocess.run(
        ["gsutil", "ls", "-d", f"{gcs_prefix.rstrip('/')}/checkpoint-*"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        return []
    out = []
    for ln in res.stdout.splitlines():
        ln = ln.strip().rstrip("/")
        if "checkpoint-" not in ln:
            continue
        try:
            n = int(ln.rsplit("checkpoint-", 1)[-1])
            out.append((n, ln))
        except ValueError:
            continue
    out.sort(key=lambda x: x[0])
    return out


def select_checkpoints(all_ckpts: list[tuple[int, str]], spec: str) -> list[tuple[int, str]]:
    if spec.startswith("last_"):
        n = int(spec.split("_", 1)[1])
        return all_ckpts[-n:]
    wanted = {int(s) for s in spec.split(",") if s.strip()}
    return [(n, p) for (n, p) in all_ckpts if n in wanted]


def gcs_download_adapter(gcs_path: str, local_path: str) -> None:
    os.makedirs(local_path, exist_ok=True)
    gsutil_run(["-m", "rsync", "-r", gcs_path.rstrip("/") + "/", local_path + "/"])


def gcs_or_local_read(path: str) -> str:
    if _is_gcs(path):
        local = "/tmp/" + Path(path).name
        gsutil_run(["cp", path, local])
        return Path(local).read_text(encoding="utf-8")
    return Path(path).read_text(encoding="utf-8")


def write_output_json(path: str, obj: dict) -> None:
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if _is_gcs(path):
        local = "/tmp/eval_results.json"
        Path(local).write_text(text, encoding="utf-8")
        gsutil_run(["cp", local, path])
    else:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        Path(path).write_text(text, encoding="utf-8")


# ───────────────────────────────────────────────
# 입출력 파싱
# ───────────────────────────────────────────────

ANALYSIS_RE = re.compile(
    r"\[ANALYSIS-SUMMARY\]\s*\n(.+?)\n\s*\[INSTRUCTION\]", re.DOTALL,
)
THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


def extract_brief_from_user(user_text: str) -> dict | None:
    m = ANALYSIS_RE.search(user_text)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def extract_json_from_output(text: str) -> str:
    """모델 출력 → suite JSON 부분만. <think> 블록 제거 + 코드 펜스 정리."""
    s = THINK_RE.sub("", text).strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*\n?", "", s)
        s = re.sub(r"\n?```\s*$", "", s)
    return s.strip()


# ───────────────────────────────────────────────
# 메트릭 산정
# ───────────────────────────────────────────────

NUM_CLUSTER_TYPES = 7  # smoke, regression, e2e, deferredDynamic, authSensitive, externalNavigation, contentDiscovery
NUM_STEP_TYPES = 12


def step_type_entropy_normalized(counts: Counter) -> float:
    total = sum(counts.values())
    if total == 0:
        return 0.0
    H = 0.0
    for v in counts.values():
        if v == 0:
            continue
        p = v / total
        H -= p * math.log(p)
    H_max = math.log(NUM_STEP_TYPES)
    return min(H / H_max, 1.0) if H_max > 0 else 0.0


def per_example_score(text: str, brief: dict | None) -> dict:
    """단일 모델 출력 → 메트릭 dict.

    반환: {
      json_parsed: bool, validator_ok: bool, scenario_count: int,
      cluster_set: set[str], step_type_counts: Counter,
      nodeid_refs: int, nodeid_halluc: int, parse_error: str|None,
    }
    """
    payload = extract_json_from_output(text)
    res = {
        "json_parsed": False,
        "validator_ok": False,
        "scenario_count": 0,
        "cluster_set": set(),
        "step_type_counts": Counter(),
        "nodeid_refs": 0,
        "nodeid_halluc": 0,
        "parse_error": None,
    }
    try:
        suite = json.loads(payload)
        res["json_parsed"] = True
    except json.JSONDecodeError as e:
        res["parse_error"] = f"line {e.lineno} col {e.colno}: {e.msg}"
        return res
    vr = validate_suite(suite, brief=brief, strict=False)
    res["validator_ok"] = vr.ok
    st = vr.stats
    res["scenario_count"] = st.scenario_count
    res["cluster_set"] = set(st.cluster_counts.keys())
    res["step_type_counts"] = Counter(st.step_type_counts)
    res["nodeid_refs"] = st.nodeid_references
    res["nodeid_halluc"] = st.nodeid_hallucinations
    return res


def aggregate(per_results: list[dict]) -> dict:
    n = len(per_results)
    if n == 0:
        return {"composite_score": 0.0}
    parsed = [r for r in per_results if r["json_parsed"]]
    valid = [r for r in per_results if r["validator_ok"]]
    json_parse_rate = len(parsed) / n
    validator_pass_rate = len(valid) / n
    avg_scenario_count = (sum(r["scenario_count"] for r in valid) / len(valid)) if valid else 0.0
    cluster_union: set[str] = set()
    for r in valid:
        cluster_union |= r["cluster_set"]
    cluster_coverage = len(cluster_union) / NUM_CLUSTER_TYPES
    agg_step_counts: Counter = Counter()
    for r in valid:
        agg_step_counts.update(r["step_type_counts"])
    step_entropy = step_type_entropy_normalized(agg_step_counts)
    total_refs = sum(r["nodeid_refs"] for r in per_results)
    total_halluc = sum(r["nodeid_halluc"] for r in per_results)
    nodeid_halluc_rate = (total_halluc / total_refs) if total_refs > 0 else 0.0
    composite = (
        0.40 * validator_pass_rate
        + 0.20 * min(avg_scenario_count / 30.0, 1.0)
        + 0.20 * cluster_coverage
        + 0.10 * step_entropy
        + 0.10 * (1.0 - nodeid_halluc_rate)
    )
    return {
        "n": n,
        "json_parse_rate": round(json_parse_rate, 4),
        "validator_pass_rate": round(validator_pass_rate, 4),
        "avg_scenario_count": round(avg_scenario_count, 2),
        "cluster_coverage": round(cluster_coverage, 4),
        "cluster_union": sorted(cluster_union),
        "step_type_entropy": round(step_entropy, 4),
        "step_type_distribution": dict(agg_step_counts),
        "nodeid_total_refs": total_refs,
        "nodeid_total_halluc": total_halluc,
        "nodeid_hallucination_rate": round(nodeid_halluc_rate, 4),
        "composite_score": round(composite, 4),
    }


# ───────────────────────────────────────────────
# 메인
# ───────────────────────────────────────────────

def main() -> int:
    log("container-up", f"args entry, T0={_ts()}")
    args = parse_args()
    log("args", json.dumps(vars(args), ensure_ascii=False))

    # ─── test set 로드
    with timer("load-test-jsonl"):
        text = gcs_or_local_read(args.test_jsonl)
        examples = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            examples.append(json.loads(line))
        if args.max_examples_per_ckpt > 0:
            examples = examples[: args.max_examples_per_ckpt]
        log("load-test-jsonl", f"loaded {len(examples)} examples")

    # ─── checkpoint 목록 + 다운로드
    with timer("list-checkpoints"):
        all_ckpts = gcs_ls_checkpoints(args.gcs_output_prefix)
        log("list-checkpoints", f"found {len(all_ckpts)} total in GCS: "
            f"{[n for n, _ in all_ckpts][:5]}...{[n for n, _ in all_ckpts][-5:] if len(all_ckpts) > 5 else ''}")
        targets = select_checkpoints(all_ckpts, args.checkpoints)
        log("list-checkpoints", f"selected {len(targets)} → {[n for n, _ in targets]}")

    if not targets:
        print("[error] no checkpoints found / selected", file=sys.stderr)
        return 1

    local_root = "/workspace/eval_ckpts"
    os.makedirs(local_root, exist_ok=True)
    local_paths: dict[int, str] = {}
    for step, gcs in targets:
        local = f"{local_root}/checkpoint-{step}"
        with timer(f"download-checkpoint-{step}"):
            gcs_download_adapter(gcs, local)
        local_paths[step] = local

    # ─── HF Transformers + PeftModel 초기화 (vLLM 대체).
    # vLLM 0.8+ 는 cu124 driver 필요 → Vertex GPU VM cu121 호환 X. HF stack 으로 대체.
    # base 1회 로드 후 LoRA adapter 만 swap (PeftModel.set_adapter 또는 매 ckpt 새로 load).
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel

    with timer("base-model-init"):
        tokenizer = AutoTokenizer.from_pretrained(args.base_model, trust_remote_code=True)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        tokenizer.padding_side = "left"   # generation 시 left padding 필요
        base_model = AutoModelForCausalLM.from_pretrained(
            args.base_model,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            attn_implementation="flash_attention_2",
            trust_remote_code=True,
        )
        base_model.eval()

    # ─── 각 checkpoint 평가
    all_results: dict[str, Any] = {
        "base_model": args.base_model,
        "test_examples": len(examples),
        "checkpoints_evaluated": [],
        "started_at": _ts(),
    }

    BATCH_SIZE = args.batch_size
    # Qwen3 EOS = `<|im_end|>`. HF tokenizer 가 이를 eos_token_id 로 노출 → batch 안 한 sample 이
    # 일찍 끝나도 다른 sample 이 max_new_tokens 까지 가면 batch 전체가 그만큼 시간. batch_size 작게.
    eos_id = tokenizer.eos_token_id
    current_peft = None  # 이전 checkpoint 의 PeftModel reference (다음 ckpt 전 unload)

    for ckpt_idx, (step, _gcs) in enumerate(targets, 1):
        local = local_paths[step]
        log("ckpt-loop", f"=== checkpoint-{step} ({ckpt_idx}/{len(targets)}) ===")

        # prompt 빌드 (chat template, thinking on/off 별)
        with timer(f"checkpoint-{step}-prompt-build"):
            prompts: list[str] = []
            briefs: list[dict | None] = []
            metas: list[dict] = []
            for ex in examples:
                msgs = ex["messages"]
                msgs_input = [m for m in msgs if m["role"] != "assistant"]
                use_thinking = bool(ex.get("meta", {}).get("use_thinking", False))
                prompt = tokenizer.apply_chat_template(
                    msgs_input,
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=use_thinking,
                )
                prompts.append(prompt)
                user_text = next((m["content"] for m in msgs_input if m["role"] == "user"), "")
                briefs.append(extract_brief_from_user(user_text))
                metas.append(ex.get("meta", {}))

        # LoRA adapter attach (이전 ckpt 가 있으면 unload 후 새로 load)
        with timer(f"checkpoint-{step}-adapter-load"):
            if current_peft is not None:
                # PeftModel.unload() → base 만 남음
                base_for_next = current_peft.unload()
                del current_peft
                torch.cuda.empty_cache()
            else:
                base_for_next = base_model
            current_peft = PeftModel.from_pretrained(base_for_next, local)
            current_peft.eval()

        # 배치 inference
        with timer(f"checkpoint-{step}-inference") as tinfer:
            generated_texts: list[str] = []
            for batch_start in range(0, len(prompts), BATCH_SIZE):
                batch = prompts[batch_start : batch_start + BATCH_SIZE]
                inputs = tokenizer(
                    batch,
                    return_tensors="pt",
                    padding=True,
                    truncation=True,
                    max_length=args.max_model_len - args.max_new_tokens,
                ).to(current_peft.device)
                with torch.no_grad():
                    out_ids = current_peft.generate(
                        **inputs,
                        max_new_tokens=args.max_new_tokens,
                        do_sample=True,
                        temperature=args.temperature,
                        top_p=args.top_p,
                        pad_token_id=tokenizer.pad_token_id,
                        eos_token_id=eos_id,                # batch sample 일찍 종료 위해 명시
                    )
                # 입력 prompt 길이 만큼 잘라서 generation 부분만 디코드
                input_lens = inputs["input_ids"].shape[1]
                gen_only = out_ids[:, input_lens:]
                texts = tokenizer.batch_decode(gen_only, skip_special_tokens=True)
                generated_texts.extend(texts)
                # 더 자주 progress log (5 batch 마다) — 문제 진단 가시성 확보
                if (batch_start // BATCH_SIZE) % 5 == 0:
                    elapsed_in_inf = time.time() - tinfer.t
                    log(f"checkpoint-{step}-progress",
                        f"{batch_start + len(batch)}/{len(prompts)} elapsed={elapsed_in_inf:.0f}s")
        infer_dt = tinfer.dt
        ex_per_sec = len(prompts) / infer_dt if infer_dt > 0 else 0.0
        log(f"checkpoint-{step}-throughput",
            f"{len(prompts)} examples in {infer_dt:.1f}s = {ex_per_sec:.2f} ex/s")

        # 메트릭 + 디버그용 raw output sample 저장
        per_results: list[dict] = []
        per_results_thinking_on: list[dict] = []
        per_results_thinking_off: list[dict] = []
        raw_samples: list[dict] = []   # 첫 5개 raw output (디버그)
        for idx, (gen_text, brief, meta) in enumerate(zip(generated_texts, briefs, metas)):
            r = per_example_score(gen_text, brief)
            r["meta"] = {"site": meta.get("site"), "use_thinking": meta.get("use_thinking")}
            per_results.append(r)
            if meta.get("use_thinking"):
                per_results_thinking_on.append(r)
            else:
                per_results_thinking_off.append(r)
            if idx < 5:
                raw_samples.append({
                    "idx": idx,
                    "use_thinking": meta.get("use_thinking"),
                    "site": meta.get("site"),
                    "raw_output_len": len(gen_text),
                    "raw_output_first_500": gen_text[:500],
                    "raw_output_last_500": gen_text[-500:],
                    "json_parsed": r["json_parsed"],
                    "validator_ok": r["validator_ok"],
                    "parse_error": r.get("parse_error"),
                    "scenario_count": r["scenario_count"],
                })
        agg = aggregate(per_results)
        agg_on = aggregate(per_results_thinking_on)
        agg_off = aggregate(per_results_thinking_off)
        log(f"checkpoint-{step}-score",
            f"composite={agg['composite_score']} validator_pass={agg['validator_pass_rate']} "
            f"cluster_cov={agg['cluster_coverage']} nodeid_halluc={agg['nodeid_hallucination_rate']}")

        all_results["checkpoints_evaluated"].append({
            "step": step,
            "inference_seconds": round(infer_dt, 1),
            "examples_per_second": round(ex_per_sec, 2),
            "overall": agg,
            "thinking_on": agg_on,
            "thinking_off": agg_off,
            "raw_samples": raw_samples,   # 디버그용 — 첫 5개 raw output
        })
        # 중간 결과 저장 (장시간 평가 중 죽어도 일부 결과 보존)
        all_results["last_updated_at"] = _ts()
        write_output_json(args.eval_output, all_results)

    # ─── best 선정
    ranked = sorted(
        all_results["checkpoints_evaluated"],
        key=lambda c: c["overall"]["composite_score"],
        reverse=True,
    )
    if ranked:
        all_results["best_checkpoint_step"] = ranked[0]["step"]
        all_results["best_composite_score"] = ranked[0]["overall"]["composite_score"]
        all_results["ranking"] = [
            (c["step"], c["overall"]["composite_score"]) for c in ranked
        ]
    all_results["finished_at"] = _ts()
    all_results["total_seconds"] = round(time.time() - T0, 1)
    write_output_json(args.eval_output, all_results)
    log("all-done",
        f"total {all_results['total_seconds']}s, best=checkpoint-{all_results.get('best_checkpoint_step')} "
        f"score={all_results.get('best_composite_score')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

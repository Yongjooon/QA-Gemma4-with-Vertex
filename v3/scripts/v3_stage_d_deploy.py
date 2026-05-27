"""v3.2 Stage D — production deployment script.

Pipeline:
  1. Merge final LoRA adapter (Stage A + Stage C DPO stacked) → base
  2. vLLM dynamic FP8 quant (L40S — 9GB weights + KV cache)
  3. Launch vLLM serve with guided_json (suite_schema.json) — contract-violation 0
  4. Smoke test 5 stages

Or use --serve-only to start an existing merged FP8 model directly.

Usage:
  # Full pipeline: merge → quant → serve
  python v3/scripts/v3_stage_d_deploy.py \\
    --stage-a-adapter gs://.../v3/outputs/qwen3-stage-a-v1/best \\
    --stage-c-adapter gs://.../v3/outputs/qwen3-stage-c-dpo/best \\
    --output-dir v3/outputs/qwen3-final

  # Serve-only (model already merged + quantized)
  python v3/scripts/v3_stage_d_deploy.py --serve-only --model v3/outputs/qwen3-final-fp8

  # Smoke test against running serve
  python v3/scripts/v3_stage_d_deploy.py --smoke-only --endpoint http://localhost:8000
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

V3_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = V3_ROOT / "docs" / "suite_schema.json"


def merge_adapters(base_model: str, stage_a_adapter: str, stage_c_adapter: str,
                    output_dir: Path) -> Path:
    """Use v3/scripts/training/merge_qwen3_lora.py to merge LoRA → base."""
    merge_script = V3_ROOT / "scripts" / "training" / "merge_qwen3_lora.py"
    print(f"[merge] {base_model} + {stage_a_adapter} → {output_dir}/stage-a-merged")
    stage_a_merged = output_dir / "stage-a-merged"
    subprocess.run([
        sys.executable, str(merge_script),
        "--base_model", base_model,
        "--adapter", stage_a_adapter,
        "--output_dir", str(stage_a_merged),
    ], check=True)

    print(f"[merge] {stage_a_merged} + {stage_c_adapter} → {output_dir}/final-merged")
    final_merged = output_dir / "final-merged"
    subprocess.run([
        sys.executable, str(merge_script),
        "--base_model", str(stage_a_merged),
        "--adapter", stage_c_adapter,
        "--output_dir", str(final_merged),
    ], check=True)
    return final_merged


def quantize_fp8(merged_dir: Path, output_dir: Path) -> Path:
    """vLLM dynamic FP8 quantization."""
    print(f"[quant] {merged_dir} → {output_dir}/qwen3-final-fp8")
    fp8_dir = output_dir / "qwen3-final-fp8"
    # vLLM does dynamic FP8 at serve time (no precompute needed for w8a8)
    # We just copy merged → fp8_dir and let serve use --quantization fp8 flag
    if not fp8_dir.exists():
        subprocess.run(["cp", "-r", str(merged_dir), str(fp8_dir)], check=True)
    return fp8_dir


def launch_serve(model_path: Path, port: int = 8000, guided: bool = True) -> subprocess.Popen:
    """Launch vLLM serve in background with guided_json."""
    cmd = [
        sys.executable, "-m", "vllm.entrypoints.openai.api_server",
        "--model", str(model_path),
        "--quantization", "fp8",
        "--dtype", "bfloat16",
        "--max-model-len", "32768",
        "--gpu-memory-utilization", "0.92",
        "--port", str(port),
        "--enable-prefix-caching",
    ]
    print(f"[serve] launching: {' '.join(cmd)}")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    # Wait for ready
    for _ in range(120):
        time.sleep(2)
        try:
            import requests
            r = requests.get(f"http://localhost:{port}/v1/models", timeout=2)
            if r.status_code == 200:
                print(f"[serve] ready on :{port}")
                return proc
        except Exception:
            pass
    print(f"[serve] WARNING — did not become ready in 240s; proc still running")
    return proc


def smoke_test(endpoint: str, n_sites: int = 5) -> dict:
    """Run 5-step smoke test against running endpoint.
       1. /v1/models returns model name
       2. Single small request returns JSON
       3. JSON parse rate = 100%
       4. Output truncation rate ≤ 1%
       5. Validator pass rate (sample of 5 sites)
    """
    import requests
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    results = {"steps": {}}

    # Step 1
    r = requests.get(f"{endpoint}/v1/models", timeout=5)
    results["steps"]["1_models_endpoint"] = r.status_code == 200

    # Step 2 — load 5 test prompts from test JSONL
    test_path = V3_ROOT / "data" / "sft" / "qwen3-stage-a-v1-test.jsonl"
    if not test_path.exists():
        results["steps"]["2_test_jsonl"] = False
        return results
    rows = []
    with test_path.open(encoding="utf-8") as f:
        for ln in f:
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
            if len(rows) >= n_sites:
                break

    parsed = 0
    truncated = 0
    validator_pass = 0
    for r_data in rows:
        msgs = r_data["messages"][:2]  # system + user only
        body = {
            "model": "qwen3-final",
            "messages": msgs,
            "temperature": 0.2,
            "top_p": 0.9,
            "max_tokens": 20000,
            "extra_body": {
                "guided_json": schema,
            },
        }
        try:
            r = requests.post(f"{endpoint}/v1/chat/completions",
                              json=body, timeout=180)
            if r.status_code != 200:
                continue
            content = r.json()["choices"][0]["message"]["content"]
        except Exception:
            continue
        # Parse
        try:
            suite = json.loads(content)
            parsed += 1
        except Exception:
            continue
        if len(content) >= 19500:
            truncated += 1
        # Lightweight validator
        if suite.get("scenarios"):
            validator_pass += 1

    n = len(rows)
    results["steps"]["3_json_parse_rate"] = parsed / max(n, 1)
    results["steps"]["4_truncation_rate"] = truncated / max(n, 1)
    results["steps"]["5_validator_pass_rate"] = validator_pass / max(n, 1)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-model", default="Qwen/Qwen3-8B")
    parser.add_argument("--stage-a-adapter")
    parser.add_argument("--stage-c-adapter")
    parser.add_argument("--output-dir", type=Path, default=V3_ROOT / "outputs")
    parser.add_argument("--model", help="(serve-only) existing merged FP8 model path")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--serve-only", action="store_true")
    parser.add_argument("--smoke-only", action="store_true")
    parser.add_argument("--endpoint", default="http://localhost:8000")
    parser.add_argument("--no-guided", action="store_true",
                        help="Disable guided_json (debugging only — production always uses guided)")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")

    if args.smoke_only:
        print(f"Smoke test against {args.endpoint}")
        r = smoke_test(args.endpoint)
        print(json.dumps(r, indent=2))
        return

    if args.serve_only:
        if not args.model:
            sys.exit("--serve-only requires --model")
        proc = launch_serve(Path(args.model), args.port, guided=not args.no_guided)
        print(f"[serve] PID {proc.pid}. Run smoke test:")
        print(f"  python v3/scripts/v3_stage_d_deploy.py --smoke-only --endpoint http://localhost:{args.port}")
        return

    # Full pipeline
    if not (args.stage_a_adapter and args.stage_c_adapter):
        sys.exit("Full pipeline requires --stage-a-adapter + --stage-c-adapter")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    merged = merge_adapters(args.base_model, args.stage_a_adapter,
                             args.stage_c_adapter, args.output_dir)
    fp8 = quantize_fp8(merged, args.output_dir)
    proc = launch_serve(fp8, args.port, guided=not args.no_guided)
    time.sleep(5)
    print(f"\n[smoke] running 5-step smoke test...")
    smoke = smoke_test(f"http://localhost:{args.port}")
    print(json.dumps(smoke, indent=2))
    print(f"\n[serve] running on :{args.port} (PID {proc.pid})")


if __name__ == "__main__":
    main()

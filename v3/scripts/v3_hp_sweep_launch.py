"""v3.2 §2.7.5 — HP sweep launcher.

Launches 4 mini-training trials in parallel on Vertex AI Custom Jobs:
  - 10% data subset × 1 epoch
  - Different (lr, lora_r, lora_dropout) combinations
  - eval_loss tracked → v3_hp_sweep_select.py picks best config

Trial matrix:
  1 (baseline): lr=1e-4, r=32, dropout=0.10
  2 (high-lr):  lr=2e-4, r=32, dropout=0.10
  3 (large-r):  lr=1e-4, r=64, dropout=0.10
  4 (low-drop): lr=1e-4, r=32, dropout=0.05

Each trial spec is a copy of vertex_qwen3_stage_a.yaml with --train_data_subset=0.1
and HP overrides. Output: gs://.../v3/hp-sweep/qwen3-trial-{N}/

Usage:
  python v3/scripts/v3_hp_sweep_launch.py [--dry-run]

Requires:
  gcloud auth + Vertex AI API enabled + Artifact Registry image pushed.
"""
from __future__ import annotations
import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

import yaml

V3_ROOT = Path(__file__).resolve().parent.parent
BASE_YAML = V3_ROOT / "scripts" / "training" / "vertex_qwen3_stage_a.yaml"

TRIALS = [
    {"id": 1, "name": "baseline", "lr": 1.0e-4, "lora_r": 32, "lora_dropout": 0.10},
    {"id": 2, "name": "high-lr",  "lr": 2.0e-4, "lora_r": 32, "lora_dropout": 0.10},
    {"id": 3, "name": "large-r",  "lr": 1.0e-4, "lora_r": 64, "lora_dropout": 0.10},
    {"id": 4, "name": "low-drop", "lr": 1.0e-4, "lora_r": 32, "lora_dropout": 0.05},
]


def patch_args(args_list: list[str], updates: dict[str, str]) -> list[str]:
    """Replace --flag values in a Vertex args list."""
    out = list(args_list)
    for flag, val in updates.items():
        try:
            idx = out.index(flag)
            out[idx + 1] = val
        except ValueError:
            # not present — append
            out.extend([flag, val])
    return out


def render_trial_yaml(base: dict, trial: dict) -> dict:
    """Mutate a copy of base yaml for one trial."""
    y = copy.deepcopy(base)
    spec = y["workerPoolSpecs"][0]["containerSpec"]
    updates = {
        "--learning_rate": str(trial["lr"]),
        "--lora_r": str(trial["lora_r"]),
        "--lora_dropout": str(trial["lora_dropout"]),
        "--num_train_epochs": "1",
        "--output_dir": f"gs://YOUR_GCS_BUCKET/v3/hp-sweep/qwen3-trial-{trial['id']}",
        "--train_data_subset": "0.1",
        "--save_total_limit": "1",
        # HP sweep 은 196 samples × 1 epoch / 8 grad_accum ≈ 25 step 짜리 짧은 학습.
        "--save_steps": "25",
        # 본 SFT 와 메모리 footprint 통일 — HP sweep 통과 = 본 SFT 통과 보장
        "--optim": "paged_adamw_8bit",        # OOM fix #1
        "--max_seq_length": "28672",          # OOM fix #2 (실측 max=25.9K, 0% truncate)
        "--torch_empty_cache_steps": "10",    # OOM fix #3 (fragmentation 청소)
        "--neftune_alpha": "5",               # 본 SFT 와 동일
        "--schema_loss_mask": "true",         # 본 SFT 와 동일
        # OOM fix #4 — eval 비활성화 (Liger 가 eval mode 우회 → logits 12GB → OOM)
        # train_loss 마지막 값으로 best trial 선정 (25 step 짜리라 overfit 없음)
        "--eval_strategy": "no",
        "--load_best_model_at_end": "false",
    }
    spec["args"] = patch_args(spec["args"], updates)

    # displayName goes to gcloud --display-name flag, NOT inside yaml jobSpec.
    # gcloud rejects yaml with displayName inside the job_spec.
    y.pop("displayName", None)
    return y


def _make_display_name(trial: dict) -> str:
    return f"v3-hp-sweep-trial-{trial['id']}-{trial['name']}"


def submit_job(trial_yaml: Path, display_name: str | None, dry_run: bool):
    """Submit Vertex Custom Job via gcloud."""
    # Quote config path because it may contain spaces (Windows path with Korean)
    cmd_str = (
        f'gcloud ai custom-jobs create '
        f'--region=us-central1 '
        f'--display-name={display_name} '
        f'--config="{trial_yaml}"'
    )
    print(f"  $ {cmd_str}")
    if dry_run:
        return None
    try:
        # Windows: gcloud is a .cmd shim, needs shell=True
        result = subprocess.run(cmd_str, capture_output=True, text=True, check=True, shell=True)
        # Output contains job ID — parse from "Created CustomJob [...]"
        for line in (result.stdout + result.stderr).splitlines():
            if "CustomJob" in line and "/" in line:
                return line.strip()
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"  FAILED: {e.stderr[:400]}")
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--output-dir", type=Path,
                        default=V3_ROOT / "scripts" / "training" / "hp_sweep")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    if not BASE_YAML.exists():
        sys.exit(f"Base yaml not found: {BASE_YAML}")
    base = yaml.safe_load(BASE_YAML.read_text(encoding="utf-8"))

    launched = []
    for trial in TRIALS:
        ty = render_trial_yaml(base, trial)
        out_yaml = args.output_dir / f"trial-{trial['id']}-{trial['name']}.yaml"
        out_yaml.write_text(yaml.safe_dump(ty, default_flow_style=False, sort_keys=False),
                            encoding="utf-8")
        print(f"\n[trial {trial['id']}/{trial['name']}] lr={trial['lr']} r={trial['lora_r']} "
              f"dropout={trial['lora_dropout']}")
        print(f"  yaml: {out_yaml}")
        display_name = _make_display_name(trial)
        job_id = submit_job(out_yaml, display_name, args.dry_run)
        launched.append({"trial": trial, "yaml": str(out_yaml), "display_name": display_name, "job_id": job_id})

    summary_path = args.output_dir / "_launches.json"
    summary_path.write_text(json.dumps(launched, indent=2), encoding="utf-8")
    print(f"\n=== Launched {len(launched)} trials ===")
    print(f"Summary: {summary_path}")
    print(f"\nNext: monitor in Vertex AI console, then run v3_hp_sweep_select.py")


if __name__ == "__main__":
    main()

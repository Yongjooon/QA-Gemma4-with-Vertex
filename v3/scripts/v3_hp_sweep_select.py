"""v3.2 §2.7.5 — HP sweep result selection.

Reads eval_loss from each trial's output_dir (gs://.../v3/hp-sweep/qwen3-trial-N/),
parses TrainerState trainer_state.json, picks best config by final eval_loss.

Outputs:
  v3/scripts/training/hp_sweep/_best_config.json — best (lr, lora_r, lora_dropout)
  + updated vertex_qwen3_stage_a.yaml suggestion

Usage:
  python v3/scripts/v3_hp_sweep_select.py [--gcs-prefix gs://...]
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
from pathlib import Path

V3_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GCS = "gs://YOUR_GCS_BUCKET/v3/hp-sweep"


def gsutil_cat(uri: str) -> str | None:
    try:
        r = subprocess.run(["gsutil", "cat", uri],
                           capture_output=True, text=True, check=False)
        if r.returncode == 0:
            return r.stdout
    except Exception:
        pass
    return None


def gsutil_ls(uri: str) -> list[str]:
    try:
        r = subprocess.run(["gsutil", "ls", uri],
                           capture_output=True, text=True, check=False)
        if r.returncode == 0:
            return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    except Exception:
        pass
    return []


def find_latest_checkpoint(trial_dir: str) -> str | None:
    """List checkpoint-N subdirs in trial_dir, return latest."""
    entries = gsutil_ls(f"{trial_dir.rstrip('/')}/")
    ckpts = [e for e in entries if "checkpoint-" in e]
    if not ckpts:
        return None
    # Sort by step number
    def step(p):
        try:
            return int(p.rstrip("/").rsplit("checkpoint-", 1)[1])
        except Exception:
            return -1
    return sorted(ckpts, key=step)[-1].rstrip("/")


def read_eval_loss(trial_dir: str) -> dict | None:
    """Read trainer_state.json from latest checkpoint and extract best eval_loss."""
    ckpt = find_latest_checkpoint(trial_dir)
    if not ckpt:
        return None
    state_uri = f"{ckpt}/trainer_state.json"
    raw = gsutil_cat(state_uri)
    if not raw:
        return None
    try:
        state = json.loads(raw)
    except Exception:
        return None
    eval_losses = [e["eval_loss"] for e in (state.get("log_history") or [])
                   if "eval_loss" in e]
    train_losses = [e["loss"] for e in (state.get("log_history") or [])
                    if "loss" in e and "eval_loss" not in e]
    return {
        "checkpoint": ckpt,
        "best_eval_loss": min(eval_losses) if eval_losses else None,
        "final_eval_loss": eval_losses[-1] if eval_losses else None,
        "final_train_loss": train_losses[-1] if train_losses else None,
        "global_step": state.get("global_step"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gcs-prefix", default=DEFAULT_GCS)
    parser.add_argument("--output", type=Path,
                        default=V3_ROOT / "scripts" / "training" / "hp_sweep" / "_best_config.json")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")

    # Read launches log
    launches_path = V3_ROOT / "scripts" / "training" / "hp_sweep" / "_launches.json"
    if not launches_path.exists():
        sys.exit(f"Launches log not found: {launches_path}. Run v3_hp_sweep_launch.py first.")
    launches = json.loads(launches_path.read_text(encoding="utf-8"))

    results = []
    for L in launches:
        t = L["trial"]
        trial_dir = f"{args.gcs_prefix.rstrip('/')}/qwen3-trial-{t['id']}"
        print(f"\n[trial {t['id']}/{t['name']}] reading {trial_dir}")
        metrics = read_eval_loss(trial_dir)
        if not metrics:
            print(f"  no metrics found")
            continue
        # OOM fix: eval 비활성화 → eval_loss None 가능. final_train_loss 로 fallback.
        eval_str = f"{metrics['best_eval_loss']:.4f}" if metrics['best_eval_loss'] is not None else "N/A (eval off)"
        train_str = f"{metrics['final_train_loss']:.4f}" if metrics['final_train_loss'] is not None else "N/A"
        print(f"  best_eval_loss={eval_str}  final_train_loss={train_str}  step={metrics['global_step']}")
        results.append({"trial": t, "metrics": metrics})

    if not results:
        sys.exit("No completed trials. Wait for jobs to finish.")

    # Best 선정 우선순위: eval_loss > train_loss (eval 비활성화 시 train_loss 사용)
    has_eval = any(r["metrics"].get("best_eval_loss") is not None for r in results)
    if has_eval:
        best = min(results, key=lambda r: r["metrics"]["best_eval_loss"] or float("inf"))
        best_metric_key = "best_eval_loss"
        best_metric_label = "eval_loss"
    else:
        # OOM fix: eval 없을 때 final_train_loss 기준
        print("\n[note] eval 비활성화 모드 — final_train_loss 로 best 선정")
        best = min(results, key=lambda r: r["metrics"]["final_train_loss"] or float("inf"))
        best_metric_key = "final_train_loss"
        best_metric_label = "train_loss"

    print(f"\n=== Best config ===")
    print(f"  Trial {best['trial']['id']} ({best['trial']['name']})")
    print(f"  lr={best['trial']['lr']}  lora_r={best['trial']['lora_r']}  "
          f"lora_dropout={best['trial']['lora_dropout']}")
    print(f"  {best_metric_label}={best['metrics'][best_metric_key]:.4f}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "best_trial": best["trial"],
        "best_metrics": best["metrics"],
        "all_results": results,
    }, indent=2), encoding="utf-8")
    print(f"\nSaved: {args.output}")
    print("\nApply to vertex_qwen3_stage_a.yaml:")
    print(f"  --learning_rate {best['trial']['lr']}")
    print(f"  --lora_r {best['trial']['lora_r']}")
    print(f"  --lora_dropout {best['trial']['lora_dropout']}")


if __name__ == "__main__":
    main()

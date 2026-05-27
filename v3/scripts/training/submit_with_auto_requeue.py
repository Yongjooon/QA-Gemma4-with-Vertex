#!/usr/bin/env python3
"""Vertex Custom Job 을 submit 하고 preemption / 일시 fail 시 자동 re-submit.

전제: 학습 스크립트 (train_qwen3_qlora.py) 가 --resume_from_checkpoint=auto 로
output_dir 안의 latest checkpoint 를 자동 탐색해서 이어서 학습.
이 래퍼는 그 위에서 job 자체가 죽으면 새 job 을 같은 yaml/output_dir 로 다시 submit.

전체 학습이 끝난 신호:
  - output_dir 의 train_results.json (또는 trainer_state.json 의 epoch >= num_train_epochs)
  - 또는 적절한 step 도달 (max_steps 기준)
이 두 가지 중 하나라도 만족하면 종료. 아니면 새 job submit.

사용법:
  python v2/scripts/training/submit_with_auto_requeue.py \
      --config v2/data/sft/vertex_qwen3_stage_a_job.yaml \
      --display-name-prefix qwen3-stage-a \
      --region us-central1 \
      --output-gs-prefix gs://...-gemma4-training/outputs/qwen3-stage-a-v1 \
      --max-attempts 8 \
      --poll-seconds 300

비용 안전:
  - max-attempts (default 8) 도달 시 강제 종료
  - 이미 학습 완료 감지 시 새 job 안 띄움
  - 매 attempt 사이 SLEEP (default 5분)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# Windows 에서 gcloud / gsutil 은 .cmd 래퍼 → subprocess 가 PATH 에서 직접 못 찾음.
# shutil.which 로 절대경로 해석.
GCLOUD = shutil.which("gcloud") or "gcloud"
GSUTIL = shutil.which("gsutil") or "gsutil"


# ─── gcloud helpers ───────────────────────────────

def _run(cmd: list[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    print(f"[gcloud] $ {' '.join(cmd)}", flush=True)
    if capture:
        return subprocess.run(cmd, check=check, capture_output=True, text=True)
    return subprocess.run(cmd, check=check)


def submit_job(config_path: str, display_name: str, region: str) -> str:
    """gcloud ai custom-jobs create → custom job ID 반환."""
    cmd = [
        GCLOUD, "ai", "custom-jobs", "create",
        f"--region={region}",
        f"--display-name={display_name}",
        f"--config={config_path}",
        "--format=value(name)",   # projects/.../locations/.../customJobs/<id>
    ]
    res = _run(cmd, check=True)
    name = res.stdout.strip().splitlines()[-1].strip()
    print(f"[submit] job name: {name}", flush=True)
    return name


def describe_job(job_name: str, region: str) -> dict:
    cmd = [
        GCLOUD, "ai", "custom-jobs", "describe",
        job_name.split("/")[-1],
        f"--region={region}",
        "--format=json",
    ]
    res = _run(cmd, check=True)
    return json.loads(res.stdout)


# ─── job 완료 / preemption 감지 ─────────────────

JOB_TERMINAL_OK = {"JOB_STATE_SUCCEEDED"}
JOB_TERMINAL_BAD = {"JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_EXPIRED"}
PREEMPTION_HINTS = ("preempt", "evict", "killed", "OOM", "spot interrupted")


def is_preemption_failure(state: str, error_message: str) -> bool:
    if state not in JOB_TERMINAL_BAD:
        return False
    msg = (error_message or "").lower()
    return any(h.lower() in msg for h in PREEMPTION_HINTS)


# ─── 학습 완료 감지 (output_dir 검사) ─────────────

def training_completed(output_gs_prefix: str, target_epochs: float) -> bool:
    """output_dir/trainer_state.json 또는 train_results.json 으로 학습 완료 판정."""
    if not output_gs_prefix:
        return False
    # 1) train_results.json (학습 끝나면 항상 생성)
    res = subprocess.run(
        [GSUTIL, "ls", f"{output_gs_prefix.rstrip('/')}/train_results.json"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode == 0:
        print(f"[done-check] train_results.json found → completed", flush=True)
        return True
    # 2) latest checkpoint 의 trainer_state.json 확인
    res = subprocess.run(
        [GSUTIL, "ls", "-d", f"{output_gs_prefix.rstrip('/')}/checkpoint-*"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return False
    ckpts = sorted(
        (ln.strip().rstrip("/") for ln in res.stdout.splitlines() if ln.strip()),
        key=lambda p: int(p.rsplit("checkpoint-", 1)[-1]) if "checkpoint-" in p else -1,
    )
    latest = ckpts[-1]
    state_path = f"{latest}/trainer_state.json"
    res = subprocess.run(
        [GSUTIL, "cat", state_path],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        return False
    try:
        st = json.loads(res.stdout)
        epoch = float(st.get("epoch", 0))
        if epoch >= target_epochs - 1e-3:
            print(f"[done-check] {latest} epoch={epoch} >= target={target_epochs} → completed", flush=True)
            return True
    except Exception:
        pass
    return False


# ─── 메인 loop ────────────────────────────────────

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True, help="rendered Vertex job yaml")
    p.add_argument("--display-name-prefix", default="qwen3-stage-a")
    p.add_argument("--region", default="us-central1")
    p.add_argument("--output-gs-prefix", required=True,
                   help="학습 output_dir GCS prefix (학습 완료 감지용)")
    p.add_argument("--target-epochs", type=float, default=3.0)
    p.add_argument("--max-attempts", type=int, default=8,
                   help="비용 안전: 최대 N 회까지만 재시도")
    p.add_argument("--poll-seconds", type=int, default=300,
                   help="job 상태 확인 주기 (초)")
    args = p.parse_args()

    log_path = ROOT / "v2" / "data" / "sft" / "auto_requeue_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(event: str, data: dict):
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": datetime.now(timezone.utc).isoformat(),
                "event": event,
                **data,
            }, ensure_ascii=False) + "\n")
        print(f"[log] {event}: {data}", flush=True)

    attempt = 0
    while attempt < args.max_attempts:
        attempt += 1
        # 학습 이미 완료 시 즉시 종료 (재실행 방어)
        if training_completed(args.output_gs_prefix, args.target_epochs):
            log_event("already_completed", {"attempt": attempt})
            print("[main] training already completed. exiting.", flush=True)
            return 0

        ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        display_name = f"{args.display_name_prefix}-attempt{attempt}-{ts}"
        log_event("submit", {"attempt": attempt, "display_name": display_name})

        try:
            job_name = submit_job(args.config, display_name, args.region)
        except subprocess.CalledProcessError as e:
            log_event("submit_failed", {
                "attempt": attempt,
                "stderr": (e.stderr or "")[-500:],
            })
            time.sleep(60)
            continue

        # 폴링
        last_state = None
        while True:
            time.sleep(args.poll_seconds)
            try:
                info = describe_job(job_name, args.region)
            except subprocess.CalledProcessError as e:
                print(f"[poll] describe failed: {e.stderr[:200] if e.stderr else e}", flush=True)
                continue
            state = info.get("state")
            if state != last_state:
                log_event("state_change", {
                    "attempt": attempt,
                    "job": job_name.split("/")[-1],
                    "state": state,
                })
                last_state = state
            if state in JOB_TERMINAL_OK:
                log_event("succeeded", {"attempt": attempt, "job": job_name.split("/")[-1]})
                # 한 번 더 학습 완료 확인
                if training_completed(args.output_gs_prefix, args.target_epochs):
                    print("[main] all done.", flush=True)
                    return 0
                # 완료 신호 없는데 SUCCEEDED 면 → 짧은 학습 종료. 재시도해서 epoch 채움.
                log_event("succeeded_but_incomplete", {"attempt": attempt})
                break
            if state in JOB_TERMINAL_BAD:
                err = info.get("error", {}).get("message", "")
                preempt = is_preemption_failure(state, err)
                log_event("terminal_failure", {
                    "attempt": attempt,
                    "job": job_name.split("/")[-1],
                    "state": state,
                    "preemption": preempt,
                    "error": err[:300],
                })
                if not preempt:
                    print(f"[main] non-preemption failure, but will still retry: {err[:200]}", flush=True)
                break
        # next attempt
        print(f"[main] short backoff before attempt {attempt + 1} ...", flush=True)
        time.sleep(60)

    log_event("max_attempts_reached", {"max_attempts": args.max_attempts})
    print(f"[main] reached max attempts ({args.max_attempts}). aborting.", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())

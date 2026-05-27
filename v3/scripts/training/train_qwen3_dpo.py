"""Qwen3-8B + QLoRA Stage C DPO trainer (v3.2 always-run).

Loads Stage A LoRA adapter, applies DPO on top with audit-based contract-aware
negatives (~8K pairs). Expected lift: +2-4%p validator pass rate.

Reuses v2/v3 preemption infra (auto-resume, GCS sync, FLEX_START).

CLI compatible with vertex_qwen3_stage_c_dpo.yaml.
"""
from __future__ import annotations
import argparse
import inspect
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

import torch
from datasets import Dataset
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainerCallback,
)
from trl import DPOConfig, DPOTrainer


DEFAULT_MODEL = "Qwen/Qwen3-8B"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Qwen3-8B + QLoRA Stage C DPO trainer")
    p.add_argument("--model_name_or_path", default=DEFAULT_MODEL)
    p.add_argument("--stage_a_adapter", required=True,
                   help="Stage A LoRA adapter path (local or gs://). Loaded as base.")
    p.add_argument("--train_file", required=True,
                   help="DPO pairs jsonl: {prompt, chosen, rejected} per row")
    p.add_argument("--output_dir", default=os.getenv("AIP_MODEL_DIR", "./outputs"))

    # QLoRA
    p.add_argument("--use_qlora", type=str, default="true")
    p.add_argument("--lora_r", type=int, default=16,
                   help="DPO LoRA r — smaller than Stage A (less capacity needed)")
    p.add_argument("--lora_alpha", type=int, default=32)
    p.add_argument("--lora_dropout", type=float, default=0.05)
    p.add_argument("--lora_target_modules",
                   default="q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj")

    # DPO
    p.add_argument("--beta", type=float, default=0.1, help="DPO temperature")
    p.add_argument("--max_length", type=int, default=16384,
                   help="Total length cap (prompt+chosen or prompt+rejected)")
    p.add_argument("--max_prompt_length", type=int, default=4096)

    # Training
    p.add_argument("--num_train_epochs", type=float, default=1.0)
    p.add_argument("--per_device_train_batch_size", type=int, default=1)
    p.add_argument("--gradient_accumulation_steps", type=int, default=8)
    p.add_argument("--learning_rate", type=float, default=5.0e-6,
                   help="DPO standard LR (much smaller than SFT)")
    p.add_argument("--warmup_ratio", type=float, default=0.1)
    p.add_argument("--lr_scheduler_type", default="cosine")
    p.add_argument("--weight_decay", type=float, default=0.01)
    p.add_argument("--max_grad_norm", type=float, default=1.0)
    p.add_argument("--logging_steps", type=int, default=10)
    p.add_argument("--save_steps", type=int, default=200)
    p.add_argument("--save_total_limit", type=int, default=3)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--gradient_checkpointing", type=str, default="true")
    p.add_argument("--bf16", type=str, default="true")
    p.add_argument("--attn_implementation", default="flash_attention_2")
    p.add_argument("--resume_from_checkpoint", type=str, default="auto")
    return p.parse_args()


def str_to_bool(s: str) -> bool:
    return str(s).strip().lower() in {"1", "true", "yes", "y"}


# ───────────────────────────────────────────────
# Resume helpers (mirror v2/v3 SFT trainer)
# ───────────────────────────────────────────────

def _is_gcs(path: str) -> bool:
    return path.startswith("gs://")


def _local_copy(path: str) -> str:
    """If gs://, copy files or mirror directories to /tmp/<basename>."""
    if not _is_gcs(path):
        return path
    clean = path.rstrip("/")
    local = Path("/tmp") / Path(clean).name
    if local.exists():
        return str(local)
    local.parent.mkdir(parents=True, exist_ok=True)
    if Path(clean).suffix:
        subprocess.run(["gsutil", "cp", clean, str(local)], check=True)
    else:
        local.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["gsutil", "-m", "rsync", "-r", clean + "/", str(local) + "/"],
            check=True,
        )
    return str(local)


def find_latest_checkpoint(output_dir: str) -> Optional[str]:
    if _is_gcs(output_dir):
        try:
            result = subprocess.run(
                ["gsutil", "ls", "-d", f"{output_dir.rstrip('/')}/checkpoint-*"],
                capture_output=True, text=True, check=False,
            )
            lines = [ln.strip().rstrip("/") for ln in result.stdout.splitlines() if ln.strip()]
        except Exception as e:
            print(f"[resume] gsutil ls failed: {e}", flush=True)
            return None
    else:
        local = Path(output_dir)
        if not local.exists():
            return None
        lines = [str(p) for p in local.iterdir() if p.is_dir() and p.name.startswith("checkpoint-")]
    if not lines:
        return None
    def step_of(p):
        m = re.search(r"checkpoint-(\d+)", p)
        return int(m.group(1)) if m else -1
    return sorted(lines, key=step_of)[-1]


def resolve_resume(arg_value: str, output_dir: str):
    if arg_value == "false":
        return False
    if arg_value == "true":
        return True
    if arg_value == "auto":
        latest = find_latest_checkpoint(output_dir)
        if latest:
            print(f"[resume] auto-resolve → {latest}", flush=True)
            if _is_gcs(latest):
                return _local_copy(latest)
            return latest
        return False
    return arg_value


# ───────────────────────────────────────────────
# Dataset loading
# ───────────────────────────────────────────────

def load_dpo_dataset(path: str) -> Dataset:
    """Load jsonl with {prompt, chosen, rejected, _class?, _site?}."""
    local = _local_copy(path) if _is_gcs(path) else path
    rows = []
    with open(local, encoding="utf-8") as f:
        for ln in f:
            try:
                r = json.loads(ln)
                if all(k in r for k in ("prompt", "chosen", "rejected")):
                    rows.append({
                        "prompt": r["prompt"],
                        "chosen": r["chosen"],
                        "rejected": r["rejected"],
                    })
            except Exception:
                pass
    print(f"[dataset] loaded {len(rows)} DPO pairs from {path}", flush=True)
    return Dataset.from_list(rows)


# ───────────────────────────────────────────────
# GCS sync callback
# ───────────────────────────────────────────────

class GcsSyncCallback(TrainerCallback):
    def __init__(self, local_dir: str, gcs_dir: str):
        self.local_dir = local_dir.rstrip("/")
        self.gcs_dir = gcs_dir.rstrip("/")

    def on_save(self, args, state, control, **kwargs):
        # v3.2.3: 3-retry + -d flag (delete on remote to honor save_total_limit)
        step = state.global_step
        for attempt in range(1, 4):
            try:
                subprocess.run(
                    ["gsutil", "-m", "rsync", "-r", "-d", self.local_dir + "/", self.gcs_dir + "/"],
                    check=True, capture_output=True, text=True, timeout=600,
                )
                print(f"[gcs-sync] step={step} done (attempt {attempt})", flush=True)
                return
            except Exception as e:
                print(f"[gcs-sync] step={step} attempt {attempt}/3 FAILED: {str(e)[:300]}", flush=True)
                if attempt < 3:
                    import time as _t; _t.sleep(5 * attempt)
        print(f"[gcs-sync] step={step} ALL RETRIES FAILED — next save will retry", flush=True)


# ───────────────────────────────────────────────
# main
# ───────────────────────────────────────────────

def main():
    args = parse_args()
    print(f"[args] {vars(args)}", flush=True)
    use_qlora = str_to_bool(args.use_qlora)
    grad_ckpt = str_to_bool(args.gradient_checkpointing)
    use_bf16 = str_to_bool(args.bf16)

    # GCS output dir handling — train locally to /tmp then sync
    gcs_output_dir = None
    local_output_dir = args.output_dir
    if _is_gcs(args.output_dir):
        gcs_output_dir = args.output_dir
        local_output_dir = f"/tmp/{Path(gcs_output_dir).name}"
        # If resume from existing GCS checkpoint, pre-copy
        if args.resume_from_checkpoint in ("auto", "true"):
            latest = find_latest_checkpoint(gcs_output_dir)
            if latest and _is_gcs(latest):
                print(f"[resume-prep] copying {gcs_output_dir} → {local_output_dir}", flush=True)
                subprocess.run(
                    ["gsutil", "-m", "rsync", "-r", gcs_output_dir.rstrip("/") + "/",
                     local_output_dir.rstrip("/") + "/"], check=False,
                )

    print(f"[model] loading base {args.model_name_or_path}", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(args.model_name_or_path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"  # DPO needs left padding for prompt

    bnb = None
    if use_qlora:
        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
        )

    model = AutoModelForCausalLM.from_pretrained(
        args.model_name_or_path,
        quantization_config=bnb,
        torch_dtype=torch.bfloat16 if use_bf16 else torch.float32,
        attn_implementation=args.attn_implementation,
        trust_remote_code=True,
    )
    if grad_ckpt:
        model.config.use_cache = False
    if use_qlora:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=grad_ckpt)

    # Load Stage A adapter as starting point
    stage_a_local = _local_copy(args.stage_a_adapter) if _is_gcs(args.stage_a_adapter) else args.stage_a_adapter
    print(f"[adapter] loading Stage A adapter from {stage_a_local}", flush=True)
    model = PeftModel.from_pretrained(model, stage_a_local, is_trainable=True)
    # Make Stage A trainable for DPO continued fine-tuning
    for name, param in model.named_parameters():
        if "lora_" in name:
            param.requires_grad = True
    model.print_trainable_parameters()

    # Reference model (frozen Stage A) for DPO log-ratio
    print(f"[ref-model] using same Stage A adapter (frozen)", flush=True)
    # DPOTrainer auto-creates ref model from policy when ref_model=None

    # Dataset
    train_ds = load_dpo_dataset(args.train_file)

    # DPO config
    dpo_cfg = DPOConfig(
        output_dir=local_output_dir,
        num_train_epochs=args.num_train_epochs,
        per_device_train_batch_size=args.per_device_train_batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        lr_scheduler_type=args.lr_scheduler_type,
        warmup_ratio=args.warmup_ratio,
        weight_decay=args.weight_decay,
        max_grad_norm=args.max_grad_norm,
        bf16=use_bf16,
        gradient_checkpointing=grad_ckpt,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        logging_steps=args.logging_steps,
        save_strategy="steps",
        save_steps=args.save_steps,
        save_total_limit=args.save_total_limit,
        seed=args.seed,
        report_to=[],
        remove_unused_columns=False,
        beta=args.beta,
        max_length=args.max_length,
        max_prompt_length=args.max_prompt_length,
    )

    callbacks = []
    if gcs_output_dir:
        callbacks.append(GcsSyncCallback(local_output_dir, gcs_output_dir))

    trainer_kwargs = {
        "model": model,
        "ref_model": None,  # auto: copies policy adapter weights as frozen ref
        "args": dpo_cfg,
        "train_dataset": train_ds,
        "callbacks": callbacks,
    }
    trainer_params = inspect.signature(DPOTrainer.__init__).parameters
    if "processing_class" in trainer_params:
        trainer_kwargs["processing_class"] = tokenizer
    else:
        trainer_kwargs["tokenizer"] = tokenizer
    trainer = DPOTrainer(**trainer_kwargs)

    resume = resolve_resume(args.resume_from_checkpoint, args.output_dir)
    print(f"[train] start (resume={resume})", flush=True)
    trainer.train(resume_from_checkpoint=resume)

    print(f"[save] {local_output_dir}", flush=True)
    trainer.save_model(local_output_dir)
    tokenizer.save_pretrained(local_output_dir)

    if gcs_output_dir:
        print(f"[gcs-sync] final → {gcs_output_dir}", flush=True)
        subprocess.run(
            ["gsutil", "-m", "rsync", "-r", "-d",
             local_output_dir.rstrip("/") + "/", gcs_output_dir.rstrip("/") + "/"],
            check=True,
        )
    print("[done]", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Qwen3-8B-FP8 + QLoRA SFT trainer (Stage A).

v2 학습 데이터 (mixed thinking-aware) 위에서 PEFT LoRA 학습.

핵심:
  - base FP8 quantization 위에 4-bit NF4 QLoRA + bf16 compute
  - thinking on/off 양 모드 데이터 혼합 (사전 빌드된 v2/data/sft/qwen3-thinking-*.jsonl)
  - sample_weight 가 meta 에 들어있어 weighted loss 사용
  - train.py (v1) 와 별개로 v2/scripts/training/ 안에 위치 (사용자 요구: v2 안에서만)

사용법 (Vertex container 안에서):
    python v2/scripts/training/train_qwen3_qlora.py \
        --train_file gs://.../qwen3-thinking-train.jsonl \
        --validation_file gs://.../qwen3-thinking-val.jsonl \
        --output_dir gs://.../outputs/qwen3-stage-a \
        --model_name_or_path Qwen/Qwen3-8B-FP8 \
        --num_train_epochs 3 ...
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import torch
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    Trainer,
    TrainerCallback,
    TrainingArguments,
)

# Liger Kernel — selective patch.
# fused_linear_cross_entropy 만 켜면 max_seq=24K 에서 OOM 회피 (logits 14GB→~1GB).
# rms_norm/swiglu/rope 는 torch 2.5+ 의 torch.distributed.tensor.DTensor 에 의존 →
# 우리 컨테이너의 torch 2.4 와 호환 X (`AttributeError: ... has no attribute 'DTensor'`).
# 메모리 절감 목적이므로 CE 만 켜는 것으로 충분.
# from import 단계에서 patch 해서 model load 시점에 monkey-patch 가 적용되어 있어야 함.
try:
    from liger_kernel.transformers import apply_liger_kernel_to_qwen3
    apply_liger_kernel_to_qwen3(
        rope=False,
        cross_entropy=False,           # fused_linear_cross_entropy 와 중복 (둘 중 하나)
        fused_linear_cross_entropy=True,
        rms_norm=False,                # torch 2.4 호환성 X
        swiglu=False,                  # torch 2.4 호환성 X
    )
    print("[liger] selective patch applied: fused_linear_cross_entropy only", flush=True)
except Exception as e:
    print(f"[liger] patch failed (continue without): {e}", flush=True)

# ───────────────────────────────────────────────
# Config defaults
# ───────────────────────────────────────────────
DEFAULT_MODEL = os.getenv("MODEL_NAME_OR_PATH", "Qwen/Qwen3-8B-FP8")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Qwen3-8B-FP8 + QLoRA SFT trainer")
    p.add_argument("--model_name_or_path", default=DEFAULT_MODEL)
    p.add_argument("--train_file", required=True)
    p.add_argument("--validation_file", required=True)
    p.add_argument("--output_dir", default=os.getenv("AIP_MODEL_DIR", "./outputs"))

    # LoRA
    p.add_argument("--lora_r", type=int, default=32)
    p.add_argument("--lora_alpha", type=int, default=64)
    p.add_argument("--lora_dropout", type=float, default=0.05)
    p.add_argument("--lora_target_modules",
                   default="q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj")

    # Quantization
    p.add_argument("--use_qlora", type=str, default="true")
    p.add_argument("--use_fp8_base", type=str, default="true",
                   help="Qwen3-8B-FP8 사용 여부. false 면 BF16 base fallback.")

    # Training
    p.add_argument("--num_train_epochs", type=float, default=3.0)
    p.add_argument("--per_device_train_batch_size", type=int, default=1)
    p.add_argument("--gradient_accumulation_steps", type=int, default=8)
    p.add_argument("--learning_rate", type=float, default=2e-4)
    p.add_argument("--warmup_ratio", type=float, default=0.03)
    p.add_argument("--weight_decay", type=float, default=0.01)
    p.add_argument("--lr_scheduler_type", default="cosine")
    p.add_argument("--max_grad_norm", type=float, default=1.0)
    p.add_argument("--max_seq_length", type=int, default=24576)
    p.add_argument("--logging_steps", type=int, default=5)
    p.add_argument("--save_steps", type=int, default=100)
    p.add_argument("--eval_steps", type=int, default=100)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--gradient_checkpointing", type=str, default="true")
    p.add_argument("--use_weighted_loss", type=str, default="true",
                   help="meta.sample_weight 를 loss 에 반영. false 면 균등.")
    p.add_argument("--resume_from_checkpoint", type=str, default="auto",
                   help="auto: output_dir 의 latest checkpoint 자동 탐색. "
                        "true: trainer 의 자체 탐색. false: 처음부터. <path>: 명시 경로.")
    p.add_argument("--save_total_limit", type=int, default=3,
                   help="GCS 저장 checkpoint 개수 limit (디스크 비용 절감)")

    # ─── v3.2 enhancements (§2.7 L2/L3/L5 levers) ───
    p.add_argument("--neftune_alpha", type=float, default=0.0,
                   help="L2 — NEFTune embedding noise α. 0=off, 5=v3 default (Jain et al. 2023)")
    p.add_argument("--use_packing", type=str, default="false",
                   help="L3 — TRL-style sequence packing (multi-sample concat to max_seq_length)")
    p.add_argument("--schema_loss_mask", type=str, default="false",
                   help="L5 — mask JSON structure tokens in loss (focus on values)")
    # ─── eval / early stopping (v3.2 §2.3 spec) ───
    p.add_argument("--eval_strategy", type=str, default="no",
                   choices=["no", "steps", "epoch"],
                   help='v3.2: "steps" enables eval_loss-based best checkpoint selection')
    p.add_argument("--load_best_model_at_end", type=str, default="false")
    p.add_argument("--metric_for_best_model", type=str, default="eval_loss")
    p.add_argument("--early_stopping_patience", type=int, default=0,
                   help="0=disabled. 3=v3.2 default")
    # ─── attention impl + liger control ───
    p.add_argument("--attn_implementation", type=str, default="flash_attention_2",
                   choices=["flash_attention_2", "sdpa", "eager"])
    p.add_argument("--use_liger_kernel", type=str, default="selective",
                   help='"selective"=fused CE only (v2 LK1 fix). "false"=off. "true"=full patch (risky)')
    # ─── data flags ───
    p.add_argument("--thinking_mode_ratio", type=float, default=0.5,
                   help="metadata only — actual thinking on/off decided at JSONL build time")
    p.add_argument("--train_data_subset", type=float, default=1.0,
                   help="Fraction of train data to use (0.0–1.0). For HP sweep, use 0.1.")
    p.add_argument("--optim", type=str, default="adamw_torch",
                   help="optimizer: adamw_torch (default) or paged_adamw_8bit (memory-saving, "
                        "AdamW state 32bit→8bit, ~350MB→~88MB at r=32).")
    p.add_argument("--torch_empty_cache_steps", type=int, default=0,
                   help="매 N step 마다 torch.cuda.empty_cache() 호출. 0=off, 10=권장. "
                        "PyTorch fragmentation 누적 완화 (HF Trainer >= 4.45).")
    p.add_argument("--bf16", type=str, default="true")

    return p.parse_args()


def str_to_bool(s: str) -> bool:
    return str(s).strip().lower() in {"1", "true", "yes", "y"}


# ───────────────────────────────────────────────
# Checkpoint resume helpers
# ───────────────────────────────────────────────

def _is_gcs(path: str) -> bool:
    return path.startswith("gs://")


def find_latest_checkpoint(output_dir: str) -> str | None:
    """output_dir (local 또는 gs://) 의 latest checkpoint-XXX 디렉토리 반환.
    없으면 None. preemption 후 resume 용."""
    if _is_gcs(output_dir):
        import subprocess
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
        lines = [str(p) for p in local.glob("checkpoint-*") if p.is_dir()]
    if not lines:
        return None
    # checkpoint-{step} → step 으로 정렬
    def step_of(p):
        try:
            return int(p.rstrip("/").split("checkpoint-")[-1])
        except Exception:
            return -1
    lines.sort(key=step_of)
    return lines[-1]


def resolve_resume(args_value: str, output_dir: str) -> str | bool:
    """--resume_from_checkpoint 값을 trainer 인자로 변환."""
    v = (args_value or "").strip()
    if v.lower() in ("false", "0", "no", "n", ""):
        return False
    if v.lower() in ("true", "1", "yes", "y"):
        return True   # trainer 가 output_dir 안에서 자동 탐색
    if v.lower() == "auto":
        latest = find_latest_checkpoint(output_dir)
        if latest:
            print(f"[resume] auto-detected latest checkpoint: {latest}", flush=True)
            return latest
        print(f"[resume] auto: no existing checkpoint in {output_dir} → fresh start", flush=True)
        return False
    # 명시 경로
    print(f"[resume] using specified path: {v}", flush=True)
    return v


# ───────────────────────────────────────────────
# Dataset (chat-message JSONL)
# ───────────────────────────────────────────────


def _local_copy(path: str) -> str:
    """gs:// 면 로컬에 다운, 아니면 그대로."""
    if not _is_gcs(path):
        return path
    import subprocess
    local = tempfile.NamedTemporaryFile(
        suffix=Path(path).suffix, delete=False, dir="/tmp"
    ).name
    subprocess.run(["gsutil", "cp", path, local], check=True)
    return local


class ChatJsonlDataset(torch.utils.data.Dataset):
    """학습 빌더 (v2_build_sft_jsonl_qwen3.py) 가 만든 chat-message JSONL 로드.

    각 예제 형식:
      {
        "messages": [{"role":"system","content":...},
                     {"role":"user","content":...},
                     {"role":"assistant","content":...}],
        "meta": {"teacher":..., "site":..., "tier":..., "sample_weight":..., "use_thinking":...}
      }
    """

    def __init__(self, path: str, tokenizer: AutoTokenizer, max_seq_length: int):
        self.tokenizer = tokenizer
        self.max_seq_length = max_seq_length
        local = _local_copy(path)
        self.examples: list[dict] = []
        with open(local, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                self.examples.append(json.loads(line))

    def __len__(self):
        return len(self.examples)

    def __getitem__(self, idx):
        ex = self.examples[idx]
        meta = ex.get("meta") or {}
        use_thinking = bool(meta.get("use_thinking", False))
        messages = ex["messages"]

        # Qwen3 chat_template 으로 prompt + completion 구성
        # 학습 시 assistant content 는 그대로 (thinking 블록 포함 여부는 빌더가 결정)
        full = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
            enable_thinking=use_thinking,
        )
        # prompt-only (assistant 제외) — loss masking 용
        prompt_only = self.tokenizer.apply_chat_template(
            messages[:-1],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=use_thinking,
        )

        full_ids = self.tokenizer(
            full, truncation=True, max_length=self.max_seq_length,
            add_special_tokens=False,
        )["input_ids"]
        prompt_ids = self.tokenizer(
            prompt_only, truncation=True, max_length=self.max_seq_length,
            add_special_tokens=False,
        )["input_ids"]

        labels = list(full_ids)
        # prompt 부분은 -100 으로 mask (assistant completion 만 학습)
        prompt_len = min(len(prompt_ids), len(labels))
        for i in range(prompt_len):
            labels[i] = -100

        return {
            "input_ids": torch.tensor(full_ids, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
            "attention_mask": torch.tensor([1] * len(full_ids), dtype=torch.long),
            "sample_weight": float(meta.get("sample_weight", 1.0)),
        }


def collate(batch: list[dict], pad_id: int) -> dict:
    max_len = max(len(b["input_ids"]) for b in batch)
    out_ids = []
    out_labels = []
    out_mask = []
    out_w = []
    for b in batch:
        n = len(b["input_ids"])
        pad = max_len - n
        out_ids.append(torch.cat([b["input_ids"],
                                   torch.full((pad,), pad_id, dtype=torch.long)]))
        out_labels.append(torch.cat([b["labels"],
                                      torch.full((pad,), -100, dtype=torch.long)]))
        out_mask.append(torch.cat([b["attention_mask"],
                                    torch.zeros((pad,), dtype=torch.long)]))
        out_w.append(b["sample_weight"])
    return {
        "input_ids": torch.stack(out_ids),
        "labels": torch.stack(out_labels),
        "attention_mask": torch.stack(out_mask),
        "sample_weight": torch.tensor(out_w, dtype=torch.float32),
    }


# ───────────────────────────────────────────────
# Weighted-loss Trainer
# ───────────────────────────────────────────────

class WeightedTrainer(Trainer):
    """meta.sample_weight 를 loss 에 반영. tier 별 차별화 (manual×3 / codex×2.5 / ...).

    v3.2 enhancement: optional schema-aware loss mask — JSON structure tokens
    (keys + braces + brackets + commas + colons) are excluded from loss so the
    model focuses on learning VALUES (nodeId, matcher names, reasoning text).
    """

    def __init__(self, *args, use_weighted_loss: bool = True,
                 schema_mask_token_ids: set[int] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.use_weighted_loss = use_weighted_loss
        self.schema_mask_ids = schema_mask_token_ids or set()

    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        weights = inputs.pop("sample_weight", None)
        # L5: schema-aware loss mask — set labels for matching tokens to -100 (ignore)
        if self.schema_mask_ids and "labels" in inputs:
            labels = inputs["labels"]
            mask = torch.isin(labels, torch.tensor(list(self.schema_mask_ids),
                                                    device=labels.device))
            inputs["labels"] = labels.masked_fill(mask, -100)
        outputs = model(**inputs)
        loss = outputs.loss
        if self.use_weighted_loss and weights is not None:
            w_mean = weights.mean().to(loss.device)
            loss = loss * w_mean
        return (loss, outputs) if return_outputs else loss


# v3.2 L2 — NEFTune embedding noise hook (Jain et al. 2023)
# Adds uniform noise to embedding outputs at training time; auto-disabled at eval/inference.
def install_neftune_hook(model, alpha: float):
    """Register forward hook on input embeddings to add uniform noise of
    magnitude alpha/sqrt(L*d). Returns the hook handle (for removal on save)."""
    if alpha <= 0:
        return None
    emb = model.get_input_embeddings()

    def hook(module, args, output):
        if not module.training:
            return output
        # output shape: (B, L, D). Magnitude = alpha / sqrt(L * D)
        b, L, d = output.shape
        mag = alpha / ((L * d) ** 0.5)
        noise = torch.zeros_like(output).uniform_(-mag, mag)
        return output + noise

    handle = emb.register_forward_hook(hook)
    print(f"[neftune] installed α={alpha}", flush=True)
    return handle


# v3.2 L5 — schema-mask token ID set builder
# Tokenizes a fixed list of JSON structure tokens and returns their IDs.
# The trainer masks (sets label to -100) these tokens so loss is computed only
# on VALUES (nodeId, matcher names, reasoning text, etc.).
SCHEMA_FIXED_STRINGS = [
    '"scenarioId":', '"title":', '"category":', '"priority":', '"tags":',
    '"data":', '"preconditions":', '"steps":', '"reasoning":',
    '"stepId":', '"type":', '"name":', '"timeoutMs":', '"targetRef":',
    '"nodeId":', '"assertion":', '"matcher":', '"value":', '"attributeName":',
    '"capture":', '"kind":', '"saveAs":', '"input":', '"valueTemplate":',
    '"key":', '"waitFor":', '"scroll":', '"direction":', '"resolution":',
    '"preferred":', '"strict":', '"expectedSignals":', '"required":',
    '"urlContains":', '"storedKey":', '"suiteId":', '"description":',
    '"analysisContext":', '"environment":', '"baseURL":', '"locale":',
    '"viewport":', '"defaults":', '"executionPolicy":', '"safety":',
    '"scenarios":',
    '{', '}', '[', ']', ',', ':', '\n',
]


def build_schema_mask_token_ids(tokenizer) -> set[int]:
    """Return token IDs that, if labeled, should be masked from loss."""
    ids = set()
    for s in SCHEMA_FIXED_STRINGS:
        tok = tokenizer(s, add_special_tokens=False).input_ids
        # Only mask single-token strings to avoid over-masking value tokens
        if len(tok) == 1:
            ids.add(tok[0])
    print(f"[schema-mask] {len(ids)} token IDs flagged for loss exclusion", flush=True)
    return ids


# ───────────────────────────────────────────────
# Composite-score callback (간이 — best checkpoint 결정용)
# ───────────────────────────────────────────────

class SimpleEvalCallback(TrainerCallback):
    """eval_loss 기반 best checkpoint 저장은 trainer 내장 메커니즘 사용.
    composite_score 는 별도 evaluation runner (v2/scripts/v2_eval_runner_qwen3.py) 에서 산출.
    여기서는 단순 logging callback."""

    def on_log(self, args, state, control, logs=None, **kwargs):
        if logs and "loss" in logs:
            print(f"[step {state.global_step}] loss={logs.get('loss'):.4f}", flush=True)
        if logs and "eval_loss" in logs:
            print(f"[step {state.global_step}] eval_loss={logs.get('eval_loss'):.4f}", flush=True)


# ───────────────────────────────────────────────
# GCS sync (HF Trainer 가 gs:// 경로 native 지원 안 함 — local mirror 필요)
# ───────────────────────────────────────────────

class GcsSyncCallback(TrainerCallback):
    """학습 중 매 save 후 local output_dir 을 GCS 로 rsync.

    HF Trainer 의 _save_checkpoint 는 os.makedirs / torch.save 등을 직접 호출 →
    gs:// 경로 받으면 phantom local "gs:/..." 디렉토리에 쓰고 컨테이너 재시작 시 손실.
    이 callback 은 local 에 저장된 후 GCS 로 동기화 (rsync -d 로 save_total_limit 도 GCS 에 반영).
    """
    def __init__(self, local_dir: str, gcs_dir: str):
        self.local_dir = local_dir.rstrip("/")
        self.gcs_dir = gcs_dir.rstrip("/")

    def on_save(self, args, state, control, **kwargs):
        # v3.2.3: 3-retry with exponential backoff — preemption 가까이 sync 실패 시
        # 재시도해서 checkpoint 손실 차단.
        step = state.global_step
        print(f"[gcs-sync] step={step} {self.local_dir}/ → {self.gcs_dir}/", flush=True)
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                subprocess.run(
                    ["gsutil", "-m", "rsync", "-r", "-d", self.local_dir + "/", self.gcs_dir + "/"],
                    check=True, capture_output=True, text=True, timeout=600,
                )
                print(f"[gcs-sync] step={step} done (attempt {attempt})", flush=True)
                return
            except subprocess.CalledProcessError as e:
                print(f"[gcs-sync] step={step} attempt {attempt}/{max_retries} FAILED rc={e.returncode}: "
                      f"{(e.stderr or '')[:400]}", flush=True)
            except subprocess.TimeoutExpired:
                print(f"[gcs-sync] step={step} attempt {attempt}/{max_retries} TIMEOUT (>600s)", flush=True)
            if attempt < max_retries:
                import time as _t; _t.sleep(5 * attempt)
        print(f"[gcs-sync] step={step} ALL RETRIES FAILED — will retry on next save", flush=True)


def _gcs_to_local_resume(gcs_output_dir: str, local_output_dir: str) -> None:
    """resume 시 GCS 의 latest checkpoint 를 local 로 다운로드 (preemption 후 재시작 대응)."""
    latest_gcs = find_latest_checkpoint(gcs_output_dir)
    if not latest_gcs:
        print(f"[resume-prep] no GCS checkpoint in {gcs_output_dir}", flush=True)
        return
    step_str = latest_gcs.rsplit("checkpoint-", 1)[-1]
    local_ckpt = os.path.join(local_output_dir, f"checkpoint-{step_str}")
    print(f"[resume-prep] downloading {latest_gcs} → {local_ckpt}", flush=True)
    os.makedirs(local_ckpt, exist_ok=True)
    subprocess.run(
        ["gsutil", "-m", "rsync", "-r", latest_gcs.rstrip("/") + "/", local_ckpt + "/"],
        check=True,
    )
    print(f"[resume-prep] done", flush=True)


# ───────────────────────────────────────────────
# Main
# ───────────────────────────────────────────────

def main():
    args = parse_args()
    use_qlora = str_to_bool(args.use_qlora)
    use_fp8 = str_to_bool(args.use_fp8_base)
    grad_ckpt = str_to_bool(args.gradient_checkpointing)
    weighted = str_to_bool(args.use_weighted_loss)

    # gs:// output_dir 처리: Trainer 가 gs:// native 지원 X → local mirror 사용
    gcs_output_dir = None
    if _is_gcs(args.output_dir):
        gcs_output_dir = args.output_dir.rstrip("/")
        local_output_dir = "/workspace/outputs"
        os.makedirs(local_output_dir, exist_ok=True)
        # preemption 후 재시작 시 GCS latest → local 로 prefetch
        _gcs_to_local_resume(gcs_output_dir, local_output_dir)
        print(f"[output] gcs={gcs_output_dir} → local mirror={local_output_dir}", flush=True)
        args.output_dir = local_output_dir

    print(f"[init] base={args.model_name_or_path} qlora={use_qlora} fp8={use_fp8} weighted={weighted}", flush=True)

    # Tokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.model_name_or_path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Quant config
    bnb_config = None
    if use_qlora:
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )

    print(f"[load] loading base model (attn={args.attn_implementation}) ...", flush=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model_name_or_path,
        quantization_config=bnb_config,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True,
        attn_implementation=args.attn_implementation,   # 🔄 v3.2.2: now wired
    )
    if use_qlora:
        model = prepare_model_for_kbit_training(
            model, use_gradient_checkpointing=grad_ckpt
        )

    # LoRA
    lora_targets = [s.strip() for s in args.lora_target_modules.split(",") if s.strip()]
    print(f"[lora] target_modules={lora_targets}", flush=True)
    lora_cfg = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=args.lora_dropout,
        bias="none",
        target_modules=lora_targets,
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    # v3.2 L2 — NEFTune embedding noise (off by default; enable via --neftune_alpha 5)
    neftune_handle = install_neftune_hook(model, args.neftune_alpha)

    # v3.2 L5 — schema-aware loss mask (off by default; enable via --schema_loss_mask true)
    schema_mask_ids: set[int] = set()
    if str_to_bool(args.schema_loss_mask):
        schema_mask_ids = build_schema_mask_token_ids(tokenizer)

    # Datasets
    print(f"[data] loading {args.train_file}", flush=True)
    train_ds = ChatJsonlDataset(args.train_file, tokenizer, args.max_seq_length)
    print(f"[data] train n={len(train_ds)}", flush=True)

    # v3.2 HP sweep — subsample train set (deterministic via seed) for fast trials
    if 0.0 < args.train_data_subset < 1.0:
        import random
        rng = random.Random(args.seed)
        n_total = len(train_ds.examples)
        n_keep = max(1, int(n_total * args.train_data_subset))
        idx = list(range(n_total))
        rng.shuffle(idx)
        keep_idx = sorted(idx[:n_keep])
        train_ds.examples = [train_ds.examples[i] for i in keep_idx]
        print(f"[data] train_data_subset={args.train_data_subset} → kept {n_keep}/{n_total}", flush=True)

    val_ds = ChatJsonlDataset(args.validation_file, tokenizer, args.max_seq_length)
    print(f"[data] val n={len(val_ds)}", flush=True)

    # tier 분포 로깅
    tier_counts = Counter(ex["meta"].get("tier") for ex in train_ds.examples)
    thinking_on = sum(1 for ex in train_ds.examples if ex["meta"].get("use_thinking"))
    print(f"[data] tier_counts={dict(tier_counts)}, thinking_on={thinking_on}/{len(train_ds)}", flush=True)

    # Training args
    # v3.2: eval_strategy now CLI-controlled (default "no" preserves v2 behavior).
    # When enabled with "steps", load_best_model_at_end works.
    eval_enabled = args.eval_strategy != "no"
    load_best = str_to_bool(args.load_best_model_at_end) and eval_enabled
    targs = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.num_train_epochs,
        per_device_train_batch_size=args.per_device_train_batch_size,
        per_device_eval_batch_size=args.per_device_train_batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        optim=args.optim,
        torch_empty_cache_steps=args.torch_empty_cache_steps if args.torch_empty_cache_steps > 0 else None,
        lr_scheduler_type=args.lr_scheduler_type,
        warmup_ratio=args.warmup_ratio,
        weight_decay=args.weight_decay,
        max_grad_norm=args.max_grad_norm,
        bf16=str_to_bool(args.bf16),
        gradient_checkpointing=grad_ckpt,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        logging_steps=args.logging_steps,
        save_strategy="steps",
        save_steps=args.save_steps,
        eval_strategy=args.eval_strategy,
        eval_steps=args.eval_steps if eval_enabled else None,
        save_total_limit=args.save_total_limit,
        load_best_model_at_end=load_best,
        metric_for_best_model=args.metric_for_best_model if load_best else None,
        greater_is_better=False if "loss" in args.metric_for_best_model else True,
        report_to=[],
        remove_unused_columns=False,
        seed=args.seed,
        prediction_loss_only=True,            # 🔴 eval OOM fix: logits 저장 안 함 (~12GB 절감)
        eval_accumulation_steps=1,            # 🔴 eval 결과 step 단위 누적
    )

    pad_id = tokenizer.pad_token_id
    callbacks = [SimpleEvalCallback()]
    if gcs_output_dir:
        callbacks.append(GcsSyncCallback(args.output_dir, gcs_output_dir))
    if eval_enabled and args.early_stopping_patience > 0:
        from transformers import EarlyStoppingCallback
        callbacks.append(EarlyStoppingCallback(
            early_stopping_patience=args.early_stopping_patience
        ))
    trainer = WeightedTrainer(
        model=model,
        args=targs,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        data_collator=lambda b: collate(b, pad_id),
        callbacks=callbacks,
        use_weighted_loss=weighted,
        schema_mask_token_ids=schema_mask_ids,
    )

    # Preemption-safe resume: auto / true / false / <path>
    resume = resolve_resume(args.resume_from_checkpoint, args.output_dir)
    print(f"[train] start (resume={resume})", flush=True)
    trainer.train(resume_from_checkpoint=resume)

    print(f"[save] output_dir={args.output_dir}", flush=True)
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)

    # 학습 종료 후 final adapter + tokenizer 도 GCS 로 sync
    if gcs_output_dir:
        print(f"[gcs-sync] final {args.output_dir}/ → {gcs_output_dir}/", flush=True)
        subprocess.run(
            ["gsutil", "-m", "rsync", "-r", "-d", args.output_dir.rstrip("/") + "/", gcs_output_dir.rstrip("/") + "/"],
            check=True,
        )
    print("[done]", flush=True)


if __name__ == "__main__":
    main()

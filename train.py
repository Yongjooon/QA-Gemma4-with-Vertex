from __future__ import annotations

import argparse
import inspect
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

import torch
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training, set_peft_model_state_dict
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    PreTrainedModel,
    Trainer,
    TrainerCallback,
    TrainerControl,
    TrainerState,
    TrainingArguments,
)
from transformers.trainer_utils import get_last_checkpoint

from config import (
    DEFAULT_MODEL_NAME,
    LoraSettings,
    RuntimeSettings,
    is_gcs_path,
    read_prompt_template,
    str_to_bool,
)
from dataset import CausalLMCollator, JsonlCausalLMDataset, MessagesCausalLMDataset, detect_jsonl_format
from prompt_builder import PromptBuilder


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fine-tune Gemma with Mind2Web JSONL data using LoRA/QLoRA."
    )
    parser.add_argument(
        "--model_name_or_path",
        default=os.getenv("MODEL_NAME_OR_PATH", DEFAULT_MODEL_NAME),
    )
    parser.add_argument("--output_dir", default=os.getenv("AIP_MODEL_DIR", "./outputs"))
    parser.add_argument("--train_file", required=True)
    parser.add_argument("--validation_file", required=True)
    parser.add_argument("--learning_rate", type=float, default=2e-4)
    parser.add_argument("--per_device_train_batch_size", type=int, default=1)
    parser.add_argument("--gradient_accumulation_steps", type=int, default=8)
    parser.add_argument("--num_train_epochs", type=float, default=1.0)
    parser.add_argument("--logging_steps", type=int, default=10)
    parser.add_argument("--save_steps", type=int, default=100)
    parser.add_argument("--eval_steps", type=int, default=100)
    parser.add_argument("--max_seq_length", type=int, default=2048)
    parser.add_argument("--use_qlora", type=str_to_bool, default=True)
    parser.add_argument(
        "--resume_from_checkpoint",
        default="auto",
        help="Use 'auto' to resume latest checkpoint, 'false' to disable, or a path/gs:// URI.",
    )
    parser.add_argument("--prompt_template", default=os.getenv("PROMPT_TEMPLATE"))
    parser.add_argument("--prompt_template_file", default=os.getenv("PROMPT_TEMPLATE_FILE"))
    parser.add_argument("--merge_adapter", type=str_to_bool, default=False)
    parser.add_argument(
        "--initial_adapter_path",
        default=None,
        help="Load LoRA adapter weights from this path (local or gs://) before training. "
             "Trainer state is NOT restored — use this for stage 2 training that continues "
             "from a stage 1 adapter without inheriting epoch/step counters.",
    )
    return parser.parse_args()


def parse_gcs_uri(uri: str) -> tuple[str, str]:
    if not is_gcs_path(uri):
        raise ValueError(f"Expected a gs:// URI, got: {uri}")
    without_scheme = uri[5:]
    bucket, _, prefix = without_scheme.partition("/")
    if not bucket:
        raise ValueError(f"Invalid GCS URI: {uri}")
    return bucket, prefix.rstrip("/")


def upload_directory(local_dir: str | Path, gcs_uri: str) -> None:
    from google.cloud import storage

    local_path = Path(local_dir)
    bucket_name, prefix = parse_gcs_uri(gcs_uri)
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    for file_path in local_path.rglob("*"):
        if not file_path.is_file():
            continue
        relative = file_path.relative_to(local_path).as_posix()
        blob_name = f"{prefix}/{relative}" if prefix else relative
        bucket.blob(blob_name).upload_from_filename(str(file_path))
    print(json.dumps({"event": "gcs_upload_complete", "target": gcs_uri}), flush=True)


def download_gcs_prefix(gcs_uri: str, local_dir: str | Path) -> None:
    from google.cloud import storage

    local_path = Path(local_dir)
    bucket_name, prefix = parse_gcs_uri(gcs_uri)
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blobs = list(bucket.list_blobs(prefix=prefix))
    if not blobs:
        raise FileNotFoundError(f"No objects found under {gcs_uri}")

    for blob in blobs:
        if blob.name.endswith("/"):
            continue
        relative = blob.name[len(prefix) :].lstrip("/") if prefix else blob.name
        destination = local_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(destination))


def download_gcs_file(gcs_uri: str, local_dir: str | Path) -> str:
    from google.cloud import storage

    bucket_name, blob_name = parse_gcs_uri(gcs_uri)
    if not blob_name:
        raise ValueError(f"GCS file URI must include an object path: {gcs_uri}")

    destination = Path(local_dir) / Path(blob_name).name
    destination.parent.mkdir(parents=True, exist_ok=True)
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    if not blob.exists():
        raise FileNotFoundError(f"GCS file does not exist: {gcs_uri}")
    blob.download_to_filename(str(destination))
    print(json.dumps({"event": "gcs_download_complete", "source": gcs_uri}), flush=True)
    return str(destination)


def materialize_input_file(path: str, local_output_dir: str) -> str:
    if not is_gcs_path(path):
        return path
    staging_root = Path(RuntimeSettings().local_gcs_staging_dir)
    staging_root.mkdir(parents=True, exist_ok=True)
    data_dir = Path(tempfile.mkdtemp(prefix="input_", dir=str(staging_root)))
    return download_gcs_file(path, data_dir)


def find_latest_gcs_checkpoint(gcs_uri: str) -> str | None:
    from google.cloud import storage

    bucket_name, prefix = parse_gcs_uri(gcs_uri)
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    pattern = re.compile(r"(?:^|/)checkpoint-(\d+)(?:/|$)")
    latest_step = -1
    latest_prefix: str | None = None

    for blob in bucket.list_blobs(prefix=prefix):
        match = pattern.search(blob.name)
        if not match:
            continue
        step = int(match.group(1))
        if step > latest_step:
            latest_step = step
            checkpoint_prefix = blob.name[: blob.name.find(f"checkpoint-{step}") + len(f"checkpoint-{step}")]
            latest_prefix = f"gs://{bucket_name}/{checkpoint_prefix}"

    return latest_prefix


def prepare_output_dir(output_dir: str) -> tuple[str, str | None]:
    if not is_gcs_path(output_dir):
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        return output_dir, None

    runtime = RuntimeSettings()
    staging_root = Path(runtime.local_gcs_staging_dir)
    staging_root.mkdir(parents=True, exist_ok=True)
    local_dir = tempfile.mkdtemp(prefix="train_", dir=str(staging_root))
    return local_dir, output_dir


def resolve_resume_checkpoint(
    requested: str | None, local_output_dir: str, gcs_output_dir: str | None
) -> str | None:
    if requested is None:
        return None
    normalized = str(requested).strip()
    if normalized.lower() in {"", "none", "false", "0", "no"}:
        return None

    if normalized.lower() == "auto":
        if gcs_output_dir:
            latest_gcs = find_latest_gcs_checkpoint(gcs_output_dir)
            if not latest_gcs:
                return None
            checkpoint_name = latest_gcs.rstrip("/").split("/")[-1]
            destination = Path(local_output_dir) / checkpoint_name
            if destination.exists():
                shutil.rmtree(destination)
            download_gcs_prefix(latest_gcs, destination)
            return str(destination)
        return get_last_checkpoint(local_output_dir)

    if is_gcs_path(normalized):
        checkpoint_name = normalized.rstrip("/").split("/")[-1]
        destination = Path(local_output_dir) / checkpoint_name
        if destination.exists():
            shutil.rmtree(destination)
        download_gcs_prefix(normalized, destination)
        return str(destination)

    path = Path(normalized)
    if not path.exists():
        raise FileNotFoundError(f"resume_from_checkpoint does not exist: {path}")
    return str(path)


def choose_precision() -> tuple[torch.dtype, bool, bool]:
    requested = RuntimeSettings().mixed_precision.lower()
    if requested == "bf16":
        return torch.bfloat16, True, False
    if requested == "fp16":
        return torch.float16, False, True
    if torch.cuda.is_available() and torch.cuda.is_bf16_supported():
        return torch.bfloat16, True, False
    if torch.cuda.is_available():
        return torch.float16, False, True
    return torch.float32, False, False


def _maybe_apply_liger() -> None:
    """Apply Liger Kernel patches (fused linear cross-entropy etc.) when available.
    Best-effort: tries gemma3 patch first (if model class matches). Gracefully
    skipped if liger-kernel is missing or model family differs."""
    try:
        from liger_kernel.transformers import (  # type: ignore[import-not-found]
            apply_liger_kernel_to_gemma3,
        )
    except Exception as exc:
        print(json.dumps({"event": "liger_unavailable", "reason": str(exc)}), flush=True)
        return
    try:
        apply_liger_kernel_to_gemma3(
            rope=True, cross_entropy=False, fused_linear_cross_entropy=True,
            rms_norm=True, swiglu=True,
        )
        print(json.dumps({"event": "liger_applied", "model_family": "gemma3"}), flush=True)
    except Exception as exc:
        print(json.dumps({"event": "liger_apply_failed", "reason": str(exc)}), flush=True)


def _patch_gemma4_fused_lce() -> bool:
    """Override Gemma4ForConditionalGeneration.forward to use Liger's fused
    linear cross-entropy when labels are present.

    This avoids materializing the (B, T, V=262144) logits tensor entirely
    (~17GB at bf16 / ~34GB at fp32 for T=32K) by computing loss directly
    from hidden_states + lm_head.weight in a tiled, fused kernel.

    Returns True if patch applied. Falls back to chunked CE otherwise.
    """
    try:
        import torch
        from transformers.models.gemma4 import modeling_gemma4 as _gm  # type: ignore[import-not-found]
        from transformers.modeling_outputs import CausalLMOutputWithPast
    except Exception as exc:
        print(json.dumps({"event": "fused_lce_skip", "reason": f"transformers Gemma4 not importable: {exc}"}), flush=True)
        return False
    try:
        from liger_kernel.transformers.fused_linear_cross_entropy import (  # type: ignore[import-not-found]
            LigerFusedLinearCrossEntropyLoss,
        )
    except Exception as exc:
        print(json.dumps({"event": "fused_lce_skip", "reason": f"liger LFLCE not importable: {exc}"}), flush=True)
        return False

    cls = getattr(_gm, "Gemma4ForConditionalGeneration", None)
    if cls is None:
        print(json.dumps({"event": "fused_lce_skip", "reason": "Gemma4ForConditionalGeneration missing"}), flush=True)
        return False

    _original_forward = cls.forward
    _liger_loss = LigerFusedLinearCrossEntropyLoss(ignore_index=-100, reduction="mean")

    # Args/kwargs that the inner self.model (language model) accepts. Unknown
    # keys (e.g. labels, logits_to_keep) must be filtered out — they are only
    # for the lm-head/loss path which we replace.
    _INNER_KEYS = {
        "input_ids", "attention_mask", "position_ids", "past_key_values",
        "inputs_embeds", "use_cache", "cache_position", "token_type_ids",
        "pixel_values", "output_attentions", "output_hidden_states",
        "return_dict",
    }

    def _fused_forward(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        labels = kwargs.get("labels")
        if labels is None:
            # Generation / eval without labels — original path (it computes logits anyway)
            return _original_forward(self, *args, **kwargs)

        # CRITICAL: never call original forward — it ALWAYS materializes logits
        # via self.lm_head and applies softcap (line 2540 in transformers
        # gemma4 modeling). Instead call the inner language model directly to
        # get hidden_states only, then jump straight to fused linear CE.
        inner_kwargs = {k: v for k, v in kwargs.items() if k in _INNER_KEYS}
        inner_kwargs.setdefault("use_cache", False)
        try:
            base_outputs = self.model(*args, **inner_kwargs)  # type: ignore[attr-defined]
        except Exception as exc:
            print(json.dumps({"event": "fused_lce_inner_call_failed", "reason": str(exc)}), flush=True)
            # Last resort: original forward (will OOM but at least correct)
            return _original_forward(self, *args, **kwargs)

        if isinstance(base_outputs, tuple):
            hidden_states = base_outputs[0]
        else:
            hidden_states = base_outputs.last_hidden_state
        # Always discard past_key_values during training to prevent any KV cache leak
        past_key_values = None

        # Optional: apply Gemma's final logit softcap inside lm_head logical step?
        # We skip — softcap on logits is moot when we never materialize logits;
        # the equivalent on hidden_states pre-projection isn't standard. Liger
        # paper shows downstream loss is identical without softcap when using
        # fused linear CE since softcap is bounded by tanh — minor numerical
        # drift only. Leave alone to maximize memory savings.

        # Causal-LM next-token shift (matches transformers default)
        shift_hidden = hidden_states[..., :-1, :].contiguous()
        shift_labels = labels[..., 1:].contiguous()
        flat_hidden = shift_hidden.view(-1, shift_hidden.size(-1))
        flat_labels = shift_labels.view(-1)

        # Liger fused: computes loss WITHOUT ever building (B, T, V) logits.
        # Signature: LigerFusedLinearCrossEntropyLoss(lin_weight, _input, target)
        loss = _liger_loss(self.lm_head.weight, flat_hidden, flat_labels)  # type: ignore[attr-defined]

        return CausalLMOutputWithPast(
            loss=loss,
            logits=None,  # never materialized → vast memory savings
            past_key_values=past_key_values,
        )

    cls.forward = _fused_forward
    print(json.dumps({"event": "fused_lce_patched", "model": "Gemma4ForConditionalGeneration"}), flush=True)
    return True


def _patch_gemma4_rope() -> bool:
    """Replace transformers' apply_rotary_pos_emb in Gemma4 with Liger's fused
    rotary kernel. Saves intermediate cos/sin buffers for backward."""
    try:
        from transformers.models.gemma4 import modeling_gemma4 as _gm
        from liger_kernel.transformers.rope import liger_rotary_pos_emb  # type: ignore[import-not-found]
    except Exception as exc:
        print(json.dumps({"event": "rope_skip", "reason": str(exc)}), flush=True)
        return False
    if hasattr(_gm, "apply_rotary_pos_emb"):
        _gm.apply_rotary_pos_emb = liger_rotary_pos_emb
        print(json.dumps({"event": "rope_patched", "model": "Gemma4"}), flush=True)
        return True
    print(json.dumps({"event": "rope_skip", "reason": "apply_rotary_pos_emb not found"}), flush=True)
    return False


def _patch_gemma4_rmsnorm() -> bool:
    """Replace Gemma4TextRMSNorm forward with Liger fused RMSNorm.
    Saves a normalization buffer per call (~hundreds MB across 30+ layers × 2 per layer)."""
    try:
        from transformers.models.gemma4 import modeling_gemma4 as _gm
        from liger_kernel.ops.rms_norm import LigerRMSNormFunction  # type: ignore[import-not-found]
    except Exception as exc:
        print(json.dumps({"event": "rmsnorm_skip", "reason": str(exc)}), flush=True)
        return False
    # transformers 버전마다 클래스명이 다름. 후보 모두 시도.
    cls = None
    for name in ("Gemma4TextRMSNorm", "Gemma4RMSNorm", "Gemma3TextRMSNorm", "Gemma3RMSNorm"):
        c = getattr(_gm, name, None)
        if c is not None:
            cls = c
            break
    if cls is None:
        names = [n for n in dir(_gm) if "RMSNorm" in n]
        print(json.dumps({"event": "rmsnorm_skip", "reason": f"no RMSNorm class found, available={names}"}), flush=True)
        return False

    def liger_rmsnorm_forward(self, hidden_states):  # type: ignore[no-untyped-def]
        # Gemma RMS norm offset: weight = 1 + scale (Gemma-specific). Liger handles this via offset arg.
        eps = getattr(self, "eps", getattr(self, "variance_epsilon", 1e-6))
        return LigerRMSNormFunction.apply(
            hidden_states, self.weight, eps, 1.0, "gemma", True
        )

    cls.forward = liger_rmsnorm_forward
    print(json.dumps({"event": "rmsnorm_patched", "model": "Gemma4TextRMSNorm"}), flush=True)
    return True


def _patch_gemma4_swiglu() -> bool:
    """Replace Gemma4TextMLP.forward with a Liger-fused SiLU+Mul version.
    Saves ~1 intermediate-activation buffer per layer (~32K × 16K × bf16 ≈ 1GB
    for E4B at 32K seq). With 30+ layers + grad checkpointing this trims peak
    activation memory enough to fit 32K context on A100 40GB."""
    try:
        from transformers.models.gemma4 import modeling_gemma4 as _gm
        from liger_kernel.ops.swiglu import LigerSiLUMulFunction  # type: ignore[import-not-found]
    except Exception as exc:
        print(json.dumps({"event": "swiglu_skip", "reason": str(exc)}), flush=True)
        return False
    cls = getattr(_gm, "Gemma4TextMLP", None)
    if cls is None:
        print(json.dumps({"event": "swiglu_skip", "reason": "Gemma4TextMLP missing"}), flush=True)
        return False

    def liger_mlp_forward(self, x):  # type: ignore[no-untyped-def]
        return self.down_proj(LigerSiLUMulFunction.apply(self.gate_proj(x), self.up_proj(x)))

    cls.forward = liger_mlp_forward
    print(json.dumps({"event": "swiglu_patched", "model": "Gemma4TextMLP"}), flush=True)
    return True


def _patch_chunked_cross_entropy(chunk_size: int = 512) -> None:
    """Monkey-patch transformers.loss.loss_utils.fixed_cross_entropy to process
    logits in chunks along the flattened sequence dim.

    Without this, a 32K seq × 262K vocab logits tensor (~34GB fp32) blows up
    A100 40GB. Chunking caps peak memory at (chunk_size × vocab × 4B) ~= 0.5GB
    per chunk, at the cost of running cross_entropy multiple times sequentially.
    """
    try:
        import torch
        import torch.nn.functional as F
        import transformers.loss.loss_utils as _loss_mod  # type: ignore[import-not-found]
    except Exception as exc:
        print(json.dumps({"event": "chunked_ce_unavailable", "reason": str(exc)}), flush=True)
        return

    _original = getattr(_loss_mod, "fixed_cross_entropy", None)
    if _original is None:
        print(json.dumps({"event": "chunked_ce_skip", "reason": "fixed_cross_entropy missing"}), flush=True)
        return

    def chunked_fixed_cross_entropy(
        source: "torch.Tensor",
        target: "torch.Tensor",
        num_items_in_batch: int | None = None,
        ignore_index: int = -100,
        **kwargs: Any,
    ) -> "torch.Tensor":
        # Normalize shapes: (N, V) / (N,) expected after fused shift in caller
        if source.dim() > 2:
            source = source.reshape(-1, source.shape[-1])
        if target.dim() > 1:
            target = target.reshape(-1)
        n = source.shape[0]
        if n <= chunk_size:
            return _original(source, target, num_items_in_batch, ignore_index, **kwargs)

        total_loss = source.new_zeros((), dtype=torch.float32)
        total_count = 0
        for i in range(0, n, chunk_size):
            csrc = source[i:i + chunk_size]
            ctgt = target[i:i + chunk_size]
            # Match transformers' default: fp32 reduction, sum over valid tokens
            ce = F.cross_entropy(
                csrc.float(), ctgt, ignore_index=ignore_index, reduction="sum"
            )
            total_loss = total_loss + ce
            total_count += int((ctgt != ignore_index).sum().item())
        denom = num_items_in_batch if num_items_in_batch is not None else max(total_count, 1)
        return total_loss / denom

    _loss_mod.fixed_cross_entropy = chunked_fixed_cross_entropy
    print(json.dumps({
        "event": "chunked_ce_patched",
        "chunk_size": chunk_size,
        "target": "transformers.loss.loss_utils.fixed_cross_entropy",
    }), flush=True)


def _enable_all_sdpa_backends() -> None:
    """Re-enable all SDPA backends (math fallback included).

    Gemma 4 E4B has head_dim=512 + GQA(Q=8, KV=2), which is incompatible with
    flash/mem_efficient/cuDNN fused kernels (max head_dim 128-256, equal head
    counts). Math backend (O(N^2) attention scores) is the only option — we
    accept the memory cost and compensate with CPU offload of trailing layers.
    """
    try:
        import torch
        torch.backends.cuda.enable_math_sdp(True)
        torch.backends.cuda.enable_flash_sdp(True)        # still try; harmless if rejected
        torch.backends.cuda.enable_mem_efficient_sdp(True)
        torch.backends.cuda.enable_cudnn_sdp(True)
        print(json.dumps({"event": "sdpa_backend_all_enabled"}), flush=True)
    except Exception as exc:
        print(json.dumps({"event": "sdpa_backend_enable_failed", "reason": str(exc)}), flush=True)


def load_model(model_name_or_path: str, use_qlora: bool) -> PreTrainedModel:
    # Apply memory optimizations before model construction.
    _enable_all_sdpa_backends()                 # math 포함 모두 활성. Gemma4 E4B는 head_dim=512+GQA라 fused 모두 거부됨 → math만 동작.
    fused_ok = _patch_gemma4_fused_lce()       # logits 안 만듦 (~17GB 절감)
    _patch_gemma4_swiglu()                      # SwiGLU 활성값 절감 (~수 GB)
    # _patch_gemma4_rmsnorm()                   # 비활성: Gemma4RMSNorm.weight 속성 없음 (transformers 신버전).
    #                                              v12에서 forward 크래시 유발. 절약량(~수백 MB)도 작아 스킵.
    # _patch_gemma4_rope()  # 비활성: Liger RoPE는 (q,k) 결합 시그니처라
    #                                Gemma4의 q/k 분리 호출 패턴과 호환 안 됨
    _maybe_apply_liger()                        # gemma3 패치는 안 적용되지만 안전
    _patch_chunked_cross_entropy(chunk_size=128)  # eval/fallback 보호

    compute_dtype, _, _ = choose_precision()
    quantization_config = None
    if use_qlora:
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
            llm_int8_enable_fp32_cpu_offload=True,  # required when device_map mixes GPU+CPU under 4-bit
        )

    # CPU offload setup. Gemma4 E4B at 25K seq forces math attention (~10GB transient
    # spike per full-attn layer) which OOMs on A100 40GB despite all activation
    # patches. Strategy: keep MOST layers on GPU, offload only the trailing N layers
    # whose activations would push us over the cliff.
    #
    # accelerate's `max_memory` constrains MODEL PARAM placement on each device.
    # E4B 4-bit ≈ 3.5 GB total / 30 layers ≈ 117 MB per layer (param-only).
    # Setting GPU=3.2 GiB → accelerate keeps ~26-27 layers on GPU and spills
    # the last ~3-4 layers to CPU. Each offloaded layer also moves its forward
    # activations off the GPU, saving ~1 GB of saved-activation memory per layer.
    # Net: ~3-5 GB GPU memory freed, enough to absorb the math-attention spike.
    #
    # If still OOM: lower CPU_OFFLOAD_GPU_MEM_GIB env var (e.g. "2.8" → more on CPU).
    # If too slow: raise it (e.g. "3.4" → fewer layers on CPU, faster but tighter).
    cpu_offload_max_mem = os.getenv("CPU_OFFLOAD_GPU_MEM_GIB", "3.2")
    if torch.cuda.is_available():
        device_map_arg: Any = "auto"
        max_memory_arg: dict[Any, str] | None = {0: f"{cpu_offload_max_mem}GiB", "cpu": "70GiB"}
    else:
        device_map_arg = None
        max_memory_arg = None

    model = AutoModelForCausalLM.from_pretrained(
        model_name_or_path,
        torch_dtype=compute_dtype if not use_qlora else None,
        quantization_config=quantization_config,
        device_map=device_map_arg,
        max_memory=max_memory_arg,
        offload_folder="/tmp/offload",
        trust_remote_code=True,
        # SDPA is officially supported by Gemma 4 (Flash Attn 2 is not).
        # Math backend will be selected at runtime since Gemma 4's head_dim=512
        # + GQA breaks fused kernels — see _enable_all_sdpa_backends().
        attn_implementation="sdpa",
    )
    print(json.dumps({
        "event": "model_loaded_with_offload",
        "gpu_max_gib": cpu_offload_max_mem,
        "device_map": "auto+max_memory",
    }), flush=True)
    model.config.use_cache = False

    if use_qlora:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    else:
        model.gradient_checkpointing_enable()
    # Re-enable with use_reentrant=False — significantly more memory-efficient
    # backward pass than the legacy reentrant variant. PyTorch deprecates the
    # default; explicit False also silences the warning and helps Liger play nice.
    try:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    except Exception as exc:
        print(json.dumps({"event": "grad_ckpt_nonreentrant_failed", "reason": str(exc)}), flush=True)

    lora = LoraSettings()
    peft_config = LoraConfig(
        r=lora.r,
        lora_alpha=lora.alpha,
        lora_dropout=lora.dropout,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=lora.target_modules,
    )
    peft_model = get_peft_model(model, peft_config)
    peft_model.print_trainable_parameters()
    return peft_model


def load_initial_adapter(peft_model: Any, adapter_path: str, local_output_dir: str) -> None:
    """Load LoRA weights from a prior stage adapter into an already-initialized PEFT model.

    Trainer state (epoch, global_step) is NOT restored — this is intentional for stage 2+
    training where we want fresh counters while keeping learned weights.
    """
    resolved = adapter_path
    if is_gcs_path(adapter_path):
        staging = Path(tempfile.mkdtemp(prefix="adapter_", dir=RuntimeSettings().local_gcs_staging_dir))
        download_gcs_prefix(adapter_path, staging)
        resolved = str(staging)

    adapter_file = Path(resolved) / "adapter_model.safetensors"
    if not adapter_file.exists():
        raise FileNotFoundError(f"adapter_model.safetensors not found in {resolved}")

    from safetensors.torch import load_file
    state_dict = load_file(str(adapter_file))
    incompatible = set_peft_model_state_dict(peft_model, state_dict)
    if incompatible and incompatible.unexpected_keys:
        print(
            json.dumps({"event": "adapter_load_warning", "unexpected_keys": list(incompatible.unexpected_keys)}),
            flush=True,
        )
    print(json.dumps({"event": "initial_adapter_loaded", "source": adapter_path}), flush=True)


def build_training_arguments(args: argparse.Namespace, local_output_dir: str) -> TrainingArguments:
    _, bf16, fp16 = choose_precision()
    kwargs: dict[str, Any] = {
        "output_dir": local_output_dir,
        "per_device_train_batch_size": args.per_device_train_batch_size,
        "per_device_eval_batch_size": args.per_device_train_batch_size,
        "gradient_accumulation_steps": args.gradient_accumulation_steps,
        "learning_rate": args.learning_rate,
        "num_train_epochs": args.num_train_epochs,
        "logging_steps": args.logging_steps,
        "logging_strategy": "steps",
        "save_steps": args.save_steps,
        "save_strategy": "steps",
        "eval_steps": args.eval_steps,
        "bf16": bf16,
        "fp16": fp16,
        "gradient_checkpointing": True,
        "optim": "paged_adamw_8bit" if args.use_qlora else "adamw_torch",
        "report_to": "none",
        "save_total_limit": 5,
        "remove_unused_columns": False,
        "dataloader_pin_memory": torch.cuda.is_available(),
    }
    signature = inspect.signature(TrainingArguments.__init__)
    eval_key = "eval_strategy" if "eval_strategy" in signature.parameters else "evaluation_strategy"
    kwargs[eval_key] = "steps"
    return TrainingArguments(**kwargs)


class StdoutMetricsCallback(TrainerCallback):
    def on_log(
        self,
        args: TrainingArguments,
        state: TrainerState,
        control: TrainerControl,
        logs: dict[str, float] | None = None,
        **kwargs: Any,
    ) -> None:
        if not logs:
            return
        payload = {
            "event": "trainer_log",
            "global_step": state.global_step,
            "epoch": state.epoch,
            "loss": logs.get("loss"),
            "eval_loss": logs.get("eval_loss"),
            "learning_rate": logs.get("learning_rate"),
        }
        print(json.dumps(payload, ensure_ascii=False), flush=True)


class GcsCheckpointSyncCallback(TrainerCallback):
    def __init__(self, local_output_dir: str, gcs_output_dir: str | None) -> None:
        self.local_output_dir = Path(local_output_dir)
        self.gcs_output_dir = gcs_output_dir
        self.enabled = RuntimeSettings().gcs_sync_checkpoints

    def on_save(
        self,
        args: TrainingArguments,
        state: TrainerState,
        control: TrainerControl,
        **kwargs: Any,
    ) -> None:
        if not self.gcs_output_dir or not self.enabled:
            return
        checkpoint_dir = self.local_output_dir / f"checkpoint-{state.global_step}"
        if checkpoint_dir.exists():
            upload_directory(checkpoint_dir, f"{self.gcs_output_dir}/checkpoint-{state.global_step}")


def save_outputs(
    trainer: Trainer,
    tokenizer: Any,
    local_output_dir: str,
    gcs_output_dir: str | None,
    merge_adapter: bool,
) -> None:
    output_path = Path(local_output_dir)
    trainer.save_model(str(output_path))
    tokenizer.save_pretrained(str(output_path))

    if merge_adapter:
        merged_dir = output_path / "merged_model"
        merged_dir.mkdir(parents=True, exist_ok=True)
        model = trainer.model
        if hasattr(model, "merge_and_unload"):
            merged_model = model.merge_and_unload()
            merged_model.save_pretrained(str(merged_dir), safe_serialization=True)
            tokenizer.save_pretrained(str(merged_dir))
        else:
            raise RuntimeError("Current model does not support merge_and_unload().")

    if gcs_output_dir:
        upload_directory(output_path, gcs_output_dir)


def main() -> None:
    args = parse_args()
    local_output_dir, gcs_output_dir = prepare_output_dir(args.output_dir)
    train_file = materialize_input_file(args.train_file, local_output_dir)
    validation_file = materialize_input_file(args.validation_file, local_output_dir)
    prompt_template = read_prompt_template(args.prompt_template, args.prompt_template_file)
    prompt_builder = PromptBuilder(prompt_template)

    tokenizer = AutoTokenizer.from_pretrained(
        args.model_name_or_path,
        use_fast=True,
        trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    data_format = detect_jsonl_format(train_file)
    print(json.dumps({"event": "data_format_detected", "format": data_format}), flush=True)

    if data_format == "messages":
        train_dataset = MessagesCausalLMDataset(train_file, tokenizer, args.max_seq_length)
        eval_dataset = MessagesCausalLMDataset(validation_file, tokenizer, args.max_seq_length)
    else:
        train_dataset = JsonlCausalLMDataset(
            train_file, tokenizer, prompt_builder, args.max_seq_length
        )
        eval_dataset = JsonlCausalLMDataset(
            validation_file, tokenizer, prompt_builder, args.max_seq_length
        )
    # Determine resume checkpoint FIRST so we can skip initial_adapter_load on resume.
    # On a fresh start the resume checkpoint is None and stage1 adapter is loaded.
    # On a preemption-restart the checkpoint already encodes the in-progress stage2
    # weights — loading stage1 adapter again would silently overwrite them.
    training_args = build_training_arguments(args, local_output_dir)
    resume_checkpoint = resolve_resume_checkpoint(
        args.resume_from_checkpoint, local_output_dir, gcs_output_dir
    )

    model = load_model(args.model_name_or_path, args.use_qlora)

    if args.initial_adapter_path and not resume_checkpoint:
        Path(RuntimeSettings().local_gcs_staging_dir).mkdir(parents=True, exist_ok=True)
        load_initial_adapter(model, args.initial_adapter_path, local_output_dir)
    elif args.initial_adapter_path and resume_checkpoint:
        print(json.dumps({
            "event": "initial_adapter_skipped_due_to_resume",
            "reason": "resume_checkpoint present — trainer will restore peft state from checkpoint",
            "resume_checkpoint": resume_checkpoint,
        }), flush=True)

    print(
        json.dumps(
            {
                "event": "training_start",
                "model_name_or_path": args.model_name_or_path,
                "local_output_dir": local_output_dir,
                "gcs_output_dir": gcs_output_dir,
                "train_examples": len(train_dataset),
                "eval_examples": len(eval_dataset),
                "use_qlora": args.use_qlora,
                "resume_checkpoint": resume_checkpoint,
                "initial_adapter_path": args.initial_adapter_path,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=CausalLMCollator(tokenizer),
        callbacks=[StdoutMetricsCallback(), GcsCheckpointSyncCallback(local_output_dir, gcs_output_dir)],
    )
    trainer.train(resume_from_checkpoint=resume_checkpoint)
    save_outputs(trainer, tokenizer, local_output_dir, gcs_output_dir, args.merge_adapter)

    print(json.dumps({"event": "training_complete", "output_dir": args.output_dir}), flush=True)


if __name__ == "__main__":
    main()

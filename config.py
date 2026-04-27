from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


DEFAULT_MODEL_NAME = os.getenv("MODEL_NAME_OR_PATH", "google/gemma-4-E4B-it")
DEFAULT_PROMPT_TEMPLATE = """You are learning to generate structured text for web action sequences.

Task:
{instruction}

Generate the next structured web action sequence:
"""


_DEFAULT_LORA_TARGET_REGEX = (
    r"^model\.language_model\.layers\.\d+\."
    r"(self_attn\.(q|k|v|o)_proj|mlp\.(gate|up|down)_proj)$"
)


@dataclass(frozen=True)
class LoraSettings:
    r: int = int(os.getenv("LORA_R", "16"))
    alpha: int = int(os.getenv("LORA_ALPHA", "32"))
    dropout: float = float(os.getenv("LORA_DROPOUT", "0.05"))
    # Default restricts LoRA to the language_model attention/MLP linears only.
    # "all-linear" used to attach LoRA to vision_tower / audio_tower modules of
    # the Gemma 3n / 4 multimodal stack, which forced the full multimodal model
    # onto the GPU at inference and exceeded 8GB VRAM (laptop crashed twice).
    # The regex below skips those towers so vision/audio can stay on CPU.
    target_modules: str = os.getenv("LORA_TARGET_MODULES", _DEFAULT_LORA_TARGET_REGEX)


@dataclass(frozen=True)
class RuntimeSettings:
    prompt_template: str = DEFAULT_PROMPT_TEMPLATE
    prompt_template_file: str | None = os.getenv("PROMPT_TEMPLATE_FILE")
    mixed_precision: str = os.getenv("MIXED_PRECISION", "auto")
    local_gcs_staging_dir: str = os.getenv(
        "LOCAL_GCS_STAGING_DIR", "/tmp/vertex_gemma4_training"
    )
    gcs_sync_checkpoints: bool = os.getenv("GCS_SYNC_CHECKPOINTS", "true").lower() in {
        "1",
        "true",
        "yes",
    }


def read_prompt_template(
    template: str | None = None, template_file: str | None = None
) -> str:
    if template_file:
        path = Path(template_file)
        if not path.exists():
            raise FileNotFoundError(f"Prompt template file does not exist: {path}")
        return path.read_text(encoding="utf-8")
    if template:
        return template
    env_template = os.getenv("PROMPT_TEMPLATE")
    if env_template:
        return env_template
    return DEFAULT_PROMPT_TEMPLATE


def str_to_bool(value: str | bool | None) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    normalized = value.strip().lower()
    if normalized in {"1", "true", "t", "yes", "y"}:
        return True
    if normalized in {"0", "false", "f", "no", "n"}:
        return False
    raise ValueError(f"Expected boolean value, got: {value}")


def is_gcs_path(path: str) -> bool:
    return path.startswith("gs://")

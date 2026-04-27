from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
from torch.utils.data import Dataset
from transformers import PreTrainedTokenizerBase

from prompt_builder import PromptBuilder, PromptExample


def detect_jsonl_format(path: str | Path) -> str:
    """Return 'messages' if file uses HF messages format, else 'text'."""
    with Path(path).open("r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                record = json.loads(stripped)
                return "messages" if "messages" in record else "text"
    return "text"


class MessagesCausalLMDataset(Dataset):
    """Dataset for HuggingFace messages format: [{"role": ..., "content": ...}].

    Uses tokenizer.apply_chat_template so Gemma-it gets proper turn markers.
    Only the assistant turn is trained on (user prefix is masked with -100).
    """

    def __init__(
        self,
        path: str | Path,
        tokenizer: PreTrainedTokenizerBase,
        max_seq_length: int,
        drop_overlong: bool = True,
    ) -> None:
        self.tokenizer = tokenizer
        self.max_seq_length = max_seq_length
        self.examples: list[list[dict[str, str]]] = []
        path = Path(path)
        raw: list[list[dict[str, str]]] = []
        with path.open("r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    record = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON at {path}:{i}") from exc
                if "messages" not in record:
                    raise ValueError(f"Expected 'messages' key at {path}:{i}")
                raw.append(record["messages"])
        if not raw:
            raise ValueError(f"No examples found in {path}")

        # Pre-tokenize once to filter examples whose ASSISTANT span would be
        # truncated. Right-side truncation in __getitem__ would silently drop
        # the assistant content, leaving the model trained on a -100-only
        # target (no learning signal). Better to drop loudly here.
        dropped = 0
        max_observed = 0
        for messages in raw:
            full_text = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=False
            )
            n = len(tokenizer(full_text, add_special_tokens=False)["input_ids"])
            max_observed = max(max_observed, n)
            if drop_overlong and n > max_seq_length:
                dropped += 1
                continue
            self.examples.append(messages)
        if not self.examples:
            raise ValueError(
                f"All examples in {path} exceed max_seq_length={max_seq_length} "
                f"(longest observed={max_observed}). Increase --max_seq_length."
            )
        if dropped:
            print(
                json.dumps({
                    "event": "messages_dataset_dropped_overlong",
                    "path": str(path),
                    "dropped": dropped,
                    "kept": len(self.examples),
                    "max_seq_length": max_seq_length,
                    "max_observed_tokens": max_observed,
                }),
                flush=True,
            )
        else:
            print(
                json.dumps({
                    "event": "messages_dataset_loaded",
                    "path": str(path),
                    "kept": len(self.examples),
                    "max_seq_length": max_seq_length,
                    "max_observed_tokens": max_observed,
                }),
                flush=True,
            )

    def __len__(self) -> int:
        return len(self.examples)

    def __getitem__(self, index: int) -> dict[str, list[int]]:
        messages = self.examples[index]

        full_text: str = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
        )
        prefix_messages = [m for m in messages if m["role"] != "assistant"]
        prefix_text: str = self.tokenizer.apply_chat_template(
            prefix_messages,
            tokenize=False,
            add_generation_prompt=True,
        )

        full_enc = self.tokenizer(
            full_text,
            add_special_tokens=False,
            truncation=True,
            max_length=self.max_seq_length,
        )
        prefix_ids: list[int] = self.tokenizer(
            prefix_text,
            add_special_tokens=False,
            truncation=True,
            max_length=self.max_seq_length,
        )["input_ids"]

        input_ids: list[int] = full_enc["input_ids"]
        attention_mask: list[int] = full_enc["attention_mask"]
        labels = list(input_ids)
        prefix_len = min(len(prefix_ids), len(labels))
        labels[:prefix_len] = [-100] * prefix_len

        if all(label == -100 for label in labels) and labels:
            labels[-1] = input_ids[-1]

        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": labels,
        }


def load_jsonl(path: str | Path, prompt_builder: PromptBuilder) -> list[PromptExample]:
    jsonl_path = Path(path)
    if not jsonl_path.exists():
        raise FileNotFoundError(f"JSONL file does not exist: {jsonl_path}")

    examples: list[PromptExample] = []
    with jsonl_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {jsonl_path}:{line_number}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"Expected object at {jsonl_path}:{line_number}")
            try:
                examples.append(prompt_builder.normalize_record(record))
            except ValueError as exc:
                raise ValueError(f"{jsonl_path}:{line_number}: {exc}") from exc

    if not examples:
        raise ValueError(f"No usable examples found in {jsonl_path}")
    return examples


class JsonlCausalLMDataset(Dataset[dict[str, list[int]]]):
    def __init__(
        self,
        path: str | Path,
        tokenizer: PreTrainedTokenizerBase,
        prompt_builder: PromptBuilder,
        max_seq_length: int,
    ) -> None:
        self.examples = load_jsonl(path, prompt_builder)
        self.tokenizer = tokenizer
        self.prompt_builder = prompt_builder
        self.max_seq_length = max_seq_length
        self.eos_token = tokenizer.eos_token or ""

    def __len__(self) -> int:
        return len(self.examples)

    def __getitem__(self, index: int) -> dict[str, list[int]]:
        example = self.examples[index]
        prompt = self.prompt_builder.build_prompt(example.instruction)
        full_text = self.prompt_builder.build_training_text(example, self.eos_token)

        prompt_ids = self.tokenizer(
            prompt,
            add_special_tokens=True,
            truncation=True,
            max_length=self.max_seq_length,
        )["input_ids"]
        encoded = self.tokenizer(
            full_text,
            add_special_tokens=True,
            truncation=True,
            max_length=self.max_seq_length,
        )

        input_ids = encoded["input_ids"]
        attention_mask = encoded["attention_mask"]
        labels = list(input_ids)
        prompt_len = min(len(prompt_ids), len(labels))
        labels[:prompt_len] = [-100] * prompt_len

        if all(label == -100 for label in labels) and labels:
            labels[-1] = input_ids[-1]

        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": labels,
        }


@dataclass
class CausalLMCollator:
    tokenizer: PreTrainedTokenizerBase
    pad_to_multiple_of: int | None = 8

    def __call__(self, features: list[dict[str, list[int]]]) -> dict[str, torch.Tensor]:
        max_len = max(len(feature["input_ids"]) for feature in features)
        if self.pad_to_multiple_of:
            remainder = max_len % self.pad_to_multiple_of
            if remainder:
                max_len += self.pad_to_multiple_of - remainder

        pad_token_id = self.tokenizer.pad_token_id
        if pad_token_id is None:
            raise ValueError("Tokenizer must have a pad_token_id.")

        batch: dict[str, list[list[int]]] = {
            "input_ids": [],
            "attention_mask": [],
            "labels": [],
        }
        for feature in features:
            pad_len = max_len - len(feature["input_ids"])
            batch["input_ids"].append(feature["input_ids"] + [pad_token_id] * pad_len)
            batch["attention_mask"].append(feature["attention_mask"] + [0] * pad_len)
            batch["labels"].append(feature["labels"] + [-100] * pad_len)

        return {key: torch.tensor(value, dtype=torch.long) for key, value in batch.items()}

#!/usr/bin/env python3
"""Qwen3-8B base + Qwen3 Stage A LoRA adapter → merged full model 저장.

사용 (로컬, 또는 Vertex 잡):
  python v2/scripts/training/merge_qwen3_lora.py \
    --base_model Qwen/Qwen3-8B \
    --adapter outputs/qwen3-stage-a-v1-adapter \
    --output outputs/qwen3-stage-a-v1/merged_model

요구사항:
  - 디스크 32GB+ (base 16GB + merged 16GB)
  - RAM 32GB+ (CPU 머지 시) 또는 A100 1장 (GPU 머지 시 빠름)
  - Python 3.10+ + transformers 4.51+ + peft 0.13+ + torch 2.4+ + safetensors 0.4+
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--base_model", default="Qwen/Qwen3-8B")
    p.add_argument("--adapter", required=True, help="LoRA adapter dir (adapter_config.json + adapter_model.safetensors)")
    p.add_argument("--output", required=True, help="merged model 저장 위치")
    p.add_argument("--dtype", choices=["bfloat16", "float16", "float32"], default="bfloat16")
    p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    args = p.parse_args()

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    dtype = {"bfloat16": torch.bfloat16, "float16": torch.float16, "float32": torch.float32}[args.dtype]

    print(f"[merge] loading base: {args.base_model} (dtype={args.dtype}, device={args.device})", flush=True)
    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=dtype,
        device_map=args.device if args.device != "auto" else "auto",
        trust_remote_code=True,
    )

    print(f"[merge] applying LoRA from: {args.adapter}", flush=True)
    peft = PeftModel.from_pretrained(base, args.adapter)

    print("[merge] merge_and_unload() ...", flush=True)
    merged = peft.merge_and_unload()

    print(f"[merge] saving merged model → {out}", flush=True)
    merged.save_pretrained(str(out), safe_serialization=True, max_shard_size="5GB")

    print("[merge] saving tokenizer (from adapter dir if has, else base)", flush=True)
    tok_src = Path(args.adapter)
    if not (tok_src / "tokenizer.json").exists():
        tok_src = args.base_model
    tokenizer = AutoTokenizer.from_pretrained(str(tok_src) if isinstance(tok_src, Path) else tok_src,
                                              trust_remote_code=True)
    tokenizer.save_pretrained(str(out))

    print("[merge] done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

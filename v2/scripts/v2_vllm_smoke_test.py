#!/usr/bin/env python3
"""Phase 2 시작 전 vLLM + Qwen3-8B-FP8 + LoRA 호환성 사전 검증.

목적: 학습 후 "vLLM 에 LoRA attach 가 안 되면 어쩌지" 라는 fundamental risk 를
Phase 2 (학습 데이터 빌드) 시작 전에 차단.

전제 환경:
  - GPU: L40S 48GB 또는 A100 (FP8 가능)
  - vllm >= 0.6.4
  - peft >= 0.13 (더미 LoRA 어댑터 생성용)
  - transformers >= 4.45

검증 시나리오:
  STEP 1: Qwen3-8B-FP8 base 만 vLLM serve → 응답 받기
  STEP 2: 더미 random LoRA 어댑터 생성 (data 학습 없이 weight 만 random init)
  STEP 3: vllm --enable-lora 로 어댑터 attach → 응답 받기
  STEP 4: chat_template_kwargs.enable_thinking=False 동작 확인
  STEP 5: 32K context max_model_len 안에서 한 번 호출 (입력 60K chars)

이 5단계 모두 통과하면 Phase 2 진행 안전.
실패 시 fallback:
  - LoRA attach 실패: base 를 BF16 비양자화로 변경 → vllm serve 재시도
  - chat_template_kwargs 미지원: vllm 버전 업그레이드
  - 32K 컨텍스트 OOM: max_model_len 16K 로 축소 + 학습 데이터 max_seq 도 동일 축소

실행 환경 없으면 dry-run 만:
  python v2/scripts/v2_vllm_smoke_test.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADAPTER_DIR = ROOT / "v2" / "data" / "sft" / "outputs" / "qwen3-smoke-dummy-adapter"

QWEN3_MODEL = "Qwen/Qwen3-8B-FP8"
LORA_NAME = "smoke_lora"

SYSTEM_TEXT = (
    "You are a web QA scenario generator that strictly follows the QA execution contract. "
    "Output ONLY a single valid JSON object — no markdown fences, no extra text."
)

SHORT_PROMPT = (
    "[CONTRACT]\n12 step types: goto, fill, click, expect, capture, scroll, ...\n\n"
    "[POLICY]\n{\"mix\":\"smoke_heavy\",\"priority_focus\":\"P0_only\",\"persona\":\"junior_tester\"}\n\n"
    "[SITE-SUMMARY]\n{\"site\":{\"name\":\"smoke\",\"rootHost\":\"example.com\"}}\n\n"
    "[ANALYSIS-SUMMARY]\n{\"pageBriefs\":[{\"normalizedPath\":\"/\",\"elements\":[]}]}\n\n"
    "[INSTRUCTION]\n위 사이트의 site-summary 와 analysis-summary 를 바탕으로 단 1개의 smoke 시나리오 JSON 만 생성하라."
)


def dryrun_print():
    """실행 환경 없이 검증 단계만 출력."""
    print("=== vLLM + Qwen3-8B-FP8 + LoRA smoke test (DRY RUN) ===\n")
    print("실제 실행에 필요한 환경:")
    print(f"  - GPU         : L40S 48GB (또는 A100 40GB)")
    print(f"  - vllm        : >= 0.6.4 (chat_template_kwargs 지원)")
    print(f"  - transformers: >= 4.45")
    print(f"  - peft        : >= 0.13 (random LoRA init)")
    print(f"  - 모델 다운로드: {QWEN3_MODEL} (~9GB FP8)")
    print()
    print("검증 단계:")
    steps = [
        ("STEP 1", "Qwen3-8B-FP8 base 만 vLLM serve",
         "vllm serve Qwen/Qwen3-8B-FP8 --quantization fp8 --max-model-len 32768 --gpu-memory-utilization 0.92"),
        ("STEP 2", "더미 random LoRA 어댑터 생성 (peft, weight init only)",
         "python v2/scripts/v2_vllm_smoke_test.py --create-dummy-adapter"),
        ("STEP 3", "vllm --enable-lora 로 어댑터 attach",
         "vllm serve Qwen/Qwen3-8B-FP8 --enable-lora "
         "--lora-modules smoke_lora=v2/data/sft/outputs/qwen3-smoke-dummy-adapter ..."),
        ("STEP 4", "chat_template_kwargs.enable_thinking=False 응답 받기",
         "python v2/scripts/v2_vllm_smoke_test.py --call --thinking off"),
        ("STEP 5", "32K context 안에서 60K chars 입력 호출",
         "python v2/scripts/v2_vllm_smoke_test.py --call --large-input"),
    ]
    for tag, desc, cmd in steps:
        print(f"  [{tag}] {desc}")
        print(f"          $ {cmd}\n")
    print("실패 시 fallback 옵션:")
    print("  - LoRA attach 실패          → base BF16 비양자화 (Qwen/Qwen3-8B-Instruct) 로 변경")
    print("  - chat_template_kwargs 미지원 → vllm 0.6.4+ 로 업그레이드")
    print("  - 32K context OOM            → max_model_len 16K 로 축소 + 학습 max_seq 도 동일 축소")


def create_dummy_adapter():
    """학습 없이 random init 된 더미 LoRA 어댑터 생성. vLLM attach 검증용."""
    try:
        from peft import LoraConfig, get_peft_model
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch
    except ImportError as e:
        print(f"[ERROR] required package missing: {e}")
        print("  pip install peft transformers torch")
        return False

    print(f"loading base model {QWEN3_MODEL} (BF16, dummy adapter init only)...")
    # FP8 양자화는 학습 시 안 함. 더미 adapter init 은 BF16 base 위에 생성.
    base = AutoModelForCausalLM.from_pretrained(
        QWEN3_MODEL,
        torch_dtype=torch.bfloat16,
        device_map="cpu",          # GPU 없어도 init 만 가능
        low_cpu_mem_usage=True,
    )
    cfg = LoraConfig(
        r=32, lora_alpha=64, lora_dropout=0.05, bias="none",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
        task_type="CAUSAL_LM",
    )
    peft_model = get_peft_model(base, cfg)
    ADAPTER_DIR.mkdir(parents=True, exist_ok=True)
    peft_model.save_pretrained(ADAPTER_DIR)
    AutoTokenizer.from_pretrained(QWEN3_MODEL).save_pretrained(ADAPTER_DIR)
    print(f"dummy adapter saved → {ADAPTER_DIR}")
    return True


def call_vllm(thinking: bool = False, large_input: bool = False,
              base_url: str = "http://localhost:8000/v1") -> bool:
    """vLLM 서버 호출 + 응답 검증.
    환경: vllm serve 가 별도 터미널에서 동작 중이어야 함.
    """
    try:
        from openai import OpenAI
    except ImportError:
        print("[ERROR] pip install openai")
        return False
    client = OpenAI(base_url=base_url, api_key="dummy")
    user_content = SHORT_PROMPT if not large_input else SHORT_PROMPT + ("\n\n[NOISE]\n" + "x" * 60000)

    t0 = time.time()
    try:
        resp = client.chat.completions.create(
            model=LORA_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_TEXT},
                {"role": "user", "content": user_content},
            ],
            extra_body={
                "chat_template_kwargs": {"enable_thinking": thinking},
            },
            temperature=0.7, top_p=0.8, max_tokens=2000,
        )
        elapsed = time.time() - t0
        out = resp.choices[0].message.content
        print(f"[OK] thinking={thinking}, large_input={large_input}, elapsed={elapsed:.1f}s")
        print(f"  output (first 200): {out[:200]!r}")
        if thinking and "<think>" not in out:
            print("  [WARN] thinking=True 인데 <think> 블록 없음 — chat_template_kwargs 미동작 의심")
        if not thinking and "<think>" in out:
            print("  [WARN] thinking=False 인데 <think> 블록 등장 — chat_template_kwargs 미동작 의심")
        # JSON 단일 객체 파싱 시도
        try:
            json_start = out.find("{")
            if json_start >= 0:
                json.loads(out[json_start:].strip())
                print("  [OK] output 은 valid JSON")
        except Exception:
            print("  [WARN] output JSON parse 실패 — guided_json 또는 더 학습 필요")
        return True
    except Exception as e:
        print(f"[FAIL] vLLM 호출 실패: {e}")
        return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true", help="환경 없이 명령 출력만")
    p.add_argument("--create-dummy-adapter", action="store_true",
                   help="STEP 2: random LoRA 어댑터 생성")
    p.add_argument("--call", action="store_true", help="STEP 3-5: vLLM 호출")
    p.add_argument("--thinking", choices=["on", "off"], default="off")
    p.add_argument("--large-input", action="store_true",
                   help="60K chars 입력으로 32K context 검증")
    p.add_argument("--base-url", default="http://localhost:8000/v1")
    args = p.parse_args()

    if args.dry_run or (not any([args.create_dummy_adapter, args.call])):
        dryrun_print()
        return 0

    if args.create_dummy_adapter:
        ok = create_dummy_adapter()
        return 0 if ok else 1

    if args.call:
        ok = call_vllm(
            thinking=(args.thinking == "on"),
            large_input=args.large_input,
            base_url=args.base_url,
        )
        return 0 if ok else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

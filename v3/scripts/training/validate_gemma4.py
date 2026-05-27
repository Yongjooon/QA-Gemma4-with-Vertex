#!/usr/bin/env python3
"""Track B (Gemma 4 E4B-it) 사전 검증 게이트 (v3 §2.5).

8단계 중 1~5 는 데이터 무관 (즉시 실행 가능), 6~7 은 데이터 의존 (--skip-smoke 로 건너뜀).
8 (실패 시 결정) 은 본 스크립트 외부 — 종합 결과에 따라 사용자가 Track B 폐기 판단.

각 step 의 결과는 pass/fail/skip 으로 기록되며, 한 step 이 실패해도 다음 step 진행
(전체 진단 정보를 한 번에 수집). 모든 결과는 JSON 으로 GCS 로 write.

Vertex Custom Job entrypoint. CUDA 가용 A100 위에서 실행 가정.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class StepResult:
    step: int
    name: str
    status: str = "skip"            # "pass" | "fail" | "skip"
    duration_sec: float = 0.0
    diagnostics: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


def _now() -> float:
    return time.time()


def _log(msg: str) -> None:
    print(f"[validate_gemma4 {time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ─── Step 1 ─────────────────────────────────────────────────────────────
def step_1_load_bf16(model_id: str) -> StepResult:
    """Step 1: base 모델 download + bf16 로드 성공."""
    r = StepResult(1, "bf16 load")
    t0 = _now()
    try:
        import torch
        from transformers import AutoModelForCausalLM

        _log(f"loading {model_id} in bf16 (no quantization)...")
        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            low_cpu_mem_usage=True,
        )
        r.diagnostics["num_params"] = sum(p.numel() for p in model.parameters())
        r.diagnostics["device_map"] = str(getattr(model, "hf_device_map", {}))
        r.diagnostics["dtype"] = str(next(model.parameters()).dtype)
        r.diagnostics["architecture"] = type(model).__name__
        r.status = "pass"
        del model
        torch.cuda.empty_cache()
    except Exception as e:
        r.status = "fail"
        r.error = f"{type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── Step 2 ─────────────────────────────────────────────────────────────
def step_2_qlora_forward(model_id: str, max_new_tokens: int = 4) -> StepResult:
    """Step 2: QLoRA NF4 load + forward 1 step (CUDA OOM 없이)."""
    r = StepResult(2, "QLoRA NF4 forward")
    t0 = _now()
    try:
        import torch
        from transformers import AutoModelForCausalLM, BitsAndBytesConfig

        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        _log(f"loading {model_id} with NF4 quantization...")
        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            quantization_config=bnb,
            device_map="auto",
            attn_implementation="eager",       # step 3 에서 flash_attn 별도 검증
            low_cpu_mem_usage=True,
        )

        # dummy forward (1024 tokens) + tiny generation
        input_ids = torch.randint(0, 32000, (1, 1024), device=model.device)
        with torch.no_grad():
            out = model.generate(
                input_ids,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=0,
            )
        r.diagnostics["input_shape"] = list(input_ids.shape)
        r.diagnostics["output_shape"] = list(out.shape)
        r.diagnostics["peak_mem_gb"] = torch.cuda.max_memory_allocated() / 1e9
        r.diagnostics["reserved_mem_gb"] = torch.cuda.memory_reserved() / 1e9
        r.status = "pass"
        del model
        torch.cuda.empty_cache()
    except Exception as e:
        r.status = "fail"
        r.error = f"{type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── Step 3 ─────────────────────────────────────────────────────────────
def step_3_flash_attn(model_id: str) -> StepResult:
    """Step 3: flash_attention_2 호환 확인 (없으면 sdpa 사용 권고)."""
    r = StepResult(3, "flash_attention_2")
    t0 = _now()
    try:
        import torch
        from transformers import AutoModelForCausalLM, BitsAndBytesConfig

        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        try:
            _log("trying attn_implementation=flash_attention_2...")
            model = AutoModelForCausalLM.from_pretrained(
                model_id,
                quantization_config=bnb,
                device_map="auto",
                attn_implementation="flash_attention_2",
                low_cpu_mem_usage=True,
            )
            input_ids = torch.randint(0, 32000, (1, 1024), device=model.device)
            with torch.no_grad():
                model(input_ids)
            r.diagnostics["recommended_attn"] = "flash_attention_2"
            r.diagnostics["fallback_needed"] = False
            r.status = "pass"
            del model
            torch.cuda.empty_cache()
        except Exception as e_fa:
            _log(f"flash_attention_2 failed: {e_fa}; trying sdpa fallback...")
            torch.cuda.empty_cache()
            model = AutoModelForCausalLM.from_pretrained(
                model_id,
                quantization_config=bnb,
                device_map="auto",
                attn_implementation="sdpa",
                low_cpu_mem_usage=True,
            )
            input_ids = torch.randint(0, 32000, (1, 1024), device=model.device)
            with torch.no_grad():
                model(input_ids)
            r.diagnostics["recommended_attn"] = "sdpa"
            r.diagnostics["fallback_needed"] = True
            r.diagnostics["flash_attn_error"] = f"{type(e_fa).__name__}: {e_fa}"
            r.status = "pass"   # sdpa 라도 작동하면 pass — 본 학습 시 --attn_implementation=sdpa 사용
            del model
            torch.cuda.empty_cache()
    except Exception as e:
        r.status = "fail"
        r.error = f"both flash_attn and sdpa failed: {type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── Step 4 ─────────────────────────────────────────────────────────────
def step_4_tokenizer(model_id: str) -> StepResult:
    """Step 4: tokenizer.padding_side = 'left' + EOS/PAD 토큰 매핑 확인."""
    r = StepResult(4, "tokenizer config")
    t0 = _now()
    try:
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(model_id)
        tok.padding_side = "left"  # SFT/generation 양쪽에 적합

        r.diagnostics["padding_side"] = tok.padding_side
        r.diagnostics["pad_token"] = tok.pad_token
        r.diagnostics["pad_token_id"] = tok.pad_token_id
        r.diagnostics["eos_token"] = tok.eos_token
        r.diagnostics["eos_token_id"] = tok.eos_token_id
        r.diagnostics["bos_token"] = tok.bos_token
        r.diagnostics["bos_token_id"] = tok.bos_token_id
        r.diagnostics["vocab_size"] = tok.vocab_size

        # pad_token 이 None 이면 본 학습 시 명시 설정 필요
        if tok.pad_token is None:
            r.diagnostics["note"] = "pad_token is None — 본 학습 시 tok.pad_token = tok.eos_token 설정 필요"

        # 한국어 토큰화 sanity (Gemma 4 가 한국어 토큰 가지고 있는지)
        sample_ko = "한국어 테스트: 검색창에 노트북을 입력하고 검색 버튼을 클릭하세요."
        toks = tok(sample_ko, add_special_tokens=False).input_ids
        r.diagnostics["korean_sample"] = sample_ko
        r.diagnostics["korean_token_count"] = len(toks)
        r.diagnostics["korean_chars_per_token"] = len(sample_ko) / max(1, len(toks))

        # 한국어가 byte-level fallback 으로 너무 길게 토큰화되면 warning
        if r.diagnostics["korean_chars_per_token"] < 0.8:
            r.diagnostics["warning"] = (
                f"한국어 토큰화 효율 낮음 ({r.diagnostics['korean_chars_per_token']:.2f} chars/token) "
                f"— 학습 시 max_seq_length 증가 또는 한국어 사이트 비중 조정 검토"
            )

        r.status = "pass"
    except Exception as e:
        r.status = "fail"
        r.error = f"{type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── Step 5 ─────────────────────────────────────────────────────────────
def step_5_chat_template(model_id: str) -> StepResult:
    """Step 5: Gemma chat template round-trip (dummy 시나리오 1개)."""
    r = StepResult(5, "chat template round-trip")
    t0 = _now()
    try:
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(model_id)

        # dummy v3 prompt — system + user (compact 입력 mock)
        messages = [
            {
                "role": "user",
                "content": (
                    "다음 사이트의 site-summary 와 analysis-summary 를 바탕으로 QA suite JSON 을 생성하라.\n"
                    "[SITE-SUMMARY]\n"
                    '{"site":{"name":"example","rootHost":"example.com"},"pageGroups":[{"group":"home","count":1}]}\n'
                    "[ANALYSIS-SUMMARY]\n"
                    '{"pageBriefs":[{"p":"p001","u":"/","c":[{"n":12,"p":"primary_cta","t":"검색"}]}]}\n'
                    "출력은 단일 JSON 객체만."
                ),
            }
        ]
        try:
            prompt = tok.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        except Exception as e_template:
            r.status = "fail"
            r.error = f"apply_chat_template failed: {e_template}"
            r.diagnostics["traceback"] = traceback.format_exc()
            r.duration_sec = _now() - t0
            return r

        r.diagnostics["template_output_length"] = len(prompt)
        r.diagnostics["template_output_preview"] = prompt[:500]

        # Gemma chat template signature 확인
        gemma_markers = ["<start_of_turn>", "<end_of_turn>"]
        found_markers = [m for m in gemma_markers if m in prompt]
        r.diagnostics["gemma_markers_found"] = found_markers
        if not found_markers:
            r.diagnostics["warning"] = (
                "Gemma chat template 의 <start_of_turn>/<end_of_turn> 마커 미발견 "
                "— 토크나이저의 chat_template 확인 필요"
            )

        # thinking mode 시도 (Gemma 4 native)
        try:
            prompt_thinking = tok.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=True,
            )
            r.diagnostics["thinking_mode_supported"] = True
            r.diagnostics["thinking_template_length"] = len(prompt_thinking)
            r.diagnostics["thinking_template_preview"] = prompt_thinking[:500]
        except Exception as e_think:
            r.diagnostics["thinking_mode_supported"] = False
            r.diagnostics["thinking_error"] = f"{type(e_think).__name__}: {e_think}"

        # round-trip (encode → decode)
        ids = tok(prompt, add_special_tokens=False).input_ids
        decoded = tok.decode(ids, skip_special_tokens=False)
        r.diagnostics["roundtrip_match"] = decoded == prompt
        r.diagnostics["input_token_count"] = len(ids)

        r.status = "pass"
    except Exception as e:
        r.status = "fail"
        r.error = f"{type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── Step 6 (데이터 의존) ─────────────────────────────────────────────────
def step_6_smoke_train(model_id: str, train_file: str | None, output_dir: str) -> StepResult:
    """Step 6: 50 example smoke 학습 (1 epoch). 데이터 마무리 후 실행."""
    r = StepResult(6, "smoke train")
    t0 = _now()
    if not train_file:
        r.status = "skip"
        r.diagnostics["reason"] = "--train-file 미지정 (--skip-smoke 모드)"
        r.duration_sec = _now() - t0
        return r
    try:
        import torch
        from datasets import load_dataset
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
            Trainer,
            TrainingArguments,
        )

        attn_impl = os.getenv("VALIDATE_ATTN_IMPL", "flash_attention_2")
        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        tok = AutoTokenizer.from_pretrained(model_id)
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        tok.padding_side = "left"

        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            quantization_config=bnb,
            device_map="auto",
            attn_implementation=attn_impl,
            low_cpu_mem_usage=True,
        )
        model = prepare_model_for_kbit_training(model)

        lora_cfg = LoraConfig(
            r=16, lora_alpha=32, lora_dropout=0.1,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                            "gate_proj", "up_proj", "down_proj"],
            task_type="CAUSAL_LM",
        )
        model = get_peft_model(model, lora_cfg)
        model.print_trainable_parameters()

        # 50 example subset
        ds = load_dataset("json", data_files=train_file, split="train").shuffle(seed=42).select(range(50))
        _log(f"smoke train on {len(ds)} examples")

        def tok_fn(ex):
            # 학습 SFT 빌드 스크립트의 messages 키 사용 가정
            messages = ex.get("messages") or [
                {"role": "user", "content": ex.get("prompt", "")},
                {"role": "assistant", "content": ex.get("response", "")},
            ]
            text = tok.apply_chat_template(messages, tokenize=False)
            out = tok(text, truncation=True, max_length=8192, padding=False)
            out["labels"] = out["input_ids"].copy()
            return out

        ds = ds.map(tok_fn, remove_columns=ds.column_names)

        args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=1,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=4,
            learning_rate=1.5e-4,
            bf16=True,
            gradient_checkpointing=True,
            logging_steps=5,
            save_steps=999999,    # 중간 저장 X (smoke)
            save_total_limit=1,
            report_to=[],
            remove_unused_columns=False,
        )
        trainer = Trainer(model=model, args=args, train_dataset=ds, tokenizer=tok)
        train_result = trainer.train()
        r.diagnostics["train_loss"] = train_result.training_loss
        r.diagnostics["steps_completed"] = train_result.global_step
        r.diagnostics["peak_mem_gb"] = torch.cuda.max_memory_allocated() / 1e9

        # adapter 저장
        adapter_dir = Path(output_dir) / "smoke_adapter"
        model.save_pretrained(str(adapter_dir))
        r.diagnostics["adapter_dir"] = str(adapter_dir)
        r.status = "pass"
    except Exception as e:
        r.status = "fail"
        r.error = f"{type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── Step 7 (데이터 의존) ─────────────────────────────────────────────────
def step_7_inference_check(model_id: str, adapter_dir: str | None, eval_prompt_file: str | None) -> StepResult:
    """Step 7: smoke 학습 후 추론 → JSON parse 성공 + 한국어 비율 ≥ 80%."""
    r = StepResult(7, "post-train inference")
    t0 = _now()
    if not adapter_dir or not eval_prompt_file:
        r.status = "skip"
        r.diagnostics["reason"] = "--adapter-dir 또는 --eval-prompt-file 미지정 (smoke 모드)"
        r.duration_sec = _now() - t0
        return r
    try:
        import re

        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        tok = AutoTokenizer.from_pretrained(model_id)
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        tok.padding_side = "left"

        base = AutoModelForCausalLM.from_pretrained(
            model_id, quantization_config=bnb, device_map="auto",
            attn_implementation=os.getenv("VALIDATE_ATTN_IMPL", "flash_attention_2"),
        )
        model = PeftModel.from_pretrained(base, adapter_dir)
        model.eval()

        prompt_text = Path(eval_prompt_file).read_text(encoding="utf-8")
        ids = tok(prompt_text, return_tensors="pt").input_ids.to(model.device)
        with torch.no_grad():
            out = model.generate(
                ids,
                max_new_tokens=8000,
                do_sample=False,
                pad_token_id=tok.pad_token_id,
            )
        gen = tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)
        r.diagnostics["generated_chars"] = len(gen)
        r.diagnostics["preview"] = gen[:1000]

        # JSON parse 시도 (thinking block 제거 후)
        gen_clean = re.sub(r"<\|channel\|>thought.*?<channel\|>", "", gen, flags=re.DOTALL)
        gen_clean = re.sub(r"<think>.*?</think>", "", gen_clean, flags=re.DOTALL)
        json_match = re.search(r"\{.*\}", gen_clean, flags=re.DOTALL)
        if not json_match:
            r.status = "fail"
            r.error = "no JSON object found in output"
            r.diagnostics["clean_preview"] = gen_clean[:1000]
            r.duration_sec = _now() - t0
            return r
        try:
            parsed = json.loads(json_match.group(0))
            r.diagnostics["json_parse"] = "ok"
            r.diagnostics["scenario_count"] = len(parsed.get("scenarios", []))
        except json.JSONDecodeError as je:
            r.status = "fail"
            r.error = f"JSON parse failed: {je}"
            r.diagnostics["clean_preview"] = gen_clean[:2000]
            r.duration_sec = _now() - t0
            return r

        # 한국어 비율 (Hangul 음절 / 전체 문자)
        hangul = sum(1 for c in gen if 0xAC00 <= ord(c) <= 0xD7A3)
        total_alpha = sum(1 for c in gen if c.isalpha())
        ko_ratio = hangul / max(1, total_alpha)
        r.diagnostics["korean_ratio"] = ko_ratio
        r.diagnostics["hangul_chars"] = hangul
        r.diagnostics["total_alpha"] = total_alpha

        if ko_ratio < 0.80:
            r.status = "fail"
            r.error = f"한국어 비율 {ko_ratio:.2%} < 80% 합격선"
        else:
            r.status = "pass"
    except Exception as e:
        r.status = "fail"
        r.error = f"{type(e).__name__}: {e}"
        r.diagnostics["traceback"] = traceback.format_exc()
    r.duration_sec = _now() - t0
    return r


# ─── main ──────────────────────────────────────────────────────────────
def main() -> int:
    p = argparse.ArgumentParser(description="Gemma 4 E4B-it Track B 사전 검증 (v3 §2.5)")
    p.add_argument("--model-id", default="google/gemma-4-E4B-it")
    p.add_argument("--report-out", default="/tmp/gemma4_validate_report.json",
                   help="결과 JSON 저장 경로. gs:// prefix 지원.")
    p.add_argument("--skip-smoke", action="store_true",
                   help="step 6,7 (데이터 의존) 건너뜀. 데이터 마무리 전에 사용.")
    p.add_argument("--train-file", default=None, help="(step 6) 학습 jsonl path (smoke 50 example)")
    p.add_argument("--eval-prompt-file", default=None, help="(step 7) 추론 prompt text 파일")
    p.add_argument("--smoke-output-dir", default="/tmp/smoke_out")
    args = p.parse_args()

    _log(f"start — model={args.model_id} skip_smoke={args.skip_smoke}")
    results: list[StepResult] = []

    # 1~5 데이터 무관
    results.append(step_1_load_bf16(args.model_id))
    results.append(step_2_qlora_forward(args.model_id))
    results.append(step_3_flash_attn(args.model_id))
    results.append(step_4_tokenizer(args.model_id))
    results.append(step_5_chat_template(args.model_id))

    # 6,7 데이터 의존
    if args.skip_smoke:
        results.append(StepResult(6, "smoke train", "skip", 0.0, {"reason": "--skip-smoke"}))
        results.append(StepResult(7, "post-train inference", "skip", 0.0, {"reason": "--skip-smoke"}))
    else:
        r6 = step_6_smoke_train(args.model_id, args.train_file, args.smoke_output_dir)
        results.append(r6)
        adapter_dir = r6.diagnostics.get("adapter_dir") if r6.status == "pass" else None
        results.append(step_7_inference_check(args.model_id, adapter_dir, args.eval_prompt_file))

    # 요약
    pass_count = sum(1 for r in results if r.status == "pass")
    fail_count = sum(1 for r in results if r.status == "fail")
    skip_count = sum(1 for r in results if r.status == "skip")

    # 데이터 무관 게이트 (1~5) 만 fail 시점부터 Track B 폐기 권고
    data_independent_pass = all(r.status == "pass" for r in results if r.step <= 5)

    report = {
        "model_id": args.model_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "skip_smoke": args.skip_smoke,
        "summary": {
            "total": len(results),
            "pass": pass_count,
            "fail": fail_count,
            "skip": skip_count,
            "data_independent_pass": data_independent_pass,
        },
        "decision": (
            "PROCEED_DATA_INDEPENDENT" if data_independent_pass and args.skip_smoke
            else "PROCEED" if all(r.status == "pass" for r in results if r.status != "skip")
            else "ABORT_TRACK_B"
        ),
        "steps": [asdict(r) for r in results],
    }

    _log("=" * 70)
    _log(f"SUMMARY  pass={pass_count} fail={fail_count} skip={skip_count}")
    _log(f"DECISION {report['decision']}")
    _log("=" * 70)
    for r in results:
        _log(f"  step {r.step} [{r.status}] {r.name}  ({r.duration_sec:.1f}s)"
             + (f"  error: {r.error}" if r.error else ""))

    # report write
    out = args.report_out
    if out.startswith("gs://"):
        import subprocess
        local_tmp = "/tmp/_report.json"
        Path(local_tmp).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        subprocess.run(["gsutil", "cp", local_tmp, out], check=True)
        _log(f"report uploaded → {out}")
    else:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        _log(f"report saved → {out}")

    return 0 if report["decision"] != "ABORT_TRACK_B" else 1


if __name__ == "__main__":
    sys.exit(main())

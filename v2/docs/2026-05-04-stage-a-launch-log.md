# Stage A SFT launch — incident & fix log (2026-05-04)

> **목표**: Qwen3 + QLoRA + thinking-aware Stage A SFT 를 Vertex Custom Job (A100 40GB FLEX_START) 위에서
> 자동 학습 → 검증까지 무인 진행. preemption 시 자동 재시도.
> **데이터**: train 2,219 / val 332 / test 444 examples (`v2/data/sft/qwen3-thinking-{train,val,test}.jsonl`).
> **선행 문서**: [v3-qwen3-finetuning-plan.md](v3-qwen3-finetuning-plan.md) §7 (학습 spec), §13 (incident 표 형식).
> 이 문서는 같은 incident 들을 **시간순 + 의사결정 사유** 형태로 풀어 적은 운영 로그.

---

## 0. 결과 요약

| 단계 | 결과 |
|---|---|
| SFT JSONL → GCS 업로드 | ✅ 160.9 MiB / 4 files |
| 컨테이너 빌드 | **7 회**. B1·B2 → R1 → R2 → R3·R4 누적 → LK1 → eval-disable → R5 (GCS sync) |
| Vertex 학습 launch | 6 회 attempt 사이클. 본질적 호환성 fix (R3·R4·LK1·R5) 누적 적용 |
| 학습 완료 | 진행 중 (R5 fix 후 마지막 attempt 가 정상 step 5 통과, step 25 sync 검증 대기) |

**누적 발견된 본질적 호환성 이슈 6가지**:
1. ❌ `Qwen3-8B-FP8` + QLoRA NF4 (R3) — base 정정
2. ❌ `max_seq=24K` 학습 logits OOM (R4) — Liger fused CE
3. ❌ Liger v0.5+ × torch 2.4 (LK1) — selective patch (CE 만)
4. ❌ Liger CE 가 eval mode 에서 비활성 → eval logits OOM — eval 비활성화
5. ❌ `save_steps=100` 에서 step 100 도달 직전 죽음 → 1h 50min 손실 — save_steps 25 로 단축
6. ❌ HF Trainer 의 `_save_checkpoint` 가 gs:// native 미지원 → checkpoint silently 손실 (R5) — local mirror + GcsSyncCallback

3-층 preemption 복구 체계 (`restartJobOnWorkerRestart` + `--resume_from_checkpoint=auto` + auto-requeue wrapper) 는 **본질적 호환성 에러 (R3, R4, LK1, R5) 에서는 의미 없음** — 같은 컨테이너 이미지로 재시작하면 같은 곳에서 다시 죽음. wrapper 무한 retry 가 비용 손실 → 수동 kill 후 fix 반복. (개선 TODO O2)

---

## 1. 시간순 incident

### 1.1 빌드 단계

#### B1 — `flash-attn==2.6.3` 빌드 실패
**증상**:
```
ModuleNotFoundError: No module named 'torch'
  File "<string>", line 21, in <module>
ERROR: Failed to build 'flash-attn' when getting requirements to build wheel
```

**원인**: flash-attn 의 `setup.py` 가 build 시점에 `import torch` 함. PEP 517 isolated build env 에는 torch 가 없음.

**Fix**: requirements.txt 에서 flash-attn 제거 → Dockerfile 의 별도 RUN 단계에서 prebuilt wheel 직접 설치:
```dockerfile
RUN pip install \
  https://github.com/Dao-AILab/flash-attention/releases/download/v2.6.3/\
flash_attn-2.6.3+cu123torch2.4cxx11abiFALSE-cp310-cp310-linux_x86_64.whl
```

#### B2 — major version drift
**증상**: `pip install` 이 `transformers 5.7`, `huggingface-hub 1.13`, `trl 1.3`, `datasets 4.8`, `peft 0.19`, `safetensors 0.7` 같은 major bump 끌어옴.

**원인**: requirements.txt 의 `>=` 만 있고 upper bound 없음. peft 0.13 가정으로 작성된 학습 코드가 0.19 에서 깨질 위험. transformers 5.x 는 cached_download 등 API 가 통째로 빠짐.

**Fix**: 모든 의존성에 upper bound:
```text
transformers>=4.51,<5
peft>=0.13,<0.20
trl>=0.11,<1.0
bitsandbytes>=0.43,<0.50
accelerate>=1.0,<2.0
datasets>=2.20,<3.0
safetensors>=0.4.5,<0.6
huggingface-hub>=0.25,<1.0
```

---

### 1.2 런타임 단계 (컨테이너 안 학습 스크립트)

#### R1 — `hf_transfer` 누락 (31s 만에 exit 1)
**증상** (Cloud Logging):
```
[init] base=Qwen/Qwen3-8B-FP8 qlora=True fp8=True weighted=True
Traceback (most recent call last):
  File "huggingface_hub/file_download.py", line 399, in http_get
    import hf_transfer
ModuleNotFoundError: No module named 'hf_transfer'
ValueError: Fast download using 'hf_transfer' is enabled (HF_HUB_ENABLE_HF_TRANSFER=1)
but 'hf_transfer' package is not available.
```

**원인**: Dockerfile 의 `ENV HF_HUB_ENABLE_HF_TRANSFER=1` 와 `hf_transfer` 패키지 미설치 mismatch.

**Fix**: requirements.txt 에 `hf-transfer>=0.1.6,<1.0` 추가.

#### R2 — `gcsfs` 선제 추가 (실제 발생 X, 예방)
**원인**: `output_dir=gs://...` 를 HF Trainer 에 넘기면 `trainer.save_model` 가 fsspec 통해 GCS write. fsspec 의 GCS backend = `gcsfs` 없으면 NotImplementedError.

**Fix**: requirements.txt 에 `gcsfs>=2024.6,<2026.0` + `fsspec>=2024.6,<2026.0` 추가.

#### R3 — `Qwen3-8B-FP8` + QLoRA NF4 호환성 (8 attempts 모두 실패)
**증상**:
```
ValueError: The model is quantized with FineGrainedFP8Config but you are passing
a BitsAndBytesConfig config. Please make sure to pass the same quantization config
class to from_pretrained with different loading attributes.
```

**원인**: `Qwen/Qwen3-8B-FP8` 는 이미 FP8 prequantized 모델. transformers 의 `merge_quantization_configs` 가 두 quantizer 동시 적용을 명시적으로 차단 — FP8 weight 를 다시 NF4 로 quantize 하는 dequantize → requantize 경로가 없음.

**왜 사전에 발견 못 했나**: web search 단계에서 "Qwen3-FP8 + LoRA 가능" 확인했음. 그러나 그건 **순수 LoRA (no QLoRA NF4)** 케이스. **QLoRA NF4 추가 양자화는 별개** 이고 막혀 있음. 검증 부족.

**Fix**: yaml 의 `--model_name_or_path` 를 `Qwen/Qwen3-8B` (non-FP8 bf16) 로 정정. FP8 가속은 vLLM 추론 단계의 dynamic 양자화 (`--quantization fp8`) 로 이전.

**메모리 변화**:
- 학습: bf16 base 16GB → NF4 quantize 후 GPU 위 ~5GB (변화 없음, NF4 가 dominate)
- 추론: vLLM 이 base 모델을 받아 동적 FP8 양자화 → 9GB. L40S 48GB 안에 32K context KV cache 까지 fit.

**memory note 작성**: [`qwen3_fp8_qlora_incompat.md`](C:\Users\SSAFY\.claude\projects\c--Users-SSAFY-Documents-A101-----vertex-Gemma4\memory\qwen3_fp8_qlora_incompat.md) — 미래 v4/유사 작업 시 같은 실수 방지.

#### R4 — CUDA OOM (학습 시작 후 첫 forward step)
**증상**:
```
[load] loading base model ...
Loading checkpoint shards: 5/5
[lora] trainable params: 87,293,952 / 8,278,029,312 = 1.05%
[data] train n=2219, val n=332
[train] start (resume=False)
0%|          | 0/834 [00:00<?, ?it/s]
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 11.11 GiB.
GPU 0 has a total capacity of 39.39 GiB of which 1.11 GiB is free.
Of the allocated memory 37.69 GiB is allocated by PyTorch.
```

**원인**: `max_seq_length=24576` × `vocab=151,936` × fp32 (PyTorch CE 자동 upcast) → logits 텐서 단일로 ≈ 14.9 GB. NF4 quantized base ~5GB + LoRA gradients/optimizer ~1GB + activations (gradient checkpointing 이 있어도 일부 잔존) ~5GB + flash-attn workspace ~2GB → 합계 38GB. 11GB 더 필요.

**고민한 대안**:
| 방법 | 비용 | 효과 | 결정 |
|---|---|---|---|
| max_seq 24576 → 12288 | 즉시 (yaml만), 학습 데이터 일부 truncation (특히 assistant 출력 잘리면 JSON close 학습 못 함 = 치명적) | 즉시 OOM 회피, 품질 저하 risk | ❌ 사용자가 quality 우선 결정 |
| Liger Kernel (fused chunked CE) | 빌드 1회 추가 (~10분) | logits 14GB → 1GB. max_seq 24K 유지 | ✅ 채택 |
| GPU 업그레이드 A100 40GB → 80GB | 시간당 +$1.40 (총 +$3) | 무손실 | 차선책 |

**Fix**: requirements.txt 에 `liger-kernel>=0.4,<1.0`, train script 의 TrainingArguments 에 `use_liger_kernel=True`.

#### LK1 — Liger Kernel × torch 2.4 호환성 (`DTensor` AttributeError)
**증상**:
```
File "liger_kernel/transformers/model/qwen3.py", line 67, in lce_forward
File "liger_kernel/transformers/rms_norm.py", line 38, in forward
File "liger_kernel/ops/rms_norm.py", line 612, in forward
    if isinstance(X, torch.distributed.tensor.DTensor):
AttributeError: module 'torch.distributed.tensor' has no attribute 'DTensor'
```

**원인**: 최신 liger-kernel (0.5+) 가 torch 2.5+ 의 `torch.distributed.tensor.DTensor` import path 를 가정. torch 2.4 에는 그 경로 없음 (구 경로: `torch.distributed._tensor.DTensor`).

**좋은 신호**: trace 상 `liger_kernel/transformers/model/qwen3.py:lce_forward` 가 호출됨 → Liger 의 Qwen3 dispatch 자체는 정상 작동. RMSNorm patching 만 깨짐.

**고민한 대안**:
| 방법 | 비용 | 효과 |
|---|---|---|
| liger-kernel 구버전 핀 (0.3.x) | requirements 수정 + 빌드 | Qwen3 지원 여부 불확실 |
| torch 2.4 → 2.5 업그레이드 + 새 flash-attn wheel | 큰 변경, 빌드 처음부터 | 깨끗하지만 risk 큼 |
| **selective patch — CE 만 켜고 RMSNorm/swiglu 끔** | train script 수정 + 빌드 (cache hit) | 메모리 절감 핵심 (CE) 유지, 깨진 것만 비활성 |

**Fix**: train script 에서 `use_liger_kernel=True` 제거, import 단계에서:
```python
from liger_kernel.transformers import apply_liger_kernel_to_qwen3
apply_liger_kernel_to_qwen3(
    rope=False,
    cross_entropy=False,
    fused_linear_cross_entropy=True,   # 메모리 절감 핵심
    rms_norm=False,                    # torch 2.4 incompat
    swiglu=False,                      # torch 2.4 incompat
)
```

RMSNorm/swiglu fused 가 빠지면 step time 약간 증가 (5-10%) 하지만 OOM 안 남고 품질에는 영향 없음.

#### LK2 — Liger fused CE 가 eval mode 에서 비활성 → eval logits OOM
**증상** (selective Liger 적용 후 학습 1h 50min 진행 → step 100 도달 → 자동 eval trigger 시):
```
File "trainer.py:3221" _maybe_log_save_evaluate
File "trainer.py:3170" _evaluate
File "trainer.py:4489" evaluate
File "trainer.py:4685" evaluation_loop
File "trainer.py:4902" prediction_step
File "train_qwen3_qlora.py:300" compute_loss
File "liger_kernel/transformers/model/qwen3.py:115" lce_forward
File "transformers/loss/loss_utils.py:67" ForCausalLMLoss
File "transformers/loss/loss_utils.py:36" fixed_cross_entropy
File "torch/nn/functional.py:3104" cross_entropy
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 13.26 GiB.
GPU 0 has 39.39 GiB of which 2.93 GiB is free.
```

**원인**: Liger 의 `lce_forward` 안에 `if labels is not None and self.training:` 분기 — fused path 는 학습 mode (gradient 필요) 에서만 활성. `model.eval()` 후 `self.training=False` → standard path 로 돌아가서 `lm_head(...)` 가 [batch, 24K, 152K] logits 텐서 통째로 materialize → 14GB → 추가 fp32 cross_entropy = 28GB → A100 40GB OOM.

**왜 학습은 OK 인데 eval 만 OOM**: Liger 의 디자인 철학. 학습 시는 backward 가 chunk 단위 가능하므로 logits-free 경로가 빠름. eval 시는 backward 없으니 fused 의 이점이 적다고 판단 → standard 경로 사용.

**고민한 대안**:
| 방법 | 비용 | 효과 |
|---|---|---|
| eval set 만 max_length=12288 으로 truncate | 코드 + 빌드 ~10분 | 거의 무손실, eval 시 일부 input 잘림 |
| GPU 업그레이드 A100 40GB → 80GB | 시간당 +$1.40 | 무손실, 비용 약간 |
| **eval_strategy="no" + 학습 후 별도 vLLM 평가 (v2 plan §10)** | yaml 1줄, 즉시 | eval_loss 추세 실시간 모니터 못함 / load_best_model_at_end X / save_total_limit 늘려서 후반 15개 비교 |

**Fix** (3번 채택, 학습은 그대로 진행):
```python
# train_qwen3_qlora.py
TrainingArguments(
    eval_strategy="no",          # 자동 eval 비활성
    load_best_model_at_end=False,  # eval 안 하니 best 자동선정도 X
    save_total_limit=15,           # 학습 후 별도 평가용 후반 checkpoint 보관 늘림
    ...
)
```

학습 자체 hyperparams (max_seq=24K, LR 등) 변경 없음. eval_loss 추세는 못 보지만 cross_entropy 값은 진짜 quality 지표가 아니라 v2 plan §10 의 vLLM-based 평가 (validator pass rate / nodeid hallucination / cluster coverage / 종합 점수) 가 진짜 평가.

#### R5 — HF Trainer 의 `_save_checkpoint` 가 gs:// 미지원 → checkpoint silently 손실
**증상** (eval-disable fix 후 학습 진행, step 25 도달):
- `[step 25] loss=1.1368` 정상 logging ✅
- 학습은 step 26, 27, ..., 30 으로 계속 진행 (silent 하게 step 25 이후 넘어감)
- **그런데 `gsutil ls gs://.../outputs/qwen3-stage-a-v1/checkpoint-*` 가 "matched no objects" 반환** ❌
- 컨테이너 로그에 save 관련 에러/경고도 없음

**원인**: HuggingFace Trainer 의 `_save_checkpoint(...)` 내부에서:
```python
output_dir = os.path.join(run_dir, f"checkpoint-{global_step}")
os.makedirs(output_dir, exist_ok=True)
```
- `os.path.join("gs://...", "checkpoint-25")` 는 string concat 으로 문제 없이 진행
- `os.makedirs("gs://.../checkpoint-25", exist_ok=True)` 가 fsspec 우회 → POSIX 에서 "gs:" 는 valid 파일명이라 → 컨테이너 안 `./gs:/.../checkpoint-25/` **phantom 디렉토리** 생성
- PEFT 의 `save_pretrained` + `torch.save(optimizer, ...)` 도 phantom 경로에 씀
- 컨테이너 재시작 / 학습 종료 시 **phantom 디렉토리 통째로 사라짐**

**왜 R2 (gcsfs/fsspec 추가) 가 해결 못 했나**: gcsfs 는 `model.save_pretrained(gs://...)` 같은 직접 fsspec 호출 시 작동. 그러나 Trainer 의 `_save_checkpoint` 는 `os.makedirs / torch.save` 등 Python 표준 FS API 를 직접 호출 → fsspec 우회. transformers 4.51 시점에서 Trainer 의 GCS native support 미완.

**Fix — local mirror + GcsSyncCallback**:

train_qwen3_qlora.py 변경:
```python
# main() 시작
gcs_output_dir = None
if _is_gcs(args.output_dir):
    gcs_output_dir = args.output_dir.rstrip("/")
    local_output_dir = "/workspace/outputs"
    os.makedirs(local_output_dir, exist_ok=True)
    # preemption 후 재시작: GCS latest checkpoint → local 로 prefetch
    _gcs_to_local_resume(gcs_output_dir, local_output_dir)
    args.output_dir = local_output_dir   # Trainer 는 local FS 잘 지원

class GcsSyncCallback(TrainerCallback):
    """매 save 후 local → GCS rsync. -d 로 save_total_limit 도 GCS 에 동기화."""
    def on_save(self, args, state, control, **kwargs):
        subprocess.run(
            ["gsutil", "-m", "rsync", "-r", "-d",
             self.local_dir + "/", self.gcs_dir + "/"],
            check=True, timeout=600,
        )

# Trainer 에 callback 추가
callbacks = [SimpleEvalCallback()]
if gcs_output_dir:
    callbacks.append(GcsSyncCallback(args.output_dir, gcs_output_dir))

# 학습 끝나고 final adapter 도 sync
if gcs_output_dir:
    subprocess.run(["gsutil", "-m", "rsync", "-r", "-d",
                    args.output_dir + "/", gcs_output_dir + "/"], check=True)
```

**검증 방법**: step 25 도달 시 컨테이너 로그에 `[gcs-sync] step=25 done` 보이고 `gsutil ls gs://.../checkpoint-25/` 가 실제 파일 목록 반환하면 fix 성공.

---

### 1.3 인프라 / 오케스트레이션 단계

#### O1 — Windows 에서 wrapper 즉시 죽음
**증상**:
```
File "submit_with_auto_requeue.py", line 98, in training_completed
    res = subprocess.run(["gsutil", "ls", ...], ...)
FileNotFoundError: [WinError 2] 지정된 파일을 찾을 수 없습니다
```

**원인**: Windows 에서 `gcloud` / `gsutil` 은 `.cmd` 래퍼. `subprocess.run([...], shell=False)` 는 PATH 에서 직접 못 찾음.

**Fix**: wrapper 상단에 `shutil.which` 로 절대경로 해석:
```python
import shutil
GCLOUD = shutil.which("gcloud") or "gcloud"
GSUTIL = shutil.which("gsutil") or "gsutil"
```
모든 subprocess 호출에서 string literal "gcloud"/"gsutil" 대신 GCLOUD/GSUTIL 사용.

#### O2 — wrapper 가 같은 본질적 에러를 8번 반복 (비용 손실, 개선 TODO)
**증상**: R3, R4, LK1 모두 wrapper 가 8 attempts 까지 같은 컨테이너로 재시도. preemption 이 아니므로 의미 없는 retry.

**원인**: `is_preemption_failure()` 가 false 여도 wrapper 가 그냥 retry 함. 작성자 의도: 짧은 transient 도 잡기. 그러나 같은 `error.message` 가 2번 연속이면 의미 없음.

**임시 대처**: 수동 kill (`Stop-Process`) + yaml/code fix + 재실행.

**TODO**: wrapper 에 `last_two_errors_identical → abort` 로직 추가. 또는 첫 attempt 가 30s 안에 죽으면 abort (transient 가 아님을 시사).

---

## 2. .gcloudignore 효과

whitelist 방식 적용 (`*` 후 `!path`) 으로 24GB 작업 디렉토리 → 7 files / ~75 KiB 빌드 컨텍스트로 축소:
```text
# 모든 것 ignore
*
# 단 이 파일들만 포함
!v2/
v2/*
!v2/scripts/
v2/scripts/*
!v2/scripts/training/
!v2/scripts/v2_compact_inputs.py
!v2/scripts/v2_validate_suite.py
!.gcloudignore
```

업로드 7 files: `Dockerfile.qwen3`, `train_qwen3_qlora.py`, `requirements.txt`, `submit_with_auto_requeue.py`, `v2_compact_inputs.py`, `v2_validate_suite.py`, `.gcloudignore`.

---

## 3. 최종 spec (정정 후)

| 항목 | 값 |
|---|---|
| Base | `Qwen/Qwen3-8B` (non-FP8 bf16) |
| Quantization | QLoRA NF4 (`bnb_4bit_compute_dtype=bfloat16`, double_quant) |
| LoRA | r=32, alpha=64, dropout=0.05, target=q/k/v/o/gate/up/down_proj |
| max_seq_length | 24576 (Liger fused CE 덕에 가능) |
| epochs | 3 |
| eff batch | 8 (per_device=1 × grad_accum=8) |
| LR | 2e-4 cosine, warmup 0.03 |
| save_steps | **25** (preemption 손실 ≤ 30분) |
| eval_strategy | **`"no"`** (Liger eval-mode OOM 회피, 학습 후 vLLM 별도 평가) |
| save_total_limit | **15** (학습 후 후반 15개 checkpoint 비교 평가용) |
| GPU | A100 40GB FLEX_START × 1 |
| max_attempts | 8 (wrapper) |
| poll_seconds | 300 |
| Liger | selective: `fused_linear_cross_entropy=True` only |
| output 처리 | **local mirror `/workspace/outputs` + `GcsSyncCallback`** (HF Trainer gs:// native 미지원 회피) |
| 추가 deps | `hf-transfer`, `gcsfs`, `fsspec`, `liger-kernel`, `flash-attn` (prebuilt wheel) |

---

## 4. lessons learned

1. **prequantized 모델 (FP8/GPTQ/AWQ) + 추가 quantizer (BitsAndBytes) = 차단**.
   transformers 가 두 quantizer 동시 적용을 명시 거부. "X + LoRA 가능" 만 보면 안 되고 "X + QLoRA NF4 가능" 인지 별도 확인.

2. **logits 텐서가 OOM 의 main suspect**. seq_len 이 길고 vocab 이 큰 모델 (Qwen3 의 vocab=151,936) 에서는 CE 단계에서 fp32 로 자동 upcast 되어 [batch, seq, vocab] × 4byte 가 한 번에 메모리 잡음.
   Liger Kernel `fused_linear_cross_entropy` 는 이 텐서를 chunked 로 처리해 GB 단위 절감.

3. **PEP 517 isolated build 환경에서 setup.py 가 외부 패키지 import 하면 build 실패**. flash-attn 처럼 `import torch` 하는 패키지는 prebuilt wheel 이 정답.

4. **`HF_HUB_ENABLE_HF_TRANSFER=1` 와 `hf_transfer` 패키지는 짝**. 한쪽만 있으면 silent → loud failure.

5. **`output_dir=gs://...` 는 transformers 가 fsspec backend 통해서 지원하지만 `gcsfs` 가 install 되어 있어야 함**.

6. **`>=` 만 있는 requirements 는 시한폭탄**. major bump 가 들어오면 학습 코드가 deprecated API 호출하다 죽음. 항상 upper bound (`<X`).

7. **wrapper 가 본질적 에러를 무한 retry 하지 못하게**. 첫 attempt 가 30s 안에 죽거나 같은 error 가 2회 연속이면 abort.

8. **새 라이브러리 채택 시 torch/cuda/python 호환성 검증**. liger-kernel 0.5+ 가 torch 2.5+ 만 지원하는 줄 모르고 0.4+ 로 핀 → 0.5.x 가 자동 선택되어 실패. selective patching 으로 회피했지만 본질적으로는 `liger-kernel>=0.4,<0.5` 같이 좁히는 게 안전.

9. **Liger fused CE 는 학습 mode 전용**. eval mode (`self.training=False`) 에서는 standard path 로 fallback → logits 텐서 다시 통째로 materialize → eval 시에만 OOM 가능. 학습 OOM 만 보고 안심 X. eval 도 같은 메모리 분석 필요.

10. **HF Trainer 의 `output_dir=gs://...` 는 fully native 지원 X**. `model.save_pretrained(gs://...)` 는 fsspec 통해서 동작하지만 Trainer 의 `_save_checkpoint` 는 `os.makedirs / torch.save` 같은 표준 FS API 직접 호출 → fsspec 우회. 결과: phantom local 디렉토리에 silently 저장 + 컨테이너 재시작 시 손실. **항상 local output + sync callback 패턴**.

11. **save_steps 는 preemption 손실 cap**. FLEX_START 같은 선점형 GPU 에서 100 step (≈ 2시간) 단위 저장은 너무 큼. 25 step (≈ 30분) 으로 단축. checkpoint 저장 비용 (~10s) × 4배 빈도 = overhead 적음.

12. **silent failure 가 가장 무서움**. step 25 save 가 안 됐는데 학습은 정상 진행 → 30 step 후에야 GCS 비어있는 것 발견. **각 fix 후 즉시 검증** (`gsutil ls` 등) 단계가 필요.

---

## 5. 후속 작업

- 학습 완료 시: `train_results.json` + `trainer_state.json` 으로 wrapper 자동 종료 → adapter `gs://.../outputs/qwen3-stage-a-v1/` (final) + `checkpoint-{775,800,825}/` (후반 15개)
- 검증: `v2/data/sft/qwen3-thinking-test.jsonl` (444 examples) 위에서 추론 → validator pass + 종합 점수
  - 학습 후 후반 15개 checkpoint 를 vLLM 으로 평가해서 진짜 best 선정 (load_best_model_at_end 자동선정 대신)
- vLLM 배포: [`v3-qwen3-finetuning-plan.md` §9](v3-qwen3-finetuning-plan.md) 의 Liger 무관 그대로
- wrapper 개선 (O2 TODO): 반복 동일 에러 abort

---

## 6. 시간순 attempt 요약 (총 7회 컨테이너 빌드 / 6회 학습 attempt)

| # | 빌드 trigger | 학습 결과 | 학습 시간 | 누적 fix |
|---|---|---|---|---|
| 1 | (initial) | B1 빌드 실패 | - | flash-attn build |
| 2 | flash-attn prebuilt + version pins | R1 (hf_transfer 누락) → 31s exit | 31s | B1, B2 |
| 3 | hf_transfer + gcsfs/fsspec | R3 (FP8+QLoRA 차단) → 1s × 8 attempts | <10s × 8 | B1, B2, R1, R2 |
| 4 | base Qwen3-8B-FP8→Qwen3-8B (yaml only) | R4 (학습 step 1 OOM) | ~3분 | (yaml fix) |
| 5 | liger-kernel + use_liger_kernel=True | LK1 (RMSNorm DTensor) → 1s × 3 attempts | <10s × 3 | (no fix - 코드만 변경) |
| 6 | selective Liger patch | LK2 (eval OOM at step 100) → 1h 50min 후 죽음 | 1h 50min | LK1 |
| 7 | eval_strategy="no" + save_total_limit=15 | R5 (gs:// save phantom dir) → 1h 56min 후 발견 | 1h 56min | LK2 (eval disable) + save_steps 25 |
| 8 | local mirror + GcsSyncCallback | (진행 중) | - | R5 |

총 학습 손실 시간: 1h 50min + 1h 56min ≈ **약 4시간** + 기타 짧은 fail 시간 합계.

핵심 깨달음: **각 fix 후 일찍 검증할수록 비용 절감**. step 25 의 save 결과를 step 25 직후 (30분 시점) 검증했으면 1h 56min → 30min 으로 줄였을 것.

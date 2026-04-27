# Conversation Log - Vertex AI Gemma 4 Mind2Web Fine-tuning

이 문서는 이번 대화에서 진행한 Vertex AI + Gemma 4 + Mind2Web 1차 파인튜닝 준비/실행 과정을 정리한 기록이다.

## 1. 최초 목표

목표는 Vertex AI 환경에서 Gemma 4를 파인튜닝할 수 있는 코드베이스와 실행 환경을 만드는 것이었다.

주요 요구사항:

- 로컬 VS Code에서 개발
- Vertex AI custom training job으로 제출 가능
- Mind2Web 전처리 JSONL로 1차 학습
- Hugging Face Transformers + PEFT LoRA/QLoRA 기반
- custom container 방식
- GCS 또는 로컬 output_dir 저장
- checkpoint 저장 및 resume 지원
- 이후 2차 자체 JSON 데이터 학습으로 이어질 수 있는 구조
- MVP 단계에서는 텍스트 학습만 진행하고 이미지 입력은 제외

기본 모델:

```text
google/gemma-4-E4B-it
```

대체 모델:

```text
google/gemma-4-E2B-it
```

## 2. VS Code / Google Cloud 환경 세팅

처음에는 VS Code에서 Vertex AI 컴퓨팅 환경에 연결할 수 있도록 환경을 점검했다.

확인된 상태:

- VS Code 설치됨
- Google Cloud CLI는 처음에는 PATH에 없었음
- PowerShell profile 실행 정책 문제로 `profile.ps1` 로드 오류가 있었음
- `gcloud.ps1`도 PowerShell execution policy 때문에 막혔음

대응:

- Google Cloud CLI 설치
- `gcloud.cmd`를 사용하도록 정리
- VS Code 확장 설치
  - Google Cloud Code
  - Gemini Code Assist
  - Remote - SSH
  - Python / Jupyter

Google Cloud 인증:

```text
gcloud auth login
gcloud auth application-default login
```

로그인 계정:

```text
<YOUR_EMAIL>
```

접근 가능한 프로젝트:

```text
gold-bruin-489211-i7
<YOUR_PROJECT_ID>
```

최종 사용 프로젝트:

```text
<YOUR_PROJECT_ID>
```

## 3. 코드베이스 생성

요구된 구조에 맞춰 Python 프로젝트를 만들었다.

생성/수정한 주요 파일:

```text
train.py
dataset.py
prompt_builder.py
config.py
run_local_smoke.py
submit_vertex_job.py
prepare_mind2web_data.py
requirements.txt
Dockerfile
.dockerignore
.env.example
README.md
example_data/train.jsonl
example_data/valid.jsonl
vertex_smoke_job.yaml
vertex_mind2web_job.yaml
vertex_mind2web_l4_job.yaml
vertex_mind2web_t4_job.yaml
TIL/2026-04-21.md
```

### train.py

핵심 기능:

- Hugging Face `AutoModelForCausalLM`
- PEFT LoRA/QLoRA
- 4bit QLoRA
- fp16/bf16 auto
- gradient checkpointing
- gradient accumulation
- `save_steps` checkpoint 저장
- `resume_from_checkpoint` 지원
- local/GCS output_dir 지원
- GCS checkpoint sync
- adapter-only 저장 기본값
- optional merged model export
- stdout 로그 출력

지원 CLI:

```text
--model_name_or_path
--output_dir
--train_file
--validation_file
--learning_rate
--per_device_train_batch_size
--gradient_accumulation_steps
--num_train_epochs
--logging_steps
--save_steps
--eval_steps
--max_seq_length
--use_qlora
--resume_from_checkpoint
--merge_adapter
```

### dataset.py

지원 데이터 포맷:

```json
{"input_text": "...", "output_text": "..."}
```

또는:

```json
{"instruction": "...", "output": "..."}
```

### prompt_builder.py

프롬프트 템플릿을 코드에 직접 고정하지 않고 다음 경로로 교체 가능하게 구성했다.

- `PROMPT_TEMPLATE`
- `PROMPT_TEMPLATE_FILE`
- `config.py` 기본 템플릿

### submit_vertex_job.py

Vertex AI custom container job 제출용 Python 스크립트를 만들었다.

다만 이후 실제 제출은 SDK 방식이 오래 응답하지 않아 `gcloud ai custom-jobs create --config=...` 방식으로 전환했다.

## 4. 로컬 smoke test

처음에는 Hugging Face 모델 다운로드가 네트워크 제한으로 실패했다.

실패 원인:

```text
WinError 10061
Hugging Face config.json 다운로드 실패
```

네트워크 허용 후 재실행:

```powershell
python run_local_smoke.py
```

결과:

- tiny model 학습 loop 성공
- loss 출력
- eval_loss 출력
- checkpoint 저장
- adapter 저장

예시 로그:

```text
loss: 10.83
eval_loss: 10.83
global_step: 2
epoch: 1
```

## 5. GCP 리소스 준비

GCS 버킷 생성:

```text
gs://<YOUR_BUCKET>
```

Artifact Registry repo 생성:

```text
region: us-central1
repo: gemma-training
```

Docker image URI:

```text
us-central1-docker.pkg.dev/<YOUR_PROJECT_ID>/gemma-training/gemma4-mind2web:latest
```

Docker Desktop이 처음에는 실행 중이 아니었고, 실행 후 Docker API 접근 권한을 확인했다.

## 6. Docker build / push

초기 Dockerfile:

```dockerfile
FROM pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime
```

이미지 빌드 성공:

```text
gemma4-mind2web:latest
```

이미지 push도 완료되어 Artifact Registry에 올라갔다.

이후 Vertex smoke에서 `.bin` weight를 읽을 때 torch 2.5 문제가 발생했다.

에러:

```text
ValueError: Due to a serious vulnerability issue in torch.load,
we now require users to upgrade torch to at least v2.6
```

Dockerfile을 다음으로 수정했다.

```dockerfile
FROM pytorch/pytorch:2.7.1-cuda12.8-cudnn9-runtime
```

다만 수정된 큰 base image push는 시간이 오래 걸려 중단/정리했고, 실제 Gemma safetensors 학습은 기존 pushed image로 성공했다.

## 7. Vertex AI smoke job

처음 smoke job:

```text
sshleifer/tiny-gpt2
```

문제:

- tiny-gpt2가 `.bin` weight라 torch 2.5 보안 제한에 걸림

대체 smoke model:

```text
hf-internal-testing/tiny-random-LlamaForCausalLM
```

이 모델은 safetensors 기반이라 smoke job 성공.

성공한 job:

```text
projects/<YOUR_PROJECT_NUMBER>/locations/us-central1/customJobs/<JOB_ID>
displayName: gemma4-vertex-smoke-20260421-1700
state: JOB_STATE_SUCCEEDED
```

Vertex smoke 결과:

- custom container 실행 성공
- GCS JSONL 읽기 성공
- 학습 loop 성공
- loss/eval_loss 로그 확인
- checkpoint 저장 성공
- adapter 저장 성공

GCS output:

```text
gs://<YOUR_BUCKET>/outputs/vertex-smoke-20260421-1700/
```

저장된 파일:

```text
adapter_model.safetensors
adapter_config.json
checkpoint-2/
tokenizer.json
training_args.bin
```

## 8. Mind2Web 데이터 준비

사용한 Hugging Face dataset:

```text
osunlp/Mind2Web
```

원본 train shard:

```text
data/train/train_0.json
...
data/train/train_10.json
```

전체 원본 크기:

```text
약 5.93GB
```

전처리 스크립트:

```text
prepare_mind2web_data.py
```

전처리 방식:

- `confirmed_task`를 task instruction으로 사용
- `website`, `domain`, `subdomain`을 input context에 포함
- `action_reprs`를 output sequence로 사용
- 이미지/HTML은 제외
- 최종 JSONL은 `input_text/output_text`

전처리 결과:

```text
data/processed/mind2web/train.jsonl  - 957 examples
data/processed/mind2web/valid.jsonl  - 52 examples
```

GCS 업로드:

```text
gs://<YOUR_BUCKET>/mind2web/train.jsonl
gs://<YOUR_BUCKET>/mind2web/valid.jsonl
```

## 9. A100 / L4 quota 확인

처음 on-demand A100으로 제출했지만 실패했다.

에러:

```text
custom_model_training_nvidia_a100_gpus quota exceeded
```

L4도 실패했다.

에러:

```text
custom_model_training_nvidia_l4_gpus quota exceeded
```

Service Usage API로 확인한 결과:

| GPU quota type | Region | Quota |
|---|---:|---:|
| On-demand A100 | all checked regions | 0 |
| On-demand A100 80GB | all checked regions | 0 |
| On-demand L4 | all checked regions | 0 |
| Preemptible/FLEX_START A100 | us-central1 | 8 |
| Preemptible/FLEX_START A100 | europe-west4 | 8 |
| Preemptible/FLEX_START A100 | asia-southeast1 | 8 |
| Preemptible/FLEX_START L4 | all checked regions | 0 |

결론:

```text
일반 on-demand A100/L4는 사용 불가.
L4는 현재 사용 불가.
A100은 FLEX_START 방식으로 사용 가능.
```

## 10. A100 FLEX_START 학습 제출

`vertex_mind2web_job.yaml`에 FLEX_START scheduling을 추가했다.

```yaml
scheduling:
  strategy: FLEX_START
  maxWaitDuration: 86400s
```

제출 명령:

```powershell
gcloud.cmd ai custom-jobs create `
  --project=<YOUR_PROJECT_ID> `
  --region=us-central1 `
  --display-name=gemma4-mind2web-stage1-flex-20260422 `
  --config=vertex_mind2web_job.yaml
```

제출된 job:

```text
projects/<YOUR_PROJECT_NUMBER>/locations/us-central1/customJobs/<JOB_ID>
displayName: gemma4-mind2web-stage1-flex-20260422
```

처음 상태:

```text
JOB_STATE_PENDING
```

이후 A100이 할당되며:

```text
JOB_STATE_RUNNING
```

## 11. 실제 1차 파인튜닝 결과

모델:

```text
google/gemma-4-E4B-it
```

학습 데이터:

```text
train examples: 957
valid examples: 52
```

학습 설정:

```text
QLoRA 4bit
per_device_train_batch_size: 1
gradient_accumulation_steps: 8
num_train_epochs: 1
save_steps: 50
eval_steps: 50
max_seq_length: 2048
```

학습 job:

```text
projects/<YOUR_PROJECT_NUMBER>/locations/us-central1/customJobs/<JOB_ID>
```

최종 상태:

```text
JOB_STATE_SUCCEEDED
```

실행 시간:

```text
startTime: 2026-04-22T00:04:18Z
endTime:   2026-04-22T00:29:27Z
```

학습 runtime:

```text
1367 seconds
```

주요 loss 로그:

```text
initial loss: 25.54
mid loss:     7.421, 6.536, 6.061
final loss:   5.772
train_loss:   8.167
```

eval loss:

```text
epoch 0.418:  0.8925
epoch 0.8359: 0.807
epoch 1.0:    0.7925
```

최종 output:

```text
gs://<YOUR_BUCKET>/outputs/gemma4-mind2web-stage1/
```

저장된 주요 산출물:

```text
adapter_model.safetensors
adapter_config.json
tokenizer.json
tokenizer_config.json
training_args.bin
checkpoint-50/
checkpoint-100/
checkpoint-120/
```

이 adapter는 이후 2차 자체 JSON 데이터 학습의 base adapter로 사용할 수 있다.

## 12. 1차 epoch 수와 2차 학습 전략 논의

질문:

```text
1epoch만 돌렸는데 이 정도로 2차 학습을 해도 괜찮은가?
```

답변 요지:

- 지금 1epoch 결과로 2차 학습을 시작해볼 정도는 된다.
- 1차는 웹 행동 시퀀스 감각을 주는 역할이다.
- 최종 성능은 2차 자체 JSON 데이터의 품질과 포맷 일관성에 더 크게 좌우될 가능성이 높다.

추천 전략:

```text
현재 1차 adapter로 2차 MVP 학습을 먼저 진행한다.
결과가 애매하면 1차/2차 epoch를 늘린다.
```

판단 기준:

- 웹 행동 흐름은 괜찮은데 JSON 포맷이 깨짐
  - 2차 데이터/prompt/schema 강화
- JSON 포맷은 맞는데 행동이 부실함
  - 1차 Mind2Web를 2~3epoch 추가
- 둘 다 애매함
  - 1차 추가 학습 + 2차 데이터 정제

## 13. 현재 상태 요약

완료:

- VS Code + gcloud 환경 세팅
- Vertex custom container 학습 코드베이스 생성
- 로컬 smoke test 성공
- Vertex smoke job 성공
- Mind2Web 전처리 데이터 준비
- A100 FLEX_START quota 확인
- Gemma 4 E4B Mind2Web 1차 파인튜닝 성공
- checkpoint 및 adapter GCS 저장 성공

중요 GCS 경로:

```text
데이터:
gs://<YOUR_BUCKET>/mind2web/train.jsonl
gs://<YOUR_BUCKET>/mind2web/valid.jsonl

1차 학습 결과:
gs://<YOUR_BUCKET>/outputs/gemma4-mind2web-stage1/
```

다음 단계:

- 사용자 자체 JSON 데이터 기반 2차 학습 데이터 구조 설계
- 1차 adapter를 base로 2차 fine-tuning
- JSON schema 준수율 평가
- 샘플 inference 평가

## 14. 자주 쓸 명령

Vertex job 상태 확인:

```powershell
gcloud.cmd ai custom-jobs describe projects/<YOUR_PROJECT_NUMBER>/locations/us-central1/customJobs/<JOB_ID> --region=us-central1
```

Vertex job 로그:

```powershell
gcloud.cmd ai custom-jobs stream-logs projects/<YOUR_PROJECT_NUMBER>/locations/us-central1/customJobs/<JOB_ID> --region=us-central1
```

GCS 결과 확인:

```powershell
gcloud.cmd storage ls -r gs://<YOUR_BUCKET>/outputs/gemma4-mind2web-stage1/**
```

Mind2Web 데이터 재전처리:

```powershell
python prepare_mind2web_data.py `
  --output_dir data/processed/mind2web `
  --validation_ratio 0.05 `
  --upload_gcs_uri gs://<YOUR_BUCKET>/mind2web
```


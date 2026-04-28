# QA-Gemma4-with-Vertex

웹페이지 분석 결과(JSON)를 입력으로 받아 **자동화 가능한 QA 시나리오 스위트(JSON)**를 생성하는 모델을 만들기 위한 코드베이스. Google Gemma 4 E4B 를 LoRA/QLoRA 로 3단계 파인튜닝하고, Vertex AI Custom Job (FLEX_START) 위에서 학습 + 추론을 운영한다.

> 무료 tier GCP 계정에서도 동작 (FLEX_START / DWS 풀 사용). 추론은 브라우저 ↔ 로컬 프록시 ↔ Vertex 워커의 3단 비동기 큐 구조.

---

## 0. 한 눈에

```
┌─────────────────────────────── 학습 (3단계 LoRA) ────────────────────────────────┐
│ Stage 1  Mind2Web (917)      → 일반 웹 액션 이해              ~24분, train_loss 0.72 │
│ Stage 2  gmarket QA suite    → 페이지별 QA 스위트 생성        ~38분, train_loss 0.32 │
│ Stage 3  generic catalog (1800) → 범용 시나리오 카탈로그       ~19분, train_loss 1e-4 │
│ → outputs/gemma4-stage3-v1/merged_model/ (15GB merged base + LoRA)               │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────── 추론 (브라우저 ↔ Vertex) ────────────────────────────┐
│ [브라우저 index.html]                                                              │
│      ↓ POST multipart (site-summary.json + scenario-brief.json N개)               │
│ [로컬 proxy.py (FastAPI :8001)]   ← GPU 0, gcloud auth 만 필요                    │
│      ↓ GCS 업로드 (jobs/{id}.json)                                                │
│ [GCS queue]    ←──── 5초 polling ──── [Vertex Custom Job 워커 (worker.py)]        │
│                                          A100 FLEX_START · 30분~2시간 idle 자동 종료 │
│      ↓ 결과 GCS                                                                  │
│ [브라우저: 자동 폴링 → 작업 카드 상태 갱신 → 결과 다운로드]                          │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 1. 프로젝트 배경

**문제:** 사이트마다 사람이 QA 시나리오를 작성하는 비용이 큼. Playwright 같은 자동화 도구는 있지만 시나리오 자체는 사람 손이 필요.

**아이디어:** 페이지 분석 결과(DOM 후보, 인터랙션 힌트)를 LLM 에 주면 "이 페이지에서 검증해야 할 시나리오 N개 + 각 시나리오의 step 시퀀스"를 contract 에 맞춘 JSON 으로 자동 생성.

**왜 Gemma 4 E4B:**
- 한국어 + JSON 구조 출력 모두 강함
- 4B 급 → A100 40GB / L4 24GB 에 4-bit 양자화로 여유롭게 fit
- 라이선스 자유로움

---

## 2. 디렉토리 구조

```text
QA-Gemma4-with-Vertex/
├─ .env.example                     # 본인 GCP 식별자/설정 (cp .env.example .env 후 채우기)
├─ .gitignore / .gcloudignore / .dockerignore
├─ Dockerfile / requirements.txt
├─ README.md                        # 이 파일
│
├─ train.py                         # 학습 본체. 12+ 메모리 최적화 패치 적용
├─ dataset.py                       # JsonlCausalLMDataset / MessagesCausalLMDataset
├─ config.py                        # LoraSettings, RuntimeSettings
├─ prompt_builder.py
├─ prepare_mind2web_data.py         # Mind2Web 다운로드+messages 변환
├─ submit_vertex_job.py / run_local_smoke.py
│
├─ generalSenario.json              # Stage 3 원본 500개 시나리오
├─ generalSenario-sft-{train,val}.jsonl
│
├─ docs/                            # 진행 기록 (claude/codex 로그, 학습 시도, 추론 구조)
│  ├─ 모델학습을위한10가지시도.md   # Stage 2 OOM 17회 디버깅 마라톤
│  ├─ vertex환경에서의추론.md       # 추론 시스템 구축 기록
│  └─ images/                       # README 이미지
│
├─ vertex_jobs/                     # Vertex Custom Job 명세
│  ├─ *.yaml.template               # ← 커밋 (placeholders 사용)
│  └─ *.yaml                        # ← .gitignore (render_yamls.py 출력)
│
├─ inference/                       # 추론 시스템 (브라우저 ↔ 프록시 ↔ Vertex 워커)
│  ├─ proxy.py                      # 로컬 FastAPI 프록시
│  ├─ worker.py                     # Vertex Custom Job 안에서 실행되는 워커
│  ├─ index.html                    # 브라우저 UI
│  ├─ start_worker.sh / stop_worker.sh
│  ├─ startup-script.sh
│  ├─ requirements.txt
│  └─ README.md
│
├─ scripts/                         # 유틸 스크립트
│  ├─ render_yamls.py               # *.yaml.template → *.yaml (.env 값 치환)
│  ├─ configure-vertex-ssh.ps1
│  └─ vertex-auth.ps1
│
├─ scratch/                         # 데이터 빌더 / reference QA / 와처
│  ├─ build_stage1_jsonl.py         # Mind2Web → messages
│  ├─ build_sft_jsonl.py            # Stage 2 입력 압축 + paraphrase 증강
│  ├─ build_stage3_jsonl.py         # 범용 카탈로그 → SFT
│  ├─ gen_reference_qa.py           # 페이지 brief → reference QA suite
│  ├─ contract_compact.md           # QA Execution Contract 압축본
│  ├─ stage23_watcher.sh            # Stage 2→3 자동 체인 워처
│  ├─ orchestrator.sh / auto_orchestrator.sh
│  ├─ runbook.ps1                   # PowerShell 운영 스크립트
│  └─ reference-qa-*.json           # 11개 사이트 참고용 reference QA
│
├─ data/                            # 학습 데이터 (jsonl 만 git 포함)
│  ├─ qa_stage1/web-action-sft-{train,val}.jsonl
│  ├─ qa_stage2/qa-sft-{train,val}.jsonl
│  ├─ qa_stage3/general-sft-{train,val}.jsonl
│  └─ processed/mind2web/{train,valid}.jsonl
│
├─ qa 분석/                         # v1 학습 입력 brief (gmarket 20페이지)
├─ testInput/                       # 11개 사이트 옛날 final-report (참고)
├─ files/                           # v1 시절 학습 jsonl (참고)
├─ outputs/                         # 학습 결과 (gitignore, 대용량)
└─ TIL/                             # 일자별 작업 노트
```

---

## 3. 처음 셋업 (필수)

```bash
# 1. 클론
git clone https://github.com/Yongjooon/QA-Gemma4-with-Vertex.git
cd QA-Gemma4-with-Vertex

# 2. .env 채우기 (본인 GCP 프로젝트 정보)
cp .env.example .env
# 편집기로 .env 열어서:
#   GCP_PROJECT_ID=your-actual-project-id
#   GCP_PROJECT_NUMBER=000000000000
#   GCS_BUCKET=your-bucket-name
#   ARTIFACT_REGISTRY_PREFIX=us-central1-docker.pkg.dev/your-project-id/gemma-training

# 3. yaml 렌더 (template → 실제 yaml)
python scripts/render_yamls.py
# → vertex_jobs/*.yaml 10개 생성됨 (.gitignore 처리되어 push 안 됨)

# 4. Python 의존성
pip install -r requirements.txt
pip install -r inference/requirements.txt  # 추론 프록시용 (fastapi, uvicorn)

# 5. gcloud 인증
gcloud auth login
gcloud config set project your-project-id
```

---

## 4. 학습 실행 (3단계 파이프라인)

### Stage 1 — Mind2Web 일반 웹 액션 이해

```bash
# 4-1. 데이터 준비 (Mind2Web 다운로드 + messages 변환 + GCS 업로드)
python prepare_mind2web_data.py \
  --output_dir data/processed/mind2web \
  --upload_gcs_uri gs://${GCS_BUCKET}/mind2web

python scratch/build_stage1_jsonl.py
gcloud storage cp data/qa_stage1/*.jsonl gs://${GCS_BUCKET}/qa-stage1-v1/

# 4-2. Vertex Custom Job 제출 (FLEX_START)
gcloud ai custom-jobs create --region=us-central1 \
  --display-name="stage1-$(date +%Y%m%d-%H%M%S)" \
  --config=vertex_jobs/vertex_stage1_job.yaml
```

### Stage 2 — 페이지 brief → QA suite

```bash
# 4-3. Reference QA 생성 (페이지 brief 위에서)
python scratch/gen_reference_qa.py

# 4-4. SFT JSONL 빌드 (입력 압축 + paraphrase ×4 + compact/full 모드)
python scratch/build_sft_jsonl.py
gcloud storage cp data/qa_stage2/*.jsonl gs://${GCS_BUCKET}/qa-stage2-v3/

# 4-5. Stage 1 어댑터 위에서 chain 학습
gcloud ai custom-jobs create --region=us-central1 \
  --display-name="stage2-$(date +%Y%m%d-%H%M%S)" \
  --config=vertex_jobs/vertex_stage2_job.yaml
```

### Stage 3 — 범용 카탈로그

```bash
python scratch/build_stage3_jsonl.py
gcloud storage cp data/qa_stage3/*.jsonl gs://${GCS_BUCKET}/qa-stage3-v1/

gcloud ai custom-jobs create --region=us-central1 \
  --display-name="stage3-$(date +%Y%m%d-%H%M%S)" \
  --config=vertex_jobs/vertex_stage3_job.yaml
# → merge_adapter=true 라 base+LoRA 병합본도 자동 저장
```

### 학습 결과
- 어댑터: `gs://${GCS_BUCKET}/outputs/gemma4-stage{1,2,3}-v1/`
- Stage 3 merged: `gs://.../outputs/gemma4-stage3-v1/merged_model/` (15GB)

---

## 5. 추론 실행 (브라우저 ↔ Vertex 워커)

### 단계 1: Vertex 워커 시작

```bash
bash inference/start_worker.sh
# → Vertex Custom Job 제출 (A100 FLEX_START)
# → 큐 대기 5-40분 (FLEX_START 본질)
# → 모델 다운로드+로드 ~5-10분
# → idle 상태 진입 (이후 추론 요청당 ~30초)
# → 2시간 idle 시 자동 종료
```

### 단계 2: 로컬 프록시 시작

```bash
python inference/proxy.py
# → http://localhost:8001 에서 동작
# → BUCKET 등 환경변수는 .env 자동 로드
```

### 단계 3: 브라우저 사용

`inference/index.html` 을 브라우저에서 열기 (file:// 직접 가능 또는 http://localhost:8001 접속).

**UI 구성:**

<img width="1737" height="1368" alt="화면 캡처 2026-04-27 143700" src="https://github.com/user-attachments/assets/6ff81b87-4b02-4dab-95ed-2e05362b6cd7" />


1. **서버 URL 칸**: `http://localhost:8001` 입력 → "상태 확인" 버튼 클릭
   - 우측 점이 🟢 green = 워커 idle/running (즉시 추론 가능)
   - 🔴 red = 워커 미동작 (큐 대기 중이거나 종료됨)
2. **site-summary.json 업로드** (1개)
3. **scenario-brief.json 업로드** (여러 개 가능, 각 brief 마다 별도 작업)
4. **"작업 다수 등록"** 버튼 클릭
5. **작업 목록**에서 진행 상태 자동 갱신 (2초 폴링):
   - `대기 중` → GCS 큐 대기
   - `진행 중` → 워커가 추론 중
   - `완료` → "결과 보기" / "다운로드" 가능
   - `실패` → 에러 메시지 표시

### 단계 4: 종료

```bash
bash inference/stop_worker.sh   # 워커 즉시 종료
# 또는 2시간 idle 자동 종료 대기
```

---

## 6. 학습/추론 출력 형식

### 입력
- **`site-summary.json`** (사이트 1개당 1개)
  - `functionalPatterns`, `scenarioClusters`, `executionNotes`, `assertionVocabulary`
- **`scenario-brief.json`** (페이지 1개당 1개)
  - `actionCandidates`, `assertionTargets`, `elements`, `pageReadiness`
  - 각 후보에 `nodeId`, `assertionHints`, `purpose` 등

### 출력 (QA Execution Contract 준수)
```json
{
  "suiteId": "GMARKET-HOMEPAGE-001",
  "title": "...",
  "analysisContext": {...},
  "environment": {...},
  "defaults": {"executionPolicy": {...}, "safety": {...}},
  "scenarios": [{
    "scenarioId": "GMARKET-SMOKE-001",
    "priority": "P0",
    "tags": ["@smoke"],
    "preconditions": [{"type": "goto", "url": "/"}],
    "steps": [
      {"type": "waitFor", "targetRef": {"nodeId": "node-59"}, "waitFor": {"kind": "visible"}},
      {"type": "expect", "assertion": {"matcher": "toBeVisible", "targetRef": {"nodeId": "node-59"}}}
    ]
  }]
}
```

**Whitelist (계약 강제):**
- step type 12종: `goto|click|fill|press|select|check|uncheck|waitFor|scrollToElement|scroll|expect|capture`
- matcher 13종: `toBeVisible|toBeHidden|toHaveText|toContainText|toHaveURL|toContainURL|toHaveValue|toHaveAttribute|toHaveCountGreaterThan|toSatisfyAny|textOrAriaStateChanged|toChangeFromStored|toHaveScrollYLessThanOrEqual`
- capture.kind 10종: `text|innerText|textContent|value|attribute|aria|screenshot|visible|url|scrollY`
- expectedSignals[].type 7종: `urlChanged|urlChangedOptional|domChanged|domChangedOptional|scrollChanged|networkRequest|elementVisible`

워커가 모델 출력에 사후 정규화기(`worker.py::normalize_qa_output`)를 적용해 contract 위반 ~95% 자동 보정.

---

## 7. 핵심 기술 결정 / 한계

### 학습
- **모델**: `google/gemma-4-E4B-it`. LoRA r=16, alpha=32, dropout=0.05
- **Target modules**: 정규식으로 `language_model.layers.*` 만 (vision/audio tower 제외 — 안 그러면 추론 시 device_map 분리 불가)
- **메모리 최적화** (A100 40GB 한계): Liger fused linear CE + SwiGLU + chunked CE + non-reentrant grad checkpointing + KV cache null + SDPA. 자세한 시행착오는 [`docs/모델학습을위한10가지시도.md`](docs/모델학습을위한10가지시도.md)
- **데이터 입력 압축** (Stage 2 OOM 회피): site-summary 18.5K → 833 chars, brief는 compact mode (autoEligible 후보만), char cap 40K → 자연 토큰 ~10K

### 추론
- **무료 tier 제약**: GCE/Workbench/Cloud Run 모두 GPU 차단. **Vertex Custom Job FLEX_START 만 통과** (DWS 별도 풀)
- **FLEX_START 큐 대기 0~40분** 가변. 워커가 한 번 살면 30분~2시간 idle 자동 종료, 그 사이엔 요청당 ~30초
- **컨테이너에 gcloud SDK 미포함** → `google.cloud.storage` Python SDK 사용
- **Custom Job HTTP 서빙 불가** → GCS 큐를 메시지 버스로 사용한 비동기 패턴

### 알려진 한계
1. 큐 대기 (FLEX_START 본질). 결제 paid 전환 시 ON_DEMAND L4 가능 → 큐 대기 0
2. 모델 출력 다양성 — 학습 데이터의 archetype 9개 패턴 반복 경향. v2 데이터 (20개 사이트, LLM API 다양화 reference QA) 필요
3. 정규화기는 "구조 위반" 만 고침. "의미 위반" (예: 검색 시나리오에 잘못된 nodeId 선택) 은 모델 학습 의존
4. Windows + gcloud 조합은 `.CMD` 처리 + 임시파일 race 처리 필요 (proxy.py 에 처리됨)

---

## 8. 트러블슈팅

| 증상 | 원인 / 해결 |
|---|---|
| `proxy.py` 시작 시 `BUCKET 미설정` | `.env` 파일 누락. `cp .env.example .env` 후 값 채우기 |
| 브라우저 점이 🔴 (red) | 워커 미동작. `bash inference/start_worker.sh` 실행 후 5-40분 대기 |
| 작업이 영원히 "대기 중" | 워커가 idle timeout 으로 종료. start_worker.sh 다시 실행 |
| Stage 2 학습 OOM | max_seq_length 줄이기 또는 데이터 입력 더 압축 ([scratch/build_sft_jsonl.py](scratch/build_sft_jsonl.py) 의 `MAX_TOTAL_CHARS`) |
| Vertex Job `quota exceeded` | A100 FLEX_START quota 부족. region 변경(us-central1 ↔ europe-west4) 또는 시간대 변경 |
| 학습 결과 contract 위반 | 워커가 정규화기로 자동 보정. 그래도 남으면 [worker.py](inference/worker.py) 의 `normalize_qa_output` 보강 |

---

## 9. 진행 기록 / 추가 문서

- [`docs/모델학습을위한10가지시도.md`](docs/모델학습을위한10가지시도.md) — Stage 2 OOM 17회 디버깅 마라톤 + 데이터 재설계 + 3단계 파이프라인 완성 기록
- [`docs/vertex환경에서의추론.md`](docs/vertex환경에서의추론.md) — 추론 시스템 구축 과정·시행착오·최종 형태
- [`docs/claude 로그 기록.md`](docs/claude%20로그%20기록.md), [`docs/codex 로그 기록.md`](docs/codex%20로그%20기록.md) — 챗봇 작업 로그
- [`inference/README.md`](inference/README.md) — 추론 시스템 사용 안내 (워커/프록시/브라우저)
- `TIL/2026-04-{21,23,24}.md` — 일자별 작업 노트

---

## 10. 라이선스 / 크레딧

- **베이스 모델**: [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it) (Gemma Terms of Use)
- **Mind2Web 데이터셋**: [OSU-NLP-Group/Mind2Web](https://huggingface.co/datasets/osunlp/Mind2Web)
- **Liger Kernel**: 메모리 최적화 (Apache 2.0)
- **bitsandbytes**: 4-bit 양자화 (MIT)
- **transformers / peft**: HuggingFace (Apache 2.0)
- **FastAPI / uvicorn**: 프록시 (MIT)

본 코드 자체의 라이선스는 별도 LICENSE 파일 참조 (없으면 default 비공개).

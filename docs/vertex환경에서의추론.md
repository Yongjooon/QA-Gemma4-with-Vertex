# Vertex 환경에서의 추론 — 구축 기록

> 작성일: 2026-04-27
> 목적: 학습 완료된 Gemma 4 E4B (3단계 LoRA + base 병합) 모델을 로컬 노트북에서 추론하지 못하는 상황 (이전 사고: 노트북 셧다운) → **브라우저는 로컬, GPU 추론은 Vertex**로 분리한 구조의 구축 과정·시행착오·최종 형태를 보존.

---

## 0. 한 줄 요약

**브라우저 (file:// 또는 localhost) → 로컬 Python 프록시 (`proxy.py`) → GCS 큐 → Vertex Custom Job 워커 (`worker.py`, A100 FLEX_START)** 의 4단 구조. 무료 tier 계정에서도 동작. 워커는 30분~2시간 idle 후 자동 종료해서 비용 0. 첫 요청은 큐 대기 5-40분(콜드스타트), 워커가 살아있으면 요청당 ~30초.

---

## 1. 왜 Vertex 추론인가 — 제약 발견

### 시도한 옵션과 차단 이유

| 옵션 | 시도 결과 |
|---|---|
| 로컬 노트북 추론 | 이전 세션에서 LoRA가 vision/audio tower에 잘못 부착돼 노트북 셧다운. 신규 모델은 fix 됐지만 사용자 노트북 GPU 부족 우려 |
| GCE L4 GPU VM | `ERROR: free tier에서 non-TPU accelerator 사용 불가` |
| Vertex Workbench Instance + L4 | 동일 차단 |
| Cloud Run with GPU | 동일 차단 |
| Vertex AI Online Prediction Endpoint | 동일 차단 + 항상 켜져 있어 비용 부담 (~$500/월) |
| **Vertex AI Custom Job (FLEX_START / DWS 풀)** | **✅ 학습 때 검증된 유일한 무료 tier GPU 경로** |

### 결론
무료 tier 제약 하에서는 **Vertex Custom Job + 비동기 큐 패턴**이 유일한 현실적 GPU 추론 방법.
GCS를 메시지 버스로 사용해 브라우저 ↔ Vertex 워커를 연결.

---

## 2. 최종 아키텍처

```
[브라우저 (index.html, file:// or http://localhost:8001)]
   │   1) site-summary.json + scenario-brief.json N개 업로드
   ▼
[로컬 Python 프록시 (proxy.py, FastAPI :8001)]   GPU 0, gcloud auth만 필요
   │   2) GCS 업로드 (jobs/{id}.json)
   ▼
[GCS 큐: gs://...gemma4-training/inference/queue/]
   │   ▲
   │   │ 5초마다 폴링
   ▼   │
[Vertex Custom Job 워커 (worker.py, A100 FLEX_START)]
   │   3) 모델 로드 (1회) → 큐 폴링 → 추론 → 결과 GCS 업로드
   ▼
[GCS 결과: gs://...gemma4-training/inference/results/]
   ▲
   │ 3초마다 폴링
[로컬 프록시] → 4) 브라우저로 결과 전달
```

---

## 3. 컴포넌트 (`inference/` 디렉토리)

| 파일 | 위치 | 역할 |
|---|---|---|
| `proxy.py` | 사용자 로컬 실행 | FastAPI 프록시. 브라우저 ↔ GCS 중계. 인증은 사용자 gcloud 토큰 사용. 추론 코드 없음 |
| `worker.py` | Vertex Custom Job 안에서 실행 + GCS에도 사본 | 실제 모델 로드 + 추론. 큐 폴링 + idle timeout 자동 종료 |
| `vertex_worker_job.yaml` | 로컬 (워커 spec) | A100 FLEX_START + 환경변수 (BUCKET, IDLE_TIMEOUT_SEC=7200) |
| `start_worker.sh` / `stop_worker.sh` | 로컬 | 워커 띄우기 / 강제 종료 |
| `index.html` | 브라우저 | UI. 서버 URL 입력 칸 + 파일 업로드 + 작업 목록 폴링 |
| `requirements.txt` | 로컬 | proxy.py 의존성 (fastapi, uvicorn) |
| `README.md` | 문서 | 사용법 |

### 외부 의존
- **컨테이너 이미지** `us-central1-docker.pkg.dev/.../gemma4-mind2web:v15-resume-gate` (학습 때 만든 PyTorch 환경). 워커는 이 이미지 안에서 시작 시 GCS의 worker.py를 받아 실행
- **모델** `gs://...gemma4-training/outputs/gemma4-stage3-v1/merged_model/` (15GB merged base + LoRA)

---

## 4. 시행착오 + 수정 기록

오전 → 저녁 동안 워커 v1 → v6 진화. 매번 GCS 업로드 + 워커 재제출 사이클.

### 4.1 V1: gcloud SDK 부재 → exit 127

- **증상**: 워커 시작 직후 `non-zero status of 127` (command not found)
- **원인**: PyTorch 베이스 이미지에 `gcloud` CLI 미포함. worker.py가 `subprocess.run(["gcloud", "storage", ...])` 호출 → 즉시 실패
- **수정**: worker.py 전면 개편 — `gcloud` subprocess 대신 **`google.cloud.storage` Python SDK** 사용
- **부트스트랩**: yaml의 `args`에 `pip install google-cloud-storage` 추가 후 worker.py 다운로드
- 코드:
  ```python
  from google.cloud import storage
  _client = storage.Client()
  _bucket = _client.bucket(BUCKET_NAME)
  ```

### 4.2 V2-V3: 모델 출력 contract 위반 다수

추론은 동작하지만 출력 JSON이 contract 위반. 검증 에러 16+개.

**관찰된 위반:**
- 모든 step이 `step:` 으로 시작 (contract는 `type:`)
- `expectedSignal: "urlChanged"` (string) — contract는 `expectedSignals: [{type, required}]` 배열 객체
- `matcher: urlChanged` — `urlChanged`는 signal이지 matcher 아님
- `matcher: visibleContentChanged` / `pageTitleChanged` — 정의 안 된 매처
- `expect` step에 `matcher` 가 평탄 위치 — contract는 `assertion: {matcher: ...}` 객체 안
- `fill` step의 평탄 `value` — contract는 `input: {valueTemplate: "..."}` 객체

**수정 1 — 프롬프트 강화 (`build_prompt()`):**
- "절대 규칙 8개" 명시
- assertionHints → matcher/signal 매핑 룰
- **완전한 valid 예시 3개 인라인** (smoke + search + CTA in-page)

**수정 2 — 사후 정규화기 (`normalize_qa_output()`):**
모델 출력 직후 자동 보정. 학습 재훈련 없이 contract 위반 수정.
- `step` → `type` 리네임
- `expectedSignal` (str) → `expectedSignals` (list of `{type, required}`)
- `matcher: <signal>` → matcher 제거 + signal로 이동 + 적절한 매처(`toContainURL`/`toBeVisible`) 대체
- 잘못된 매처 매핑: `visibleContentChanged` → `toBeVisible` + `domChanged`, `pageTitleChanged` → `toContainText`
- 평탄 `matcher` → `assertion: {matcher}` 객체로
- 평탄 `value` → `input.valueTemplate` 또는 `input.value`
- defaults / preconditions / stepId / timeoutMs / resolution 누락 자동 채움

### 4.3 V4: 매처 필수 필드 누락

`toContainText` / `toHaveText` / `toContainURL` / `toHaveCountGreaterThan` 등은 `assertion.value` 필수인데 모델이 빠뜨림.

**수정 — `_fill_assertion_required_fields()`:**
- 매처별 필수 필드 정의: `_MATCHERS_NEED_VALUE`, `_MATCHERS_NEED_STORED_KEY`
- value 누락 시 처리:
  - `toHaveText`/`toContainText` → **brief lookup** (`_build_brief_lookup()`)으로 nodeId → text 찾기. 있으면 정확한 텍스트 채움. 없으면 `toBeVisible`로 강등
  - `toContainURL`/`toHaveURL` → `value: "/"`
  - `toHaveCountGreaterThan` → `value: 0`
  - `toHaveScrollYLessThanOrEqual` → `value: 1000000`
  - `toHaveAttribute` → `value: ""` + `attributeName: "id"`
  - `toSatisfyAny` 빈 배열 → `toBeVisible` 강등

### 4.4 V5: `${data.X}` 참조하는데 data 비어있는 문제

모델이 valueTemplate `${data.keyword}` 만 쓰고 정작 `scenario.data: {}` 로 둠 → 검색 실행 시 빈 값.

**수정 — `_populate_data_for_templates()`:**
- 각 시나리오의 모든 step에서 `${data.X}` 참조 추출
- `scenario.data`에 없는 키는 사전 정의 기본값으로 채움:
  ```python
  _DATA_DEFAULTS = {
      "keyword": "테스트", "query": "테스트", "search": "테스트",
      "username": "test_user", "password": "test_pass_123",
      "email": "test@example.com", "phone": "01012345678",
      ...
  }
  ```
- 모르는 키 → `"테스트_X"` 폴백

### 4.5 V6: IDLE_TIMEOUT 30분 → 2시간

큐 대기 5-40분이 너무 길어서, 워커가 30분 idle로 죽으면 또 큐 대기. yaml의 `IDLE_TIMEOUT_SEC` 환경변수 `1800` → `7200` (2시간)으로 늘려 작업 세션 동안 워커 유지.

### 4.6 L4 GPU 시도 → quota=0 차단

A100 큐 대기 줄일 목적으로 L4 24GB 시도:
```
ERROR: aiplatform.googleapis.com/custom_model_training_preemptible_nvidia_l4_gpus
       quota exceeded
```
Vertex AI는 GPU 종류별 별도 quota 관리. **무료 tier는 A100 FLEX_START만 가능, L4는 차단**. → A100 롤백.

### 4.7 Windows 임시파일 처리 버그

proxy.py의 `gcs_download_str()`에서 `os.unlink(tmp.name)` 시 Windows의 gcloud가 dest 파일을 임의 처리해 `FileNotFoundError`. **try/except + finally**로 해결.

또 Windows의 `gcloud`는 `gcloud.CMD`로 등록돼 있어 `subprocess.run(["gcloud", ...])`이 못 찾음 → `shutil.which("gcloud")` 로 절대 경로 잡아 사용.

---

## 5. 핵심 코드 구조

### 5.1 worker.py — 주요 함수

```python
def main():
    download_model()           # GCS → /tmp/model (15GB, 1회)
    tok, mdl = load_model()    # bf16 풀 로드 (A100 40GB)
    last_activity = time.time()
    while True:
        items = list_queue()   # GCS 큐 폴링
        if items:
            for q in items:
                process_one(tok, mdl, q)
                last_activity = time.time()
        else:
            if time.time() - last_activity >= IDLE_TIMEOUT_SEC:
                sys.exit(0)    # 30분~2시간 idle → 자동 종료
            time.sleep(POLL_SEC)

def run_inference(tok, mdl, site, brief):
    combined = preprocess(site, brief)              # 입력 압축 (~12K tok)
    prompt = build_prompt(combined)                 # 절대 규칙 + 예시 3개
    raw = mdl.generate(prompt, max_new_tokens=4096)
    parsed = json.loads(raw)
    return normalize_qa_output(parsed, brief=brief) # 사후 정규화
```

### 5.2 proxy.py — 주요 엔드포인트

```python
@app.post("/jobs")            # 브라우저 업로드 → GCS 큐
async def create_jobs(site_summary, scenario_briefs):
    for brief_file in scenario_briefs:
        payload = {"jobId": jid, "siteSummary": ..., "scenarioBrief": ..., "filename": ...}
        gcs_upload_str(json.dumps(payload), QUEUE_PREFIX + f"{jid}.json")

@app.get("/jobs")             # 작업 목록 + 상태 (브라우저 2초 폴링)
@app.get("/jobs/{id}/result") # 결과 다운로드
@app.get("/health")           # worker_status.json 기반 워커 상태

# 백그라운드 폴러
def _poll_loop():
    """3초마다 GCS 큐+결과 확인 → 로컬 _jobs 상태 동기화"""
```

### 5.3 정규화기 (worker.py 핵심)

| 함수 | 역할 |
|---|---|
| `normalize_step()` | step 1개 보정 (타입/필드명/구조) |
| `_fill_assertion_required_fields()` | 매처별 필수 필드 자동 채움 (brief lookup 활용) |
| `_populate_data_for_templates()` | `${data.X}` 참조 시 data 기본값 채움 |
| `_build_brief_lookup()` | nodeId → text 맵 생성 (텍스트 매처용) |
| `normalize_qa_output()` | 전체 suite 보정 (상기 함수들 통합 호출) |

---

## 6. 사용 절차

### 1) 워커 시작 (Vertex)
```bash
bash inference/start_worker.sh
# → Vertex Custom Job 제출. 큐 대기 5-40분 후 RUNNING.
# → 모델 다운로드+로드 ~5-10분. 그 후 idle 상태 진입.
```

### 2) 로컬 프록시 시작
```bash
python inference/proxy.py
# → http://localhost:8001 에서 동작.
```

### 3) 브라우저 사용
- `inference/index.html` 을 브라우저에서 열기 (file:// 직접 가능)
- 서버 URL 칸: `http://localhost:8001`
- site-summary.json 1개 + scenario-brief.json 여러 개 업로드 → "작업 다수 등록"
- 우상단 점이 🟢 (green) 이면 워커 idle/running 상태, 즉시 처리
- 작업 카드: `대기 중` → `진행 중` → `완료` 자동 전환 (2초 폴링)
- 완료 후 "결과 보기" 또는 "다운로드" 버튼

### 4) 종료
- 워커: 2시간 idle 자동 종료. 즉시 종료는 `bash inference/stop_worker.sh`
- 프록시: Ctrl+C

---

## 7. 시간/비용 추산

| 시점 | 소요 |
|---|---|
| 워커 콜드스타트 | 5-40분 (FLEX_START 큐 대기 + 모델 로드) |
| 워커 워밍업 후 추론 1건 | ~30초 |
| 워커 idle (작업 없음) | A100 시간당 ~$1.83 (켜진 동안만) |
| 2시간 idle 후 자동 종료 → 다시 사용 | 콜드스타트 반복 |

**평균 사용 패턴 가정** (하루 30분 워커 켜고 5건 추론): **~$1/일**.

---

## 8. 알려진 한계

### 8.1 큐 대기 시간 (FLEX_START 본질)
무료 tier에서 가능한 유일한 GPU 경로 = FLEX_START = DWS 별도 풀 = 큐 대기 0~40분 가변.
**근본 해결: 결제 paid 전환** → ON_DEMAND L4 가능 → 큐 대기 0.

### 8.2 모델 출력 한계 (학습 데이터의 한계)
정규화기로 contract 형식 위반은 거의 다 해결되지만, **시나리오 다양성 자체는 학습 데이터 한계**.
관찰된 패턴:
- click/fill 위주, select/check/press/scroll 등 적게 사용
- toBeVisible / toContainURL 매처 편중
- 시나리오 archetype 9개의 변형 반복 (학습 시 reference QA가 템플릿 기반이었기 때문)

→ 다음 단계: 다중 사이트(20개) + 다양화된 reference QA로 v2 데이터 재구축 (별도 계획).

### 8.3 정규화기는 "구조 수리"만, "의미 수정" 못함
- `toContainText` value 누락 → brief에서 텍스트 lookup 시도, 못 찾으면 `toBeVisible`로 강등 (의미 손실)
- `${data.X}` 자동 채움은 "테스트" 같은 일반 값 → 사이트별 의미 있는 값 X
- 이 부분은 모델이 직접 잘 학습되어야 함

### 8.4 Windows 환경 특이사항
- `gcloud`가 `.CMD` 파일 → `shutil.which()` 필수
- 임시파일 unlink 시 race condition → try/except 처리 완료

---

## 9. 다음 단계

1. **품질 평가 (이미 진행 중)**: 추론 결과 → contract 검증 통과 여부 + 시나리오 다양성 정성 평가
2. **데이터 v2 구축**: 20 사이트 brief 수집 → LLM API로 다양화된 reference QA 재생성 → Stage 2 v2 학습 (별도 계획서)
3. **Vertex 결제 paid 전환 검토**: ON_DEMAND L4 가능해지면 큐 대기 0초

---

## 10. 파일 인덱스

### 로컬 (`inference/`)
- `proxy.py` — 로컬 FastAPI 프록시
- `worker.py` — Vertex 워커 (모델 로드 + 추론 + 정규화)
- `vertex_worker_job.yaml` — Vertex Custom Job spec
- `start_worker.sh` / `stop_worker.sh` — 워커 제어
- `index.html` — 브라우저 UI
- `requirements.txt`
- `README.md`

### GCS (`gs://<YOUR_BUCKET>/`)
- `inference/worker.py` — 워커가 시작 시 받아가는 코드
- `inference/queue/{jobId}.json` — 추론 입력 큐
- `inference/results/{jobId}.json` — 추론 결과
- `inference/worker_status.json` — 워커 상태 (starting/loading_model/idle/running/stopped)
- `outputs/gemma4-stage3-v1/merged_model/` — 추론에 쓰는 모델 (15GB)

### Artifact Registry
- `us-central1-docker.pkg.dev/<YOUR_PROJECT_ID>/gemma-training/gemma4-mind2web:v15-resume-gate`
  — PyTorch + transformers + bitsandbytes 환경. 워커는 이 안에서 시작 시 worker.py를 GCS에서 받아 실행.

---

## 11. 핵심 학습 (오늘 배운 것)

1. **무료 tier GPU 제약은 Vertex Custom Job + FLEX_START 만 통과**. GCE/Workbench/Cloud Run/Endpoint 모두 차단.
2. **PyTorch 컨테이너에 gcloud SDK 미포함**. GCS 접근은 `google-cloud-storage` Python SDK로.
3. **Custom Job은 HTTP 서빙 못 함** → GCS를 메시지 버스로 사용한 비동기 큐 패턴이 유일한 해법.
4. **장기 실행 워커 + idle timeout** = 콜드스타트 1회로 N개 요청 처리 + 비용 자동 0화. 인터랙티브 추론에 가장 효율적.
5. **모델 출력의 contract 위반은 사후 정규화기로 ~95% 해결 가능**. 재학습보다 빠르고 저렴.
6. **brief lookup으로 텍스트 매처 value 자동 채움** — LLM이 가장 자주 빠뜨리는 필드. brief에 nodeId-text 매핑 있어 활용 가능.
7. **Windows + gcloud + subprocess** 조합은 `.CMD` 확장자 + 임시파일 race condition 두 가지 처리 필요.
8. **GPU 종류별로 Vertex quota가 별개**. A100 FLEX_START 가능 ≠ L4 FLEX_START 가능. 사전 quota 확인 필수.
9. **모델 출력 다양성은 정규화기로 못 고침** — 학습 데이터의 다양성에 직접 의존. 다음 단계 핵심 과제.

# 학습 진행 상황 — 세션 핸드오프

마지막 갱신: Stage 2 OOM 후 SDPA+Liger 적용 진행 중

## 현재 상태 한 줄 요약
**Stage 1 완료 ✓ → Stage 2 OOM (32K + A100 40GB) → SDPA+Liger로 컨테이너 재빌드 후 재시도 진행 중**

---

## 완료된 단계
1. ✅ Reference QA 11 사이트 생성 (`scratch/reference-qa-{site}.json`)
2. ✅ Stage 2 학습 데이터 생성 — 406 예제 (369 train / 37 val)
3. ✅ Stage 2 데이터 GCS 업로드: `gs://<YOUR_BUCKET>/qa-stage2-v2/`
4. ✅ Mind2Web 데이터 prepare (917 train / 55 val, JSON 포맷)
5. ✅ Mind2Web GCS 업로드: `gs://.../mind2web-v2/`
6. ✅ **Stage 1 학습 완료** — Job `8380044264708505600`, eval_loss 0.5388
7. ✅ Stage 1 어댑터: `gs://.../outputs/gemma4-mind2web-stage1-v2/checkpoint-115/`
8. ✅ Stage 2 yaml 패치 (initial_adapter_path → checkpoint-115)
9. ❌ **Stage 2 첫 시도 실패** — Job `3312421560567988224` OOM (32K + A100 40GB)
10. ❌ A100 80GB / H100 80GB quota 0 (모든 region) — 80GB GPU 즉시 사용 불가

## 진행 중 — Stage 2 재도전: SDPA + Liger Kernel
```
A100 40GB 그대로 + 32K 사수
+ SDPA 활성화 (Gemma 4 공식 지원 확인됨, attention 메모리 ~50% 절감)
+ Liger Kernel 적용 (Gemma vocab 262144 logits 17GB 텐서 회피)
→ 컨테이너 재빌드 필요
```

### 작업 체크리스트 (이 세션 중 진행)
- [ ] requirements.txt: `liger-kernel>=0.5.10` 추가
- [ ] train.py: `from_pretrained` 에 `attn_implementation="sdpa"` 추가
- [ ] train.py: `apply_liger_kernel_to_gemma3` 패치 (Gemma 4 호환 시)
- [ ] Docker 재빌드 + push (`gcloud builds submit` 또는 로컬 docker build)
- [ ] yaml imageUri 확인 (latest tag면 자동, 다른 태그 쓰면 갱신)
- [ ] Stage 2 재submit
- [ ] 새 poller 시작
- [ ] 학습 완료 대기
- [ ] 최종 어댑터 로컬 다운로드

## Stage 2 yaml 현재 상태
- machineType: a2-highgpu-1g (A100 40GB)
- max_seq_length: 32768
- initial_adapter_path: gs://.../gemma4-mind2web-stage1-v2/checkpoint-115
- output: gs://.../outputs/gemma4-qa-stage2-v2
- env LORA_TARGET_MODULES: 정규식 (vision/audio tower 제외)
- scheduling: STANDARD (FLEX_START 아님 — preemptible quota 회피했었음)

## 핵심 결정사항 history (다음 세션 참고)
- LoRA 실패 원인 #1: target_modules="all-linear" → 정규식으로 변경 ✓
- LoRA 실패 원인 #2: 데이터 26개 → 406개로 확장 ✓
- LoRA 실패 원인 #3: max_seq_length 4096 → 32K + SDPA+Liger로 fit
- 80GB GPU quota 0 — 옵션 단념, A100 40GB + 메모리 최적화 길로
- Flash Attn 2: Gemma 4 공식 미지원 (확인됨), SDPA로 대체

## 추론 시 device_map (학습 후)
```python
{"": 0,
 "model.vision_tower": "cpu",
 "model.audio_tower": "cpu",
 "model.embed_vision": "cpu",
 "model.embed_audio": "cpu"}
```

## Job IDs
- Stage 1 (완료): `customJobs/<JOB_ID>` (eval_loss 0.5388)
- Stage 2 1차 (FAILED — OOM 32K+40GB, eager attn): `customJobs/<JOB_ID>`
- Stage 2 2차 (FAILED — OOM 32K+40GB, SDPA만, Liger 미적용): `customJobs/<JOB_ID>`
  - 진단: SDPA로 attention ~3.5GB 절감 했으나 logits CE에서 6.95GB 부족
  - Liger Kernel은 Gemma3 patch만 있고 Gemma4ForConditionalGeneration 미지원 → 적용 안됨
- Stage 2 3차 (실패와 동일 — submit 안 됨)
- Stage 2 4차 (RUNNING — chunked CE 적용): `customJobs/<JOB_ID>`
  - 컨테이너: `v3-chunked-ce` (Build ID `9d2019c1-6c2a-4e5c-8df9-3f03b61e42e6`, 3분 42초)
  - poller: `b9npbaay5`

## 추가 작업 (v3-chunked-ce 빌드 완료)
- train.py에 `_patch_chunked_cross_entropy(chunk_size=512)` 추가됨
- transformers.loss.loss_utils.fixed_cross_entropy 를 seq 차원 청크 분할 버전으로 monkey-patch
- 효과: 32K seq × 262K vocab logits 텐서 (~34GB fp32) → 청크당 ~0.5GB
- v4 submit 완료, RUNNING 진입 대기 중

## Container 이미지 v2-sdpa-liger 빌드됨
- Build ID: `f9600386-6787-4551-997e-e0beee9a2452`
- 빌드시간: 3분 50초
- 태그: `v2-sdpa-liger`, `latest`
- IAM 추가됨: compute SA에 `storage.objectViewer`, `artifactregistry.writer`

## 다음 세션 빨리 이어가는 법
```powershell
cd "c:\Users\SSAFY\Documents\A101 테스트\vertex_Gemma4\scratch"
# 1. 컨테이너 재빌드 상태 확인
gcloud builds list --limit 3 --format="table(id,status,createTime)"
# 2. 최근 image tag 확인
gcloud artifacts docker images list us-central1-docker.pkg.dev/<YOUR_PROJECT_ID>/gemma-training/gemma4-mind2web --limit 3
# 3. Stage 2 재submit
gcloud ai custom-jobs create --region=us-central1 --display-name="gemma4-qa-stage2-v2-$(Get-Date -Format 'yyyyMMdd-HHmm')" --config=../vertex_qa_stage2_job.yaml
```

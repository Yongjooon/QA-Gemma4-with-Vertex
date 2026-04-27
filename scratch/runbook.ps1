# ============================================================
# Gemma 4 E4B Fine-tuning Runbook (Stage 1 → Stage 2 → Local)
# ============================================================
#
# 사용법: PowerShell 에서 한 단계씩 실행 (또는 -Stage 인자로 특정 단계만)
#   .\runbook.ps1 prep             # Mind2Web 데이터 로컬 생성
#   .\runbook.ps1 upload-mind2web  # GCS 업로드
#   .\runbook.ps1 upload-stage2    # Stage 2 학습 데이터 GCS 업로드
#   .\runbook.ps1 submit-stage1    # Stage 1 Vertex 학습 submit
#   .\runbook.ps1 watch-stage1     # Stage 1 로그 stream (블로킹)
#   .\runbook.ps1 submit-stage2    # Stage 2 Vertex 학습 submit (Stage 1 끝난 후)
#   .\runbook.ps1 watch-stage2     # Stage 2 로그 stream
#   .\runbook.ps1 download         # 최종 Stage 2 어댑터 로컬 다운로드
#   .\runbook.ps1 all              # 위 전체를 순서대로 실행 (수 시간 ~ 하루)
#
# 사전 조건:
#   1. gcloud CLI 설치 + 인증 완료 (gcloud auth login + gcloud config set project ...)
#   2. Python 3.10+ 와 prepare_mind2web_data.py 의존성 설치 (huggingface_hub)
#   3. HF token (HF_TOKEN env) — Mind2Web 데이터셋 인증 필요시
#
# ============================================================

param(
    [Parameter(Position = 0)]
    [ValidateSet("prep", "upload-mind2web", "upload-stage2", "submit-stage1",
                 "watch-stage1", "submit-stage2", "watch-stage2", "download", "all")]
    [string]$Stage = "all"
)

$ErrorActionPreference = "Stop"

# --- 설정 ---
# .env 로드
$EnvPath = Join-Path (Split-Path -Parent $PSScriptRoot) ".env"
if (Test-Path $EnvPath) {
    Get-Content $EnvPath | Where-Object { $_ -match '^\s*[A-Z_]+=' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        Set-Item -Path "Env:$($k.Trim())" -Value $v.Trim().Trim('"').Trim("'")
    }
}
$ProjectId = $env:GCP_PROJECT_ID; if (-not $ProjectId) { throw ".env 의 GCP_PROJECT_ID 미설정" }
$Region    = if ($env:GCP_REGION) { $env:GCP_REGION } else { "us-central1" }
$Bucket    = if ($env:GCS_BUCKET) { $env:GCS_BUCKET } else { "$ProjectId-gemma4-training" }
$Mind2WebPrefix = "mind2web"
$Stage2Prefix   = "qa-stage2"
$Stage1Output   = "outputs/gemma4-mind2web-stage1"
$Stage2Output   = "outputs/gemma4-qa-stage2-v2"

$RepoRoot   = Split-Path -Parent $PSScriptRoot
$Stage1Yaml = Join-Path $RepoRoot "vertex_mind2web_job.yaml"
$Stage2Yaml = Join-Path $RepoRoot "vertex_qa_stage2_job.yaml"

# --- helpers ---
function Step($msg) {
    Write-Host ""
    Write-Host "==========================================================" -ForegroundColor Cyan
    Write-Host "  $msg" -ForegroundColor Cyan
    Write-Host "==========================================================" -ForegroundColor Cyan
}

function Run($cmd) {
    Write-Host "→ $cmd" -ForegroundColor Yellow
    Invoke-Expression $cmd
}

# --- (1) Mind2Web 데이터 로컬 생성 ---
function Do-Prep {
    Step "1. Mind2Web 데이터 prepare (로컬, 약 30~60분)"
    Run "python `"$RepoRoot\prepare_mind2web_data.py`" --max_examples 30000 --output_format json --min_actions 3 --max_chars 12000"
    Write-Host "  → data/processed/mind2web/{train,valid}.jsonl 생성됨"
}

# --- (2) Mind2Web GCS 업로드 ---
function Do-UploadMind2Web {
    Step "2. Mind2Web → GCS 업로드"
    Run "gcloud storage cp `"$RepoRoot\data\processed\mind2web\train.jsonl`" gs://$Bucket/$Mind2WebPrefix/train.jsonl"
    Run "gcloud storage cp `"$RepoRoot\data\processed\mind2web\valid.jsonl`" gs://$Bucket/$Mind2WebPrefix/valid.jsonl"
}

# --- (3) Stage 2 데이터 GCS 업로드 ---
function Do-UploadStage2 {
    Step "3. Stage 2 (QA) 데이터 → GCS 업로드"
    Run "gcloud storage cp `"$PSScriptRoot\qa-sft-train.jsonl`" gs://$Bucket/$Stage2Prefix/train.jsonl"
    Run "gcloud storage cp `"$PSScriptRoot\qa-sft-val.jsonl`" gs://$Bucket/$Stage2Prefix/valid.jsonl"
    Run "gcloud storage cp `"$PSScriptRoot\qa-sft-train.with-meta.jsonl`" gs://$Bucket/$Stage2Prefix/train.with-meta.jsonl"
    Run "gcloud storage cp `"$PSScriptRoot\qa-sft-val.with-meta.jsonl`" gs://$Bucket/$Stage2Prefix/valid.with-meta.jsonl"
}

# --- (4) Stage 1 Vertex submit ---
function Do-SubmitStage1 {
    Step "4. Stage 1 (Mind2Web) 학습 submit — Vertex AI A100"
    $jobName = "gemma4-mind2web-stage1-$(Get-Date -Format 'yyyyMMdd-HHmm')"
    Run "gcloud ai custom-jobs create --region=$Region --display-name=`"$jobName`" --config=`"$Stage1Yaml`""
    Write-Host ""
    Write-Host "Job 제출 완료. 다음 명령으로 상태 확인:" -ForegroundColor Green
    Write-Host "  gcloud ai custom-jobs list --region=$Region --filter=`"displayName=$jobName`"" -ForegroundColor Green
    Write-Host "또는 .\runbook.ps1 watch-stage1 로 로그 stream" -ForegroundColor Green
    $script:LastStage1Job = $jobName
    return $jobName
}

# --- (5) Stage 1 로그 stream ---
function Do-WatchStage1 {
    Step "5. Stage 1 로그 stream"
    $job = gcloud ai custom-jobs list --region=$Region --filter="displayName~gemma4-mind2web-stage1" --sort-by="~createTime" --limit=1 --format="value(name)"
    if (-not $job) { throw "stage 1 job 을 찾을 수 없음" }
    Write-Host "→ streaming: $job"
    Run "gcloud ai custom-jobs stream-logs $job --region=$Region"
    Write-Host ""
    Write-Host "✓ Stage 1 종료. 산출물 확인:" -ForegroundColor Green
    Run "gcloud storage ls gs://$Bucket/$Stage1Output/"
}

# --- (6) Stage 2 Vertex submit (Stage 1 어댑터를 자동으로 찾아서 yaml 패치) ---
function Do-SubmitStage2 {
    Step "6. Stage 2 (QA) 학습 submit — Stage 1 어댑터 이어서"

    # 가장 최신 checkpoint 자동 탐지
    $checkpoints = gcloud storage ls "gs://$Bucket/$Stage1Output/" 2>$null |
        Where-Object { $_ -match "checkpoint-\d+/?$" } |
        Sort-Object { [int]([regex]::Match($_, "checkpoint-(\d+)").Groups[1].Value) }
    if (-not $checkpoints) {
        Write-Host "Stage 1 산출물에서 checkpoint 를 못 찾음. 최종 산출물 폴더 사용." -ForegroundColor Yellow
        $adapterPath = "gs://$Bucket/$Stage1Output"
    } else {
        $adapterPath = $checkpoints[-1].TrimEnd("/")
        Write-Host "→ Stage 1 최신 checkpoint: $adapterPath" -ForegroundColor Green
    }

    # yaml 의 --initial_adapter_path 값을 동적으로 갱신
    $yamlText = Get-Content $Stage2Yaml -Raw
    $yamlText = $yamlText -replace '(?s)(- --initial_adapter_path\s*\r?\n\s*- )(?:")?[^\r\n"]+(?:")?', "`$1$adapterPath"
    Set-Content $Stage2Yaml -Value $yamlText -Encoding UTF8

    $jobName = "gemma4-qa-stage2-$(Get-Date -Format 'yyyyMMdd-HHmm')"
    Run "gcloud ai custom-jobs create --region=$Region --display-name=`"$jobName`" --config=`"$Stage2Yaml`""
    Write-Host ""
    Write-Host "Stage 2 Job 제출 완료." -ForegroundColor Green
    Write-Host "  .\runbook.ps1 watch-stage2 로 로그 stream" -ForegroundColor Green
}

# --- (7) Stage 2 로그 stream ---
function Do-WatchStage2 {
    Step "7. Stage 2 로그 stream"
    $job = gcloud ai custom-jobs list --region=$Region --filter="displayName~gemma4-qa-stage2" --sort-by="~createTime" --limit=1 --format="value(name)"
    if (-not $job) { throw "stage 2 job 을 찾을 수 없음" }
    Write-Host "→ streaming: $job"
    Run "gcloud ai custom-jobs stream-logs $job --region=$Region"
    Write-Host ""
    Write-Host "✓ Stage 2 종료. 산출물 확인:" -ForegroundColor Green
    Run "gcloud storage ls gs://$Bucket/$Stage2Output/"
}

# --- (8) 최종 어댑터 로컬 다운로드 ---
function Do-Download {
    Step "8. 최종 Stage 2 어댑터 로컬 다운로드"
    $localDir = Join-Path $RepoRoot "outputs\gemma4-qa-stage2-v2"
    New-Item -ItemType Directory -Force -Path $localDir | Out-Null
    Run "gcloud storage cp -r gs://$Bucket/$Stage2Output/* `"$localDir\`""
    Write-Host ""
    Write-Host "✓ 다운로드 완료: $localDir" -ForegroundColor Green
    Write-Host "  → 추론 시 사용:" -ForegroundColor Green
    Write-Host "    base = google/gemma-4-E4B-it" -ForegroundColor Green
    Write-Host "    adapter_path = `"$localDir`"" -ForegroundColor Green
    Write-Host "    device_map = {`"`":0, `"model.vision_tower`":`"cpu`", `"model.audio_tower`":`"cpu`", " -ForegroundColor Green
    Write-Host "                  `"model.embed_vision`":`"cpu`", `"model.embed_audio`":`"cpu`"}" -ForegroundColor Green
}

# --- 디스패치 ---
switch ($Stage) {
    "prep"            { Do-Prep }
    "upload-mind2web" { Do-UploadMind2Web }
    "upload-stage2"   { Do-UploadStage2 }
    "submit-stage1"   { Do-SubmitStage1 }
    "watch-stage1"    { Do-WatchStage1 }
    "submit-stage2"   { Do-SubmitStage2 }
    "watch-stage2"    { Do-WatchStage2 }
    "download"        { Do-Download }
    "all" {
        Do-Prep
        Do-UploadMind2Web
        Do-UploadStage2
        Do-SubmitStage1
        Do-WatchStage1     # Stage 1 끝까지 블로킹
        Do-SubmitStage2
        Do-WatchStage2     # Stage 2 끝까지 블로킹
        Do-Download
        Write-Host ""
        Write-Host "🎉 전체 파이프라인 완료" -ForegroundColor Magenta
    }
}

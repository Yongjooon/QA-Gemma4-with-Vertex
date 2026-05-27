# v3.2 — post-codex orchestrator
#
# Run AFTER codex batch finishes (all 76 teacher prompts processed).
# Automates: collect-responses + SFT JSONL build + JSONL stats + GCS upload.
#
# Usage:
#   .\v3\scripts\run_post_codex.ps1                # all steps
#   .\v3\scripts\run_post_codex.ps1 -SkipUpload    # skip GCS upload (local only)
#   .\v3\scripts\run_post_codex.ps1 -DryRun        # show plan without execution

param(
    [switch]$DryRun,
    [switch]$SkipUpload,
    [string]$GcsPrefix = "gs://YOUR_GCS_BUCKET/v3"
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path (Join-Path $ScriptDir "..\..")
Set-Location $RepoRoot

function Write-Step($n, $msg) {
    Write-Host "`n==== [$n] $msg ====" -ForegroundColor Cyan
}

function Run-OrDry($desc, $block) {
    Write-Host "  $desc" -ForegroundColor Gray
    if ($DryRun) {
        Write-Host "  (dry-run — skipped)" -ForegroundColor Yellow
        return
    }
    & $block
}

# ──────────────────────────────────────────────
# Step 1: collect-responses
# ──────────────────────────────────────────────
Write-Step 1 "collect-responses → v3/data_teacher/ + v3/data_teacher_rejected/"
$collectOut = ""
Run-OrDry "python v3/scripts/v3_call_teacher.py collect-responses" {
    $script:collectOut = python v3/scripts/v3_call_teacher.py collect-responses 2>&1 | Out-String
    Write-Host $script:collectOut
}

# Parse summary from collect output
if (-not $DryRun) {
    $summaryLine = ($collectOut -split "`n" | Where-Object { $_ -match "Summary: " } | Select-Object -Last 1)
    if ($summaryLine) {
        Write-Host "  Result: $summaryLine" -ForegroundColor Green
    }
}

# ──────────────────────────────────────────────
# Step 2: SFT JSONL build (clean + teacher)
# ──────────────────────────────────────────────
Write-Step 2 "build SFT JSONL with teacher data"
Run-OrDry "python v3/scripts/v3_build_sft_jsonl.py --include-teacher" {
    python v3/scripts/v3_build_sft_jsonl.py --include-teacher
    if ($LASTEXITCODE -ne 0) { throw "SFT JSONL build failed" }
}

# ──────────────────────────────────────────────
# Step 3: JSONL statistics + sanity
# ──────────────────────────────────────────────
Write-Step 3 "JSONL stats + sanity check"
$jsonlDir = Join-Path $RepoRoot "v3\data\sft"
if (-not $DryRun) {
    Get-ChildItem $jsonlDir -Filter "qwen3-stage-a-v1-*.jsonl" | ForEach-Object {
        $lines = (Get-Content $_.FullName | Measure-Object -Line).Lines
        $sizeMB = [Math]::Round($_.Length / 1MB, 1)
        Write-Host ("  {0}: {1,6:N0} rows  {2,5:N1} MB" -f $_.Name, $lines, $sizeMB)
    }
}

# ──────────────────────────────────────────────
# Step 4: DPO pairs check
# ──────────────────────────────────────────────
Write-Step 4 "DPO pairs (Stage C input)"
$dpoFile = Join-Path $RepoRoot "v3\data\dpo\pre_dpo_pairs.jsonl"
if (-not $DryRun -and (Test-Path $dpoFile)) {
    $lines = (Get-Content $dpoFile | Measure-Object -Line).Lines
    $sizeMB = [Math]::Round((Get-Item $dpoFile).Length / 1MB, 1)
    Write-Host ("  pre_dpo_pairs.jsonl: {0,6:N0} pairs  {1,5:N1} MB" -f $lines, $sizeMB)
}

# ──────────────────────────────────────────────
# Step 5: GCS upload (skippable)
# ──────────────────────────────────────────────
if ($SkipUpload) {
    Write-Step 5 "GCS upload — SKIPPED (--SkipUpload)"
} else {
    Write-Step 5 "GCS upload"
    Run-OrDry "gsutil -m cp v3/data/sft/*.jsonl $GcsPrefix/sft/" {
        gsutil -m cp v3/data/sft/qwen3-stage-a-v1-*.jsonl "$GcsPrefix/sft/"
        if ($LASTEXITCODE -ne 0) { throw "gsutil sft upload failed" }
    }
    Run-OrDry "gsutil -m cp v3/data/dpo/*.jsonl $GcsPrefix/dpo/" {
        gsutil -m cp v3/data/dpo/pre_dpo_pairs.jsonl "$GcsPrefix/dpo/"
        if ($LASTEXITCODE -ne 0) { throw "gsutil dpo upload failed" }
    }
}

# ──────────────────────────────────────────────
# Summary + next steps
# ──────────────────────────────────────────────
Write-Host "`n========================================" -ForegroundColor Green
Write-Host "  Post-codex pipeline complete" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps (user):" -ForegroundColor Yellow
Write-Host "  1. Verify Docker image pushed:" -ForegroundColor White
Write-Host "     gcloud artifacts docker images list us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/gemma-training/qwen3-stage-a-v3" -ForegroundColor Gray
Write-Host ""
Write-Host "  2. Launch HP sweep (4 trials in parallel):" -ForegroundColor White
Write-Host "     python v3/scripts/v3_hp_sweep_launch.py" -ForegroundColor Gray
Write-Host ""
Write-Host "  3. After HP sweep completes (~3h), pick best config:" -ForegroundColor White
Write-Host "     python v3/scripts/v3_hp_sweep_select.py" -ForegroundColor Gray
Write-Host ""
Write-Host "  4. Launch Stage A SFT (uses best config):" -ForegroundColor White
Write-Host "     gcloud ai custom-jobs create --region=us-central1 ``" -ForegroundColor Gray
Write-Host "       --display-name=v3-qwen3-stage-a-v1 ``" -ForegroundColor Gray
Write-Host "       --config=v3/scripts/training/vertex_qwen3_stage_a.yaml" -ForegroundColor Gray

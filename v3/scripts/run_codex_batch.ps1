# Phase 2-α — codex CLI batch loop for all teacher prompts.
#
# Iterates over v3/data_teacher_prompts/{site}/{aug_id}.md, pipes each prompt
# through codex.exe (VSCode ChatGPT extension bundle), saves response to
# v3/data_teacher_responses/{site}/{aug_id}.raw.txt.
#
# RESUMABLE: skips prompts whose response file already exists.
#
# Usage:
#   .\v3\scripts\run_codex_batch.ps1                    # process all
#   .\v3\scripts\run_codex_batch.ps1 -DryRun            # show what would run
#   .\v3\scripts\run_codex_batch.ps1 -Limit 5           # only first 5
#   .\v3\scripts\run_codex_batch.ps1 -Site baemin       # only one site
#   .\v3\scripts\run_codex_batch.ps1 -Reasoning medium  # override batch default
#
# Logs to v3/scripts/_codex_batch.log

param(
    [switch]$DryRun,
    [int]$Limit = 0,
    [string]$Site = "",
    [int]$TimeoutSec = 3600,         # v3.2.3: allow slower JSON generation after adaptive caps
    [ValidateSet("low","medium","high","xhigh","")]
    [string]$Reasoning = "low",      # batch-safe default; override when quality needs more reasoning
    [switch]$UseSchema,
    [switch]$UseOutputLastMessage    # v3.2.2: opt-in (may slow some runs)
)

$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path (Join-Path $ScriptDir "..\..")
$PromptDir = Join-Path $RepoRoot "v3\data_teacher_prompts"
$ResponseDir = Join-Path $RepoRoot "v3\data_teacher_responses"
$SchemaPath = Join-Path $RepoRoot "v3\docs\suite_schema.json"
$LogPath = Join-Path $ScriptDir "_codex_batch.log"

# Find codex.exe automatically (latest version)
$CodexCandidates = Get-ChildItem "$env:USERPROFILE\.vscode\extensions" -Filter "openai.chatgpt-*-win32-x64" -Directory -ErrorAction SilentlyContinue |
    Sort-Object Name -Descending
if (-not $CodexCandidates) {
    Write-Error "codex.exe not found. VSCode ChatGPT extension required."
    exit 1
}
$CodexExe = Join-Path $CodexCandidates[0].FullName "bin\windows-x86_64\codex.exe"
if (-not (Test-Path $CodexExe)) {
    Write-Error "codex.exe missing at $CodexExe"
    exit 1
}
Write-Host "codex: $CodexExe" -ForegroundColor Cyan

function Get-AdaptivePromptStats {
    param([string]$Prompt)

    $stats = [PSCustomObject]@{
        OriginalTarget = 0
        AdaptiveTarget = 0
        PageCount = 0
        CandidateCount = 0
        EligibleCandidateCount = 0
        PatternCount = 0
        Reason = ""
    }

    $targetMatch = [regex]::Match($Prompt, '"scenario_target_count"\s*:\s*(\d+)')
    if ($targetMatch.Success) {
        $stats.OriginalTarget = [int]$targetMatch.Groups[1].Value
    }

    $analysisMatch = [regex]::Match(
        $Prompt,
        "(?s)\[ANALYSIS-SUMMARY\]\s*(.*?)\r?\n\r?\n\[QUALITY-GUARDS\]"
    )
    if ($analysisMatch.Success) {
        try {
            $analysis = $analysisMatch.Groups[1].Value.Trim() | ConvertFrom-Json
            $pages = @($analysis.pages)
            $stats.PageCount = $pages.Count
            $patterns = @{}
            foreach ($page in $pages) {
                foreach ($cand in @($page.cands)) {
                    $stats.CandidateCount += 1
                    if ($cand.p) {
                        $patterns[$cand.p] = $true
                    }
                    if ($cand.e -eq 1 -or $cand.autoScenarioEligible -eq $true) {
                        $stats.EligibleCandidateCount += 1
                    }
                }
            }
            $stats.PatternCount = $patterns.Count
        }
        catch {
            return $stats
        }
    }

    if ($stats.OriginalTarget -lt 80 -or $stats.PageCount -le 0) {
        return $stats
    }

    $cap = [Math]::Max(
        30,
        [Math]::Min(
            120,
            $stats.EligibleCandidateCount + ($stats.PageCount * 3) + $stats.PatternCount
        )
    )

    if ($stats.PageCount -le 1 -or $stats.EligibleCandidateCount -le 15) {
        $stats.Reason = "thin_input"
    }
    elseif ($cap -lt $stats.OriginalTarget) {
        $stats.Reason = "limited_grounded_surface"
    }

    if ($cap -gt 0 -and $cap -lt $stats.OriginalTarget) {
        $stats.AdaptiveTarget = $cap
    }

    return $stats
}

function ConvertTo-AdaptivePrompt {
    param(
        [string]$Prompt,
        [object]$Stats
    )

    if ($Stats.AdaptiveTarget -le 0) {
        return $Prompt
    }

    $maxTarget = [int]$Stats.AdaptiveTarget
    $minTarget = Get-MinScenarioCount -Target $maxTarget -Stats $Stats
    $updated = $Prompt -replace '"scenario_target_count"\s*:\s*\d+', "`"scenario_target_count`": $maxTarget"
    $updated = $updated -replace 'Target\s+100-150\s+scenarios\.', "Target $minTarget-$maxTarget scenarios."

    $override = @"

[BATCH-ADAPTIVE-CAP]
Original target: $($Stats.OriginalTarget) scenarios.
Available analysis: $($Stats.PageCount) page(s), $($Stats.EligibleCandidateCount) eligible action candidate(s), $($Stats.PatternCount) interaction pattern(s), $($Stats.CandidateCount) total candidate(s).
Adjusted target: $minTarget-$maxTarget scenarios.
Do not pad with duplicates or invented nodeIds. Produce only distinct, high-value scenarios that can be grounded in the provided ANALYSIS-SUMMARY.
"@

    return ($updated + $override)
}

function Get-EffectiveScenarioTarget {
    param([object]$Stats)

    if ($Stats.AdaptiveTarget -gt 0) {
        return [int]$Stats.AdaptiveTarget
    }
    if ($Stats.OriginalTarget -gt 0) {
        return [int]$Stats.OriginalTarget
    }
    return 120
}

function Get-MinScenarioCount {
    param(
        [int]$Target,
        [object]$Stats = $null
    )

    if ($null -ne $Stats -and $Stats.AdaptiveTarget -gt 0) {
        return [Math]::Max(8, [Math]::Floor($Target * 0.55))
    }

    if ($Target -ge 120) {
        return 100
    }
    return [Math]::Max(1, [Math]::Floor($Target * 0.75))
}

function Get-ScenarioCountFromRawText {
    param([string]$Raw)

    if ([string]::IsNullOrWhiteSpace($Raw)) {
        return 0
    }

    $candidate = $Raw.Trim()
    if (-not $candidate.StartsWith("{")) {
        $firstBrace = $candidate.IndexOf("{")
        $lastBrace = $candidate.LastIndexOf("}")
        if ($firstBrace -ge 0 -and $lastBrace -gt $firstBrace) {
            $candidate = $candidate.Substring($firstBrace, $lastBrace - $firstBrace + 1)
        }
    }

    try {
        $json = $candidate | ConvertFrom-Json
        if ($null -ne $json.scenarios) {
            return @($json.scenarios).Count
        }
        if ($null -ne $json.suite -and $null -ne $json.suite.scenarios) {
            return @($json.suite.scenarios).Count
        }
    }
    catch {
        return 0
    }

    return 0
}

function Get-CodexUsageLimitMessage {
    param([string]$Text)

    if ([string]::IsNullOrWhiteSpace($Text)) {
        return ""
    }

    $match = [regex]::Match(
        $Text,
        "(?im)^ERROR:\s+You've hit your usage limit\..*$"
    )
    if ($match.Success) {
        return $match.Value.Trim()
    }

    if ($Text -match "You've hit your usage limit") {
        return "ERROR: You've hit your usage limit."
    }

    return ""
}

# Collect prompts
$prompts = Get-ChildItem $PromptDir -Filter "*.md" -Recurse
if ($Site) {
    $prompts = $prompts | Where-Object { $_.Directory.Name -eq $Site }
}

# Filter out already-completed
$pending = @()
$skipped = 0
$redoInsufficient = 0
foreach ($p in $prompts) {
    $site = $p.Directory.Name
    $augId = $p.BaseName
    $respPath = Join-Path $ResponseDir "$site\$augId.raw.txt"
    $promptForStats = Get-Content -LiteralPath $p.FullName -Raw -Encoding UTF8
    $promptStatsForSkip = Get-AdaptivePromptStats -Prompt $promptForStats
    $targetForSkip = Get-EffectiveScenarioTarget -Stats $promptStatsForSkip
    $minForSkip = Get-MinScenarioCount -Target $targetForSkip -Stats $promptStatsForSkip
    $existingCount = 0

    if ((Test-Path $respPath) -and (Get-Item $respPath).Length -gt 100) {
        $existingRaw = Get-Content -LiteralPath $respPath -Raw -Encoding UTF8
        $existingCount = Get-ScenarioCountFromRawText -Raw $existingRaw
        if ($existingCount -ge $minForSkip) {
            $skipped += 1
            continue
        }
        $redoInsufficient += 1
    }
    $pending += [PSCustomObject]@{
        Site = $site
        AugId = $augId
        PromptPath = $p.FullName
        ResponsePath = $respPath
        Target = $targetForSkip
        MinScenarios = $minForSkip
        ExistingScenarios = $existingCount
    }
}

if ($Limit -gt 0 -and $pending.Count -gt $Limit) {
    $pending = $pending[0..($Limit - 1)]
}

Write-Host "Found $($prompts.Count) prompts, $skipped already done, $redoInsufficient insufficient, $($pending.Count) pending" -ForegroundColor Yellow

if ($DryRun) {
    Write-Host "`nDry run — would process:" -ForegroundColor Yellow
    $pending | Select-Object -First 10 Site, AugId, ExistingScenarios, MinScenarios, Target | Format-Table -AutoSize
    if ($pending.Count -gt 10) {
        Write-Host "  … and $($pending.Count - 10) more"
    }
    exit 0
}

# Process each
$startTime = Get-Date
$ok = 0
$failed = 0
$i = 0
$stopForUsageLimit = $false

Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value "`n==== Batch started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') — $($pending.Count) prompts ===="
Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value "[config] reasoning=$Reasoning timeout=${TimeoutSec}s"

foreach ($item in $pending) {
    $i += 1
    $elapsed = (Get-Date) - $startTime
    $rate = if ($i -gt 1) { $elapsed.TotalSeconds / ($i - 1) } else { 0 }
    $eta = if ($rate -gt 0) { [TimeSpan]::FromSeconds($rate * ($pending.Count - $i + 1)) } else { [TimeSpan]::Zero }

    Write-Host ("[{0}/{1}] {2}/{3}  elapsed {4:hh\:mm\:ss}  ETA {5:hh\:mm\:ss}" -f `
        $i, $pending.Count, $item.Site, $item.AugId, $elapsed, $eta) -ForegroundColor Cyan

    # Ensure response dir exists
    $respDir = Split-Path $item.ResponsePath
    New-Item -ItemType Directory -Force -Path $respDir | Out-Null

    try {
        # Read prompt
        $prompt = Get-Content -LiteralPath $item.PromptPath -Raw -Encoding UTF8
        $promptStats = Get-AdaptivePromptStats -Prompt $prompt
        $effectiveTarget = Get-EffectiveScenarioTarget -Stats $promptStats
        $minScenarios = Get-MinScenarioCount -Target $effectiveTarget -Stats $promptStats
        if ($promptStats.AdaptiveTarget -gt 0) {
            $prompt = ConvertTo-AdaptivePrompt -Prompt $prompt -Stats $promptStats
            $adaptMsg = "[adapt] $($item.Site)/$($item.AugId) target $($promptStats.OriginalTarget)->$($promptStats.AdaptiveTarget) min=$minScenarios pages=$($promptStats.PageCount) eligible=$($promptStats.EligibleCandidateCount) patterns=$($promptStats.PatternCount) reason=$($promptStats.Reason)"
            Write-Host "  $adaptMsg" -ForegroundColor Yellow
            Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value $adaptMsg
        }

        # v3.2.2: simplified reasoning override for predictable batch cost.
        # Optional flags are opt-in (--UseSchema / --UseOutputLastMessage).
        $codexArgs = @(
            "--ask-for-approval", "never",
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox", "read-only",
            "--cd", "`"$RepoRoot`""
        )
        if ($Reasoning -ne "") {
            # CLI-level override (may or may not work depending on codex build).
            $codexArgs += @("-c", "model_reasoning_effort=`"$Reasoning`"")
        }
        if ($UseOutputLastMessage) {
            $cleanPath = $item.ResponsePath -replace "\.raw\.txt$", ".clean.txt"
            $codexArgs += @("--output-last-message", "`"$cleanPath`"")
        }
        if ($UseSchema -and (Test-Path $SchemaPath)) {
            $codexArgs += @("--output-schema", "`"$SchemaPath`"")
        }
        $codexArgs += "-"

        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $CodexExe
        $psi.Arguments = $codexArgs -join " "
        $psi.RedirectStandardInput = $true
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.UseShellExecute = $false
        $utf8NoBom = [System.Text.UTF8Encoding]::new($false)
        foreach ($encodingProp in @("StandardInputEncoding", "StandardOutputEncoding", "StandardErrorEncoding")) {
            $propInfo = $psi.GetType().GetProperty($encodingProp)
            if ($null -ne $propInfo) {
                $propInfo.SetValue($psi, $utf8NoBom, $null)
            }
        }

        $proc = New-Object System.Diagnostics.Process
        $proc.StartInfo = $psi
        [void]$proc.Start()

        $promptBytes = $utf8NoBom.GetBytes($prompt)
        $proc.StandardInput.BaseStream.Write($promptBytes, 0, $promptBytes.Length)
        $proc.StandardInput.BaseStream.Flush()
        $proc.StandardInput.Close()

        $stdoutStream = New-Object System.IO.MemoryStream
        $stderrStream = New-Object System.IO.MemoryStream
        $stdoutTask = $proc.StandardOutput.BaseStream.CopyToAsync($stdoutStream)
        $stderrTask = $proc.StandardError.BaseStream.CopyToAsync($stderrStream)

        $timedOut = $false
        if (-not $proc.WaitForExit($TimeoutSec * 1000)) {
            $timedOut = $true
            $proc.Kill()
        }

        [void]$stdoutTask.GetAwaiter().GetResult()
        [void]$stderrTask.GetAwaiter().GetResult()
        $stdout = $utf8NoBom.GetString($stdoutStream.ToArray())
        $stderr = $utf8NoBom.GetString($stderrStream.ToArray())

        if ($timedOut) {
            $partialPath = $item.ResponsePath -replace "\.raw\.txt$", ".partial.txt"
            $stderrPath = $item.ResponsePath -replace "\.raw\.txt$", ".err.txt"
            if ($stdout.Length -gt 0) {
                Set-Content -LiteralPath $partialPath -Value $stdout -Encoding UTF8 -NoNewline
            }
            if ($stderr.Length -gt 0) {
                Set-Content -LiteralPath $stderrPath -Value $stderr -Encoding UTF8 -NoNewline
            }
            throw "timeout after ${TimeoutSec}s"
        }

        if ($proc.ExitCode -ne 0) {
            $partialPath = $item.ResponsePath -replace "\.raw\.txt$", ".partial.txt"
            $stderrPath = $item.ResponsePath -replace "\.raw\.txt$", ".err.txt"
            if ($stdout.Length -gt 0) {
                Set-Content -LiteralPath $partialPath -Value $stdout -Encoding UTF8 -NoNewline
            }
            if ($stderr.Length -gt 0) {
                Set-Content -LiteralPath $stderrPath -Value $stderr -Encoding UTF8 -NoNewline
            }
            $usageLimitMessage = Get-CodexUsageLimitMessage -Text $stderr
            if ($usageLimitMessage) {
                $stopForUsageLimit = $true
                throw "codex usage limit: $usageLimitMessage"
            }
            throw "codex exit $($proc.ExitCode): $($stderr.Substring(0, [Math]::Min(300, $stderr.Length)))"
        }

        # Save raw output
        $scenarioCount = Get-ScenarioCountFromRawText -Raw $stdout
        Set-Content -LiteralPath $item.ResponsePath -Value $stdout -Encoding UTF8 -NoNewline
        if ($scenarioCount -lt $minScenarios) {
            throw "insufficient scenarios: got=$scenarioCount min=$minScenarios target=$effectiveTarget"
        }
        $ok += 1
        Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value "[ok] $($item.Site)/$($item.AugId)  $($stdout.Length) chars  scenarios=$scenarioCount target=$effectiveTarget min=$minScenarios"
    }
    catch {
        $failed += 1
        $msg = $_.Exception.Message
        Write-Host "  FAILED: $msg" -ForegroundColor Red
        Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value "[fail] $($item.Site)/$($item.AugId)  $msg"
        if ($stopForUsageLimit) {
            $remaining = $pending.Count - $i
            $stopMsg = "[stop] usage limit reached; leaving $remaining prompt(s) pending for next run"
            Write-Host "  $stopMsg" -ForegroundColor Yellow
            Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value $stopMsg
            break
        }
    }
}

$total = (Get-Date) - $startTime
Write-Host "`n==== Batch done: $ok ok, $failed failed, $skipped skipped — elapsed $($total.ToString('hh\:mm\:ss')) ====" -ForegroundColor Green
Add-Content -LiteralPath $LogPath -Encoding UTF8 -Value "==== Batch finished: ok=$ok fail=$failed skipped=$skipped elapsed=$total ===="

Write-Host "`nNext step:" -ForegroundColor Yellow
Write-Host "  python v3/scripts/v3_call_teacher.py collect-responses"

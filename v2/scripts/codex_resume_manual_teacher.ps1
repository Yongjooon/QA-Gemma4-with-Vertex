$ErrorActionPreference = "Stop"

$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path -LiteralPath (Join-Path $ScriptDir "..\..")
$PromptPath = Join-Path $RepoRoot "v2\docs\codex_resume_prompt.md"
$LogDir = Join-Path $RepoRoot "v2\data\teacher_outputs\codex\_resume_logs"
$StatePath = Join-Path $RepoRoot "v2\data\teacher_outputs\codex\_manual_resume_state.md"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$CodexExe = "c:\Users\SSAFY\.vscode\extensions\openai.chatgpt-26.5422.62136-win32-x64\bin\windows-x86_64\codex.exe"
if (-not (Test-Path -LiteralPath $CodexExe)) {
    $cmd = Get-Command codex -ErrorAction Stop
    $CodexExe = $cmd.Source
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$LogPath = Join-Path $LogDir "resume_$stamp.log"

Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value ""
Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value "## Scheduled resume $stamp"
Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value "- status: starting"
Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value "- log: $LogPath"

Push-Location $RepoRoot
try {
    $prompt = Get-Content -LiteralPath $PromptPath -Raw -Encoding UTF8
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $prompt | & $CodexExe --ask-for-approval never exec --ephemeral --cd $RepoRoot --sandbox workspace-write - 2>&1 |
        ForEach-Object { $_.ToString() } |
        Tee-Object -FilePath $LogPath -Append
    $exitCode = $LASTEXITCODE
    $ErrorActionPreference = $previousErrorActionPreference
    Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value "- status: finished exitCode=$exitCode"
    exit $exitCode
}
catch {
    Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value "- status: failed"
    Add-Content -LiteralPath $StatePath -Encoding UTF8 -Value "- error: $($_.Exception.Message)"
    throw
}
finally {
    Pop-Location
}

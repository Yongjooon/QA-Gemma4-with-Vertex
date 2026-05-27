param(
  [int]$TimeoutSec = 1200,
  [ValidateSet("low","medium","high","xhigh","")]
  [string]$Reasoning = "low"
)

$ErrorActionPreference = "Continue"
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..")).Path
$launchLog = Join-Path $repo "v3\scripts\_codex_batch_launcher.log"

function Write-LaunchLog {
  param([string]$Message)
  $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
  Add-Content -LiteralPath $launchLog -Value $line -Encoding UTF8
}

Write-LaunchLog "launcher started; waiting before codex cleanup"
Start-Sleep -Seconds 3

$codexProcs = Get-Process codex -ErrorAction SilentlyContinue
if ($codexProcs) {
  Write-LaunchLog ("stopping codex processes: " + (($codexProcs | Select-Object -ExpandProperty Id) -join ","))
  $codexProcs | Stop-Process -Force
} else {
  Write-LaunchLog "no codex processes found before batch"
}

Set-Location -LiteralPath $repo
Write-LaunchLog "starting run_codex_batch.ps1 TimeoutSec=$TimeoutSec Reasoning=$Reasoning"

$batchArgs = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "v3\scripts\run_codex_batch.ps1", "-TimeoutSec", $TimeoutSec)
if ($Reasoning -ne "") {
  $batchArgs += @("-Reasoning", $Reasoning)
}

& powershell.exe @batchArgs
$exitCode = $LASTEXITCODE

Write-LaunchLog "batch exited code=$exitCode"
exit $exitCode

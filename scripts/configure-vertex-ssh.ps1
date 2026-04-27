param(
    [Parameter(Mandatory = $true)]
    [string] $ProjectId,

    [Parameter(Mandatory = $true)]
    [string] $Zone,

    [Parameter(Mandatory = $true)]
    [string] $InstanceName,

    [string] $HostAlias = "vertex-workbench"
)

$ErrorActionPreference = "Stop"

$gcloud = Get-Command gcloud.cmd -ErrorAction SilentlyContinue
if (-not $gcloud) {
    $localGcloud = Join-Path $env:LOCALAPPDATA "Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    if (Test-Path $localGcloud) {
        $env:Path = "$(Split-Path $localGcloud);$env:Path"
    }
    else {
        throw "gcloud was not found. Install Google Cloud CLI and restart VS Code."
    }
}

$sshDir = Join-Path $HOME ".ssh"
$sshConfig = Join-Path $sshDir "config"
New-Item -ItemType Directory -Force -Path $sshDir | Out-Null

$proxyCommand = "gcloud.cmd compute start-iap-tunnel $InstanceName 22 --listen-on-stdin --project $ProjectId --zone $Zone"
$block = @"

Host $HostAlias
    HostName $InstanceName
    User $env:USERNAME
    ProxyCommand $proxyCommand
    IdentityFile ~/.ssh/google_compute_engine
    IdentitiesOnly yes
    CheckHostIP no

"@

if (Test-Path $sshConfig) {
    $existing = Get-Content -Raw -Path $sshConfig
    $pattern = "(?ms)^Host\s+$([regex]::Escape($HostAlias))\s.*?(?=^Host\s|\z)"
    if ($existing -match $pattern) {
        $updated = [regex]::Replace($existing, $pattern, $block.TrimStart())
    }
    else {
        $updated = $existing.TrimEnd() + $block
    }
    Set-Content -Path $sshConfig -Value $updated -Encoding ascii
}
else {
    Set-Content -Path $sshConfig -Value $block.TrimStart() -Encoding ascii
}

Write-Host "Wrote SSH host '$HostAlias' to $sshConfig"
Write-Host "In VS Code, run: Remote-SSH: Connect to Host... -> $HostAlias"

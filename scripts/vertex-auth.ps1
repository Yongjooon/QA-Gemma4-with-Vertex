$ErrorActionPreference = "Stop"

$gcloud = Get-Command gcloud.cmd -ErrorAction SilentlyContinue
if (-not $gcloud) {
    $localGcloud = Join-Path $env:LOCALAPPDATA "Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    if (Test-Path $localGcloud) {
        $env:Path = "$(Split-Path $localGcloud);$env:Path"
    }
    else {
        throw "gcloud was not found. Install Google Cloud CLI first."
    }
}

gcloud.cmd init
gcloud.cmd auth application-default login
gcloud.cmd auth list
gcloud.cmd config list

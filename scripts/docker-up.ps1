$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$dockerBin = "C:\Program Files\Docker\Docker\resources\bin"
$dockerDesktop = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
$env:PATH = "$dockerBin;$env:PATH"

if (-not (Get-Process -Name "Docker Desktop" -ErrorAction SilentlyContinue)) {
  Start-Process -FilePath $dockerDesktop -WindowStyle Hidden
}

$ready = $false
for ($attempt = 0; $attempt -lt 60; $attempt += 1) {
  docker info *> $null
  if ($LASTEXITCODE -eq 0) {
    $ready = $true
    break
  }
  Start-Sleep -Seconds 2
}
if (-not $ready) {
  throw "Docker engine did not become ready within 120 seconds."
}

docker compose -f (Join-Path $projectRoot "infra\docker-compose.yml") up -d --build
if ($LASTEXITCODE -ne 0) {
  throw "Docker Compose startup failed."
}

Write-Host "Web:   http://127.0.0.1:4173"
Write-Host "API:   http://127.0.0.1:8000/docs"

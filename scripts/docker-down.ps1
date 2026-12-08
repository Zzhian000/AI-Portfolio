$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$env:PATH = "C:\Program Files\Docker\Docker\resources\bin;$env:PATH"
docker compose -f (Join-Path $projectRoot "infra\docker-compose.yml") down
if ($LASTEXITCODE -ne 0) {
  throw "Docker Compose shutdown failed."
}

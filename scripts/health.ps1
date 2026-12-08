$ErrorActionPreference = "Stop"

$live = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health/live" -TimeoutSec 5
$ready = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health/ready" -TimeoutSec 5

[pscustomobject]@{
  Live = $live.status
  Ready = $ready.status
  ApiVersion = $ready.api_version
} | Format-List

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $projectRoot "runtime"
$backendDir = Join-Path $projectRoot "backend"
$frontendDir = Join-Path $projectRoot "frontend"
$backendPython = Join-Path $backendDir ".venv\Scripts\python.exe"
$backendLog = Join-Path $runtimeDir "backend.log"
$backendErrorLog = Join-Path $runtimeDir "backend-error.log"
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null

if (-not (Test-Path -LiteralPath $backendPython)) {
  python -m venv (Join-Path $backendDir ".venv")
}

Push-Location $backendDir
try {
  & $backendPython -c "import fastapi, sqlalchemy, career_algorithm" 2>$null
  if ($LASTEXITCODE -ne 0) {
    & $backendPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
      throw "Backend dependency installation failed."
    }
  }
}
finally {
  Pop-Location
}

if (-not (Test-Path -LiteralPath (Join-Path $frontendDir "node_modules"))) {
  npm --prefix $frontendDir install
}

$env:APP_ENV = "development"
$env:APP_BASE_URL = "http://localhost:5173"
$env:ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
$env:DATABASE_URL = "sqlite:///./runtime/career-agent.db"
$env:DEV_OTP = "246810"
$env:INVITE_CODE = "LOCAL-BETA"
$env:PYTHONPATH = "$projectRoot\packages\algorithm\src;$projectRoot\backend;$projectRoot"

$backend = Start-Process `
  -FilePath $backendPython `
  -ArgumentList @("-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", "8000") `
  -WorkingDirectory $projectRoot `
  -WindowStyle Hidden `
  -PassThru `
  -RedirectStandardOutput $backendLog `
  -RedirectStandardError $backendErrorLog

try {
  Write-Host "API:      http://127.0.0.1:8000"
  Write-Host "Swagger:  http://127.0.0.1:8000/docs"
  Write-Host "Web:      http://127.0.0.1:5173"
  Write-Host "Dev OTP:  246810 | Invite: LOCAL-BETA"
  Write-Host "Backend log: $backendLog"
  npm --prefix $frontendDir run dev -- --host 127.0.0.1
}
finally {
  if (-not $backend.HasExited) {
    Stop-Process -Id $backend.Id -Force
  }
}

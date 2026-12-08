$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$algorithmDir = Join-Path $projectRoot "packages\algorithm"
$backendDir = Join-Path $projectRoot "backend"
$frontendDir = Join-Path $projectRoot "frontend"
$backendPython = Join-Path $backendDir ".venv\Scripts\python.exe"

function Assert-CommandSucceeded([string]$CommandName) {
  if ($LASTEXITCODE -ne 0) {
    throw "$CommandName failed with exit code $LASTEXITCODE."
  }
}

if (-not (Test-Path -LiteralPath $backendPython)) {
  throw "Backend environment is missing. Run scripts/dev.ps1 once, or create backend\.venv and install backend\requirements.txt."
}

Push-Location $projectRoot
try {
  python "05_行业库\scripts\validate_industry_library.py" --json
  Assert-CommandSucceeded "Industry library validation"

  Push-Location $algorithmDir
  try {
    & $backendPython -m pytest
    Assert-CommandSucceeded "Algorithm tests"
    & $backendPython -m ruff check .
    Assert-CommandSucceeded "Algorithm lint"
  }
  finally {
    Pop-Location
  }

  Push-Location $backendDir
  try {
    & $backendPython -m pytest
    Assert-CommandSucceeded "Backend tests"
    & $backendPython -m ruff check .
    Assert-CommandSucceeded "Backend lint"
    & $backendPython (Join-Path $projectRoot "scripts\export_openapi.py")
    Assert-CommandSucceeded "OpenAPI export"
  }
  finally {
    Pop-Location
  }

  Push-Location $frontendDir
  try {
    npm run typecheck
    Assert-CommandSucceeded "Frontend typecheck"
    npm test
    Assert-CommandSucceeded "Frontend component tests"
    npm run build
    Assert-CommandSucceeded "Frontend production build"

    $backendProcess = $null
    $existingBackend = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
    if (-not $existingBackend) {
      $env:APP_ENV = "test"
      $env:DATABASE_URL = "sqlite:///./runtime/e2e-$PID.db"
      $env:DEV_OTP = "246810"
      $env:INVITE_CODE = "LOCAL-BETA"
      $env:PYTHONPATH = "$projectRoot\packages\algorithm\src;$projectRoot"
      New-Item -ItemType Directory -Path (Join-Path $projectRoot "runtime") -Force | Out-Null
      $backendProcess = Start-Process `
        -FilePath $backendPython `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", "8000") `
        -WorkingDirectory $projectRoot `
        -WindowStyle Hidden `
        -PassThru `
        -RedirectStandardOutput (Join-Path $projectRoot "runtime\e2e-backend.log") `
        -RedirectStandardError (Join-Path $projectRoot "runtime\e2e-backend-error.log")
      $ready = $false
      for ($attempt = 0; $attempt -lt 30; $attempt += 1) {
        try {
          $response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health/ready" -TimeoutSec 2
          if ($response.status -eq "ready") {
            $ready = $true
            break
          }
        }
        catch {
          Start-Sleep -Milliseconds 500
        }
      }
      if (-not $ready) {
        throw "Local E2E backend did not become ready."
      }
    }

    try {
      npm run test:e2e
      Assert-CommandSucceeded "Playwright end-to-end tests"
    }
    finally {
      if ($backendProcess -and -not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -Force
      }
    }
  }
  finally {
    Pop-Location
  }
}
finally {
  Pop-Location
}

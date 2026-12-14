<#
  Builds and starts the whole Project 2 stack with Docker Compose (project name "p2"):
    p2-mlflow   MLflow tracking server + model registry  http://127.0.0.1:5002
    p2-mailpit  local SMTP server + web inbox             http://127.0.0.1:8025
    p2-jenkins  Jenkins with the multibranch job          http://127.0.0.1:8092
  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_stack.ps1
#>
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
Push-Location $project
try {
    cmd /c "docker compose up -d --quiet-build --quiet-pull 2>&1"
    if ($LASTEXITCODE) { throw 'docker compose up failed' }
    foreach ($svc in @(@{n='MLflow'; u='http://127.0.0.1:5002/health'},
                       @{n='Mailpit'; u='http://127.0.0.1:8025/readyz'},
                       @{n='Jenkins'; u='http://127.0.0.1:8092/login'})) {
        $ok = $false
        for ($i = 0; $i -lt 60 -and -not $ok; $i++) {
            try { $ok = (Invoke-WebRequest -UseBasicParsing $svc.u -TimeoutSec 5).StatusCode -eq 200 } catch { Start-Sleep 3 }
        }
        Write-Host ("{0,-8} {1}  {2}" -f $svc.n, $(if ($ok) { 'UP  ' } else { 'DOWN' }), ($svc.u -replace '/(health|readyz|login)$', ''))
    }
} finally { Pop-Location }

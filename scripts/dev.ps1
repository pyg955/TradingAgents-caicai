param(
    [ValidateSet('start', 'stop')]
    [string]$Action = 'start'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$ports = @(8000, 3000)

function Stop-DevServers {
    foreach ($port in $ports) {
        $connections = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
        $processIds = $connections | Select-Object -ExpandProperty OwningProcess -Unique

        foreach ($processId in $processIds) {
            Stop-Process -Id $processId -Force
            Write-Host "Stopped process $processId on port $port"
        }
    }
}

if ($Action -eq 'stop') {
    Stop-DevServers
    exit 0
}

Stop-DevServers

$python = Join-Path $root '.venv\Scripts\python.exe'
$frontend = Join-Path $root 'frontend'

if (-not (Test-Path $python)) {
    throw "Python virtual environment not found: $python"
}

if (-not (Test-Path (Join-Path $frontend 'package.json'))) {
    throw "Frontend directory not found: $frontend"
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw 'npm was not found. Install Node.js and try again.'
}

$logs = Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null

$backendLog = Join-Path $logs 'backend.log'
$frontendLog = Join-Path $logs 'frontend.log'
Clear-Content -Path $backendLog -ErrorAction SilentlyContinue
Clear-Content -Path $frontendLog -ErrorAction SilentlyContinue

$backendCommand = "set PYTHONUTF8=1&& set PYTHONIOENCODING=utf-8&& `"$python`" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > `"$backendLog`" 2>&1"
$frontendCommand = "npm run dev -- --host 0.0.0.0 > `"$frontendLog`" 2>&1"
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $backendCommand -WorkingDirectory $root -WindowStyle Hidden
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $frontendCommand -WorkingDirectory $frontend -WindowStyle Hidden

Write-Host 'Starting frontend and backend in the background:'
Write-Host '  Frontend: http://localhost:3000'
Write-Host '  Backend:  http://localhost:8000'
Write-Host "  Backend log:  $backendLog"
Write-Host "  Frontend log: $frontendLog"

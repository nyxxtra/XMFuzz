param(
    [switch]$FrontendOnly,
    [switch]$BackendOnly
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendRoot = Join-Path $projectRoot "frontend"

function Resolve-Python {
    if (Get-Command python -ErrorAction SilentlyContinue) { return "python" }
    if (Get-Command py -ErrorAction SilentlyContinue) { return "py -3" }
    throw "Python executable not found in PATH."
}

function Resolve-Npm {
    if (Get-Command npm -ErrorAction SilentlyContinue) { return "npm" }
    throw "npm was not found in PATH."
}

if (-not $FrontendOnly) {
    $pythonCmd = Resolve-Python
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$projectRoot'; $pythonCmd -m uvicorn api.app:app --host 127.0.0.1 --port 8000 --reload"
}

if (-not $BackendOnly) {
    $npmCmd = Resolve-Npm
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$frontendRoot'; $npmCmd install; $npmCmd run dev -- --host 127.0.0.1 --port 5173"
}

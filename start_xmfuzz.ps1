param(
    [string]$Model = "mistral",
    [switch]$InstallDeps,
    [switch]$SkipLaunch
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "[XMFuzz+] $Message" -ForegroundColor Cyan
}

function Get-PythonCommand {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        return @("py", "-3")
    }

    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @("python")
    }

    throw "Python was not found in PATH."
}

function Split-Command {
    param([string[]]$CommandParts)

    if ($CommandParts.Length -le 1) {
        return @{
            Executable = $CommandParts[0]
            Arguments  = @()
        }
    }

    return @{
        Executable = $CommandParts[0]
        Arguments  = $CommandParts[1..($CommandParts.Length - 1)]
    }
}

function Test-OllamaReady {
    try {
        $null = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -Method Get -TimeoutSec 2
        return $true
    }
    catch {
        return $false
    }
}

function Wait-OllamaReady {
    param([int]$TimeoutSeconds = 90)

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-OllamaReady) {
            return $true
        }
        Start-Sleep -Seconds 1
    }

    return $false
}

function Ensure-OllamaRunning {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        throw "Ollama CLI was not found in PATH."
    }

    if (Test-OllamaReady) {
        Write-Step "Ollama is already running on http://localhost:11434."
        return
    }

    Write-Step "Starting Ollama server..."
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden | Out-Null

    if (-not (Wait-OllamaReady)) {
        throw "Ollama did not become ready within the timeout window."
    }

    Write-Step "Ollama is ready."
}

function Ensure-ModelAvailable {
    param([string]$RequestedModel)

    Write-Step "Checking whether model '$RequestedModel' is available..."
    $tags = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -Method Get
    $availableModels = @($tags.models | ForEach-Object { $_.name })

    if ($availableModels -contains $RequestedModel) {
        Write-Step "Model '$RequestedModel' is already installed."
        return
    }

    Write-Step "Pulling missing Ollama model '$RequestedModel'..."
    & ollama pull $RequestedModel
}

function Install-Dependencies {
    param([string[]]$PythonCmd)

    Write-Step "Installing Python dependencies from requirements.txt..."
    $cmd = Split-Command -CommandParts $PythonCmd
    & $cmd.Executable @($cmd.Arguments + @("-m", "pip", "install", "-r", "requirements.txt"))
}

function Start-XMFuzz {
    param(
        [string[]]$PythonCmd,
        [string]$RequestedModel
    )

    Write-Step "Launching XMFuzz+ with model '$RequestedModel'..."
    $env:XMFUZZ_OLLAMA_MODEL = $RequestedModel
    $cmd = Split-Command -CommandParts $PythonCmd
    & $cmd.Executable @($cmd.Arguments + @("main.py"))
}

Push-Location $PSScriptRoot

try {
    Write-Step "Preparing environment from $PSScriptRoot"
    $pythonCmd = Get-PythonCommand
    Ensure-OllamaRunning
    Ensure-ModelAvailable -RequestedModel $Model

    if ($InstallDeps) {
        Install-Dependencies -PythonCmd $pythonCmd
    }

    if (-not $SkipLaunch) {
        Start-XMFuzz -PythonCmd $pythonCmd -RequestedModel $Model
    }
    else {
        Write-Step "Startup complete. Skipping XMFuzz+ launch because -SkipLaunch was used."
    }
}
finally {
    Pop-Location
}

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $RepoRoot

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
    }
}

try {
    if (-not (Test-Path ".venv")) {
        Write-Host "[1/4] Creating Python virtual environment (.venv)..."
        Invoke-Checked "python" @("-m", "venv", ".venv")
    }

    $VenvPython = ".venv\Scripts\python.exe"
    $VenvPytest = ".venv\Scripts\pytest.exe"
    $VenvPyInstaller = ".venv\Scripts\pyinstaller.exe"

    Write-Host "[2/4] Installing dependencies and PyInstaller..."
    Invoke-Checked $VenvPython @("-m", "pip", "install", "--upgrade", "pip")
    Invoke-Checked $VenvPython @("-m", "pip", "install", "-r", "requirements-dev.txt", "pyinstaller>=6.10.0")

    Write-Host "[3/4] Running automated test suite (pytest -v -W error)..."
    Invoke-Checked $VenvPytest @("-v", "-W", "error")

    Write-Host "[4/4] Running pyinstaller --clean --noconfirm Arquivista.spec..."
    Invoke-Checked $VenvPyInstaller @("--clean", "--noconfirm", "Arquivista.spec")

    $ExePath = "dist\Arquivista.exe"
    if (-not (Test-Path $ExePath)) {
        throw "Build completed but $ExePath was not found."
    }

    $SizeMB = [Math]::Round((Get-Item $ExePath).Length / 1MB, 2)
    Write-Host "Build succeeded: $ExePath ($SizeMB MB)"
}
finally {
    Pop-Location
}

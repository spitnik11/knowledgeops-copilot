# Runs the included unit tests.

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "Virtual environment not found. Running setup first..."
    & ".\1_setup_venv.ps1"
}

$env:PYTHONPATH = "$ProjectRoot\src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"

# Runs the KnowledgeOps Copilot GUI from the virtual environment.

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "Virtual environment not found. Running setup first..."
    & ".\1_setup_venv.ps1"
}

$env:PYTHONPATH = "$ProjectRoot\src"
.\.venv\Scripts\python.exe .\main.py

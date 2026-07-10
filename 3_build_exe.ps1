# Builds a single-file Windows EXE using PyInstaller.
# Output:
#   dist\KnowledgeOpsCopilot.exe

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "Virtual environment not found. Running setup first..."
    & ".\1_setup_venv.ps1"
}

Write-Host "Cleaning old build folders..."
Remove-Item build, dist, KnowledgeOpsCopilot.spec -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Building KnowledgeOpsCopilot.exe..."
.\.venv\Scripts\python.exe -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "KnowledgeOpsCopilot" `
    --paths ".\src" `
    .\main.py

Write-Host "Copying sample docs next to the EXE for quick demos..."
Copy-Item -Path ".\sample_docs" -Destination ".\dist\sample_docs" -Recurse -Force

Write-Host ""
Write-Host "Build complete. EXE location:"
Write-Host "  $ProjectRoot\dist\KnowledgeOpsCopilot.exe"
Write-Host ""
Write-Host "Run it with:"
Write-Host "  & `"$ProjectRoot\dist\KnowledgeOpsCopilot.exe`""

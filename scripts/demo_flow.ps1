#Requires -Version 5.1
# Record this flow with ScreenToGif / OBS (~60s) for README demo GIF
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

$env:MOCK_LLM = "1"

Write-Host "`n=== Spend Policy Agent Demo ===" -ForegroundColor Cyan

Write-Host "[1/4] Generate synthetic data (if needed)..." -ForegroundColor Yellow
if (-not (Test-Path "data\eval\heldout.json")) {
    python scripts/generate_data.py
}

Write-Host "`n[2/4] Auto-approve a `$47 lunch (EXP-0001)..." -ForegroundColor Yellow
python -m agent EXP-0001 --mock

Write-Host "`n[3/4] Kill mid-run and resume..." -ForegroundColor Yellow
python scripts/demo_kill_resume.py

Write-Host "`n[4/4] Audit trail tail:" -ForegroundColor Yellow
if (Test-Path "eval\results\audit.jsonl") {
    Get-Content "eval\results\audit.jsonl" -Tail 10
}

Write-Host "`nDone — stop recording." -ForegroundColor Green

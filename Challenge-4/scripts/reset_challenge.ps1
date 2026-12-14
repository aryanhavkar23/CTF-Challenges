# BLACK LEDGER - Reset Challenge Database to Initial Deterministic State
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Resetting BLACK LEDGER challenge database..."
& (Join-Path $ProjectRoot "backend\.venv\Scripts\python.exe") (Join-Path $ProjectRoot "database\seeds\seed_data.py")
Write-Host "Reset complete."

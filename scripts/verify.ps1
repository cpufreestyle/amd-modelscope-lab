$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"

python -m compileall -q src tests scripts
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m pytest tests/ -vv --no-header
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python scripts/build_notebook.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python scripts/run_notebook.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "verify: OK"

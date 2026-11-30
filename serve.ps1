# Serve a local workshop site on http://localhost:8766 (default: the newest folder in sites\).
# Open that address in Chrome or Edge; Ctrl+C here stops it.
param([string]$Site)
$sites = Join-Path $PSScriptRoot 'sites'
if (-not $Site) { $Site = (Get-ChildItem $sites -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1).Name }
$dir = Join-Path $sites $Site
Write-Host "Serving $dir on http://localhost:8766"
python -m http.server 8766 --bind 127.0.0.1 --directory $dir

# Point local-workshop\current (what IIS serves) at one folder in sites\ (default: the newest). No administrator needed.
param([string]$Site)
$ErrorActionPreference = 'Stop'
$sites = Join-Path $PSScriptRoot 'sites'
if (-not $Site) { $Site = (Get-ChildItem $sites -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1).Name }
$target = Join-Path $sites $Site
if (-not (Test-Path (Join-Path $target 'index.html'))) { throw "no site at $target" }
$link = Join-Path $PSScriptRoot 'current'
if (Test-Path $link) { (Get-Item $link).Delete() }          # removes the junction only, never the site
New-Item -ItemType Junction -Path $link -Target $target | Out-Null
Write-Host "current -> $target"

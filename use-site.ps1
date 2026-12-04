# Point local-workshop\current (what IIS serves) at one folder in sites\ (default: the newest). No administrator needed.
param([string]$Site)
$ErrorActionPreference = 'Stop'
$sites = Join-Path $PSScriptRoot 'sites'
if (-not $Site) { $Site = (Get-ChildItem $sites -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1).Name }
$target = Join-Path $sites $Site
if (-not (Test-Path (Join-Path $target 'index.html'))) { throw "no site at $target" }
$link = Join-Path $PSScriptRoot 'current'
if (Test-Path $link) {
  # IIS caches files by path and watches the folder the junction used to point at, so a switch alone can leave it
  # serving the old site's copy of a same-named file ("The update release changed"). Touching the old site's files
  # fires those change notifications and drops the cache.
  $old = (Get-Item $link).Target
  if ($old -and (Test-Path $old)) {
    $now = Get-Date
    Get-ChildItem $old -Recurse -File | ForEach-Object { $_.LastWriteTime = $now }
  }
  (Get-Item $link).Delete()                                  # removes the junction only, never the site
}
New-Item -ItemType Junction -Path $link -Target $target | Out-Null
Write-Host "current -> $target"

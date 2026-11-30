# Serve the local workshop from IIS on http://localhost:8766, permanently (run once, as administrator; safe to run again).
# The site points at local-workshop\current, a junction to one folder in sites\. Switch versions later with
# use-site.ps1 (no administrator needed). serve.ps1 still works as a fallback while IIS is stopped.
#Requires -RunAsAdministrator
param([string]$Site = '3.3.1-vp3', [int]$Port = 8766)
$ErrorActionPreference = 'Stop'
$appcmd = "$env:windir\System32\inetsrv\appcmd.exe"
$root = $PSScriptRoot
$name = 'op1-workshop'
$phys = Join-Path $root 'current'

function Invoke-AppCmd {                       # appcmd, stopping with its own message on failure
    $out = & $appcmd @args 2>&1
    if ($LASTEXITCODE) { throw "appcmd $($args -join ' ') failed:`n$($out -join "`n")" }
    $out
}
function Test-AppCmd { & $appcmd @args 2>&1 | Out-Null; -not $LASTEXITCODE }

# 0. serve.ps1's Python server holds the port: stop it (only a python process listening on it)
Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
    $p = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -like 'python*') { Stop-Process -Id $p.Id -Force; Write-Host "stopped serve.ps1's python ($($p.Id))" }
}

# 1. the junction IIS serves
& (Join-Path $root 'use-site.ps1') -Site $Site

# 2. read access for IIS's worker on the workshop folder (read and list only)
icacls $root /grant 'IIS_IUSRS:(OI)(CI)RX' /T /Q | Out-Null

# 3. an app pool with no .NET (static files only), and the site
if (-not (Test-AppCmd list apppool "/name:$name")) { Invoke-AppCmd add apppool "/name:$name" '/managedRuntimeVersion:' | Out-Null }
if (Test-AppCmd list site "/name:$name") { Invoke-AppCmd delete site $name | Out-Null }
Invoke-AppCmd add site "/name:$name" "/bindings:http/*:${Port}:localhost" "/physicalPath:$phys" | Out-Null
Invoke-AppCmd set app "$name/" "/applicationPool:$name" | Out-Null

# 4. file types IIS doesn't serve by default (kept in applicationHost.config, so the sites\ folders stay untouched)
$section = '-section:system.webServer/staticContent'    # quoted: bare, PowerShell takes -section: as a parameter name
$known = (Invoke-AppCmd list config $section) -join "`n"
$types = @{ '.knl' = 'application/octet-stream'; '.opmod' = 'application/octet-stream'; '.sha256' = 'text/plain';
            '.gz' = 'application/gzip'; '.md' = 'text/markdown'; '.py' = 'text/plain'; '.yml' = 'text/yaml';
            '.nojekyll' = 'text/plain'; '.json' = 'application/json'; '.bin' = 'application/octet-stream';
            '.zip' = 'application/zip'; '.svg' = 'image/svg+xml'; '.' = 'text/plain' }
foreach ($ext in $types.Keys) {
    if ($known -notmatch [regex]::Escape("fileExtension=`"$ext`"")) {
        Invoke-AppCmd set config $name $section "/+[fileExtension='$ext',mimeType='$($types[$ext])']" /commit:apphost | Out-Null
    }
}
# 5. no browser caching, so a switched site shows at once
Invoke-AppCmd set config $name $section /clientCache.cacheControlMode:DisableCache /commit:apphost | Out-Null

Test-AppCmd start site $name | Out-Null                # a new site usually starts by itself; this only makes sure
Write-Host "IIS site '$name' serves $phys on http://localhost:$Port"

# Freelander Digital Twin - local web server for Windows (PowerShell 5.1+, no installation needed).
# Serves the project folder on http://localhost:<port>/ and opens the viewer in the default browser.
# Started by START_WINDOWS.bat. Only localhost is bound; only files inside the project folder are served.
param(
    [string]$Root = (Split-Path -Parent $PSScriptRoot),
    [int]$Port = 8314,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$RootFull = [System.IO.Path]::GetFullPath($Root).TrimEnd('\', '/')
$RootPrefix = $RootFull + [System.IO.Path]::DirectorySeparatorChar

$mime = @{
    '.html' = 'text/html; charset=utf-8'; '.htm' = 'text/html; charset=utf-8'
    '.js'   = 'text/javascript; charset=utf-8'; '.mjs' = 'text/javascript; charset=utf-8'
    '.css'  = 'text/css; charset=utf-8'; '.json' = 'application/json; charset=utf-8'
    '.glb'  = 'model/gltf-binary'; '.gltf' = 'model/gltf+json'
    '.png'  = 'image/png'; '.jpg' = 'image/jpeg'; '.jpeg' = 'image/jpeg'; '.svg' = 'image/svg+xml'
    '.txt'  = 'text/plain; charset=utf-8'; '.md' = 'text/plain; charset=utf-8'
    '.step' = 'application/step'; '.stp' = 'application/step'; '.stl' = 'model/stl'
}

$listener = $null
foreach ($p in $Port..($Port + 10)) {
    $candidate = New-Object System.Net.HttpListener
    $candidate.Prefixes.Add("http://localhost:$p/")
    try { $candidate.Start(); $listener = $candidate; $Port = $p; break }
    catch { $candidate.Close() }
}
if (-not $listener) { Write-Host "Nie mozna uruchomic serwera (porty $Port-$($Port + 10) zajete)."; exit 1 }

$url = "http://localhost:$Port/GAME/index.html"
Write-Host "Cyfrowy blizniak Freelander I - serwer lokalny: $url"
Write-Host "Folder projektu: $RootFull"
Write-Host "Zamknij to okno (lub Ctrl+C), aby zatrzymac serwer."
if (-not $NoBrowser) {
    try { Start-Process $url } catch { Write-Host "Otworz recznie w przegladarce: $url" }
}

try {
    while ($listener.IsListening) {
        $pending = $listener.GetContextAsync()
        while (-not $pending.AsyncWaitHandle.WaitOne(250)) { }   # keeps Ctrl+C responsive
        $ctx = $pending.Result
        $res = $ctx.Response
        try {
            $rel = [Uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath).TrimStart('/')
            if ($rel -eq '') { $rel = 'GAME/index.html' }
            $full = [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($RootFull, $rel))
            if (-not $full.StartsWith($RootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
                $res.StatusCode = 403
            }
            elseif (Test-Path -LiteralPath $full -PathType Leaf) {
                $ext = [System.IO.Path]::GetExtension($full).ToLowerInvariant()
                if ($mime.ContainsKey($ext)) { $res.ContentType = $mime[$ext] } else { $res.ContentType = 'application/octet-stream' }
                $res.AddHeader('Cache-Control', 'no-cache')
                $bytes = [System.IO.File]::ReadAllBytes($full)
                $res.ContentLength64 = $bytes.Length
                $res.OutputStream.Write($bytes, 0, $bytes.Length)
            }
            else { $res.StatusCode = 404 }
        }
        catch { try { $res.StatusCode = 500 } catch { } }
        finally { try { $res.OutputStream.Close() } catch { } }
    }
}
finally { $listener.Stop(); $listener.Close() }

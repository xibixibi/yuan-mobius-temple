#requires -Version 7.2
# SurfaceChannelPack/0.2 — source assets from Poly Haven, CC0.
# Default: offline verification only. -Build adds missing outputs. -Download opts in to filling the cache.
[CmdletBinding()]
param([switch]$Build, [switch]$Download)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$source = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$tree = [IO.Path]::GetFullPath((Join-Path $source '..\..'))
$unity = Join-Path $source 'Unity试走工程'
$cache = Join-Path $unity 'Build\MaterialsCache'
$dest = Join-Path $unity 'Assets\Environment\Surfaces'

function Test-SurfacePause {
    foreach ($dir in @($tree, (Split-Path -Parent $tree))) {
        if (Test-Path -LiteralPath (Join-Path $dir '环境暂停.flag')) { throw '环境暂停.flag' }
    }
}

function Get-TextureSource($map) {
    Test-SurfacePause
    if ($map.url -cnotmatch '^https://dl\.polyhaven\.org/file/ph-assets/Textures/(jpg|png)/[12]k/[a-z0-9_]+/([a-z0-9_]+\.(?:jpg|png))$') {
        throw "Unexpected source: $($map.url)"
    }
    $path = Join-Path $cache $Matches[2]
    if (!(Test-Path -LiteralPath $path)) {
        if (!$Download) { throw "Missing Poly Haven cache file: $path" }
        $temp = "$path.$([guid]::NewGuid().ToString('N')).part"
        try {
            & curl.exe --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 2 --max-time 180 --user-agent 'SurfaceChannelPack/0.2' --output $temp $map.url
            if ($LASTEXITCODE -ne 0 -or (Get-FileHash -LiteralPath $temp).Hash -ne $map.sha256) {
                throw "Download / SHA256: $($map.url)"
            }
            Test-SurfacePause
            [IO.File]::Move($temp, $path)
        } finally {
            if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
        }
    }
    if ((Get-FileHash -LiteralPath $path).Hash -ne $map.sha256) { throw "SHA256: $path" }
    return $path
}

Test-SurfacePause
if (!$IsWindows) { throw 'Windows Imaging Component is required.' }
if (!(Test-Path -LiteralPath $unity -PathType Container)) { throw "Project not found: $unity" }
if ($Download) { [void][IO.Directory]::CreateDirectory($cache) }
if ($Build) { [void][IO.Directory]::CreateDirectory($dest) }
Add-Type -AssemblyName PresentationCore
$refs = @('PresentationCore.dll','WindowsBase.dll','System.Xaml.dll') | ForEach-Object { Join-Path $PSHOME $_ }
Add-Type -ReferencedAssemblies ($refs + @('System.Runtime','System.Net.Primitives')) -Path (Join-Path $PSScriptRoot 'SurfacePack.cs')

$items = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'Sources.json') -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
foreach ($item in $items) {
    $name = $item.key
    if ($name -cnotmatch '^[A-Za-z]+$') { throw "Invalid name: $name" }
    $jpg = Join-Path $dest "$($name)_Albedo.jpg"
    $png = Join-Path $dest "$($name)_NRA.png"
    $diff = Get-TextureSource $item.maps.Diffuse
    $normal = Get-TextureSource $item.maps.nor_gl
    $rough = Get-TextureSource $item.maps.Rough
    $ao = if ($item.maps.Contains('AO')) { Get-TextureSource $item.maps.AO } else { '' }
    Test-SurfacePause
    $r = [SurfacePack]::Run($diff,$normal,$rough,$ao,$png,[bool]$Build)
    $bytes = $r.nraBytes + (Get-Item -LiteralPath $diff).Length
    if ($bytes -gt 18000000) { throw "Size limit: $name" }
    Test-SurfacePause
    if ($Build -and !(Test-Path -LiteralPath $jpg)) { [IO.File]::Copy($diff,$jpg,$false) }
    $albedoHash = (Get-FileHash -LiteralPath $jpg).Hash.ToLowerInvariant()
    if ($albedoHash -ne $item.maps.Diffuse.sha256) { throw "Changed albedo: $name" }
    [pscustomobject][ordered]@{
        key = $name
        metres = $item.metres
        pixels = @($r.width, $r.height)
        pairBytes = $bytes
        meanSRGB255 = $r.meanSRGB
        meanNRA255 = $r.meanNRA
        seamRatioRGB = $r.edgeAlbedo
        seamRatioNRA = $r.edgeNRA
        brightestCellDelta = $r.lightPatch
        albedoSha256 = $albedoHash
        nraSha256 = (Get-FileHash -LiteralPath $png).Hash.ToLowerInvariant()
    }
}

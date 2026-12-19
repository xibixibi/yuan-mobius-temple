# 生成完整 Windows 包，在刚解压的副本上运行验收。不会上传、覆盖已有目录或读取玩家存档。
[CmdletBinding()]
param(
    [string]$Stage = (Join-Path $PSScriptRoot ('Build\Delivery\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))),
    [string]$EditorData = "$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Data",
    [ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+-preview\.[0-9]+$')][string]$Version = '0.3.0-preview.1',
    [ValidateRange(0,200)][double]$MaxFrameP95 = 0
)
$ErrorActionPreference = 'Stop'
$root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Stage).TrimEnd('\')
if (Test-Path -LiteralPath $root) { throw '请选择尚未使用的交付目录。' }
$manual = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\试玩_v0.3\开始前请读.txt')).Path
$label = '圆与莫比乌斯环_试玩_v0.3'
$source = Join-Path (Join-Path $root '原包') $label
$archive = Join-Path $root "Yuan-Mobius-Temple-v$Version-Win64.zip"
$test = Join-Path $root '全新目录 复测'
$copy = Join-Path $test $label
$reports = Join-Path $root '验收'
$utf8 = [Text.UTF8Encoding]::new($false)
[IO.Directory]::CreateDirectory($root) | Out-Null
& (Join-Path $PSScriptRoot 'Build-Player.ps1') -Output $source -EditorData $EditorData -CheckEditor
$readme = [IO.File]::ReadAllText($manual).Replace([string][char]13,'').Replace([string][char]10,([char]13+[string][char]10))
[IO.File]::WriteAllText((Join-Path $source '开始前请读.txt'),$readme,[Text.UTF8Encoding]::new($true))
$files = @(Get-ChildItem -LiteralPath $source -File -Force -Recurse)
foreach ($file in $files) {
    if ($file.Extension -in '.log','.meta','.cs','.pdb','.zip','.mp4' -or $file.Name -match '^(moon-v3|settings-v3|test-save)') {
        throw "请勿打包测试或个人文件 $($file.Name)"
    }
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
# 固定顺序和本次版本的归档日期。重复构建不应因文件的复制时间改变 ZIP 校验值。
Add-Type -AssemblyName System.IO.Compression
$names = [string[]]@($files | ForEach-Object { $_.FullName.Substring($source.Length+1) })
[Array]::Sort($names,[StringComparer]::Ordinal)
$stamp = [DateTimeOffset]::new(2026,12,19,0,0,0,[TimeSpan]::Zero)
$zip = [IO.Compression.ZipFile]::Open($archive,[IO.Compression.ZipArchiveMode]::Create,$utf8)
try {
    foreach ($part in $names) {
        $entry = $zip.CreateEntry($label+'/'+$part.Replace('\','/'),[IO.Compression.CompressionLevel]::Optimal)
        $entry.LastWriteTime = $stamp
        $inputFile = [IO.File]::OpenRead((Join-Path $source $part))
        try {
            $outputFile = $entry.Open()
            try { $inputFile.CopyTo($outputFile) } finally { $outputFile.Dispose() }
        } finally { $inputFile.Dispose() }
    }
} finally { $zip.Dispose() }
[IO.Compression.ZipFile]::ExtractToDirectory($archive,$test,$utf8)
$unpacked = @(Get-ChildItem -LiteralPath $test -File -Recurse -Force)
if ($unpacked.Count -ne $files.Count) { throw '解压文件数不一致。' }
$manifest = [Collections.Generic.List[string]]::new()
foreach ($file in $files) {
    $relative = $file.FullName.Substring($source.Length+1)
    $decoded = Get-Item -LiteralPath (Join-Path $copy $relative)
    $first = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    $second = (Get-FileHash -LiteralPath $decoded.FullName -Algorithm SHA256).Hash
    if ($file.Length -ne $decoded.Length -or $first -ne $second) { throw "解压后文件不符 $relative" }
    $manifest.Add($second.ToLowerInvariant()+'  '+$relative.Replace('\','/'))
}
[IO.File]::WriteAllLines((Join-Path $root 'files.sha256'),$manifest,$utf8)
$hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
$checksum = $hash + '  ' + [IO.Path]::GetFileName($archive) + [char]10
[IO.File]::WriteAllText($archive+'.sha256',$checksum,[Text.Encoding]::ASCII)
Write-Output "完整解压 $($files.Count) 个文件，内容逐一相符。"
Write-Output "SHA-256 $hash"
& (Join-Path $PSScriptRoot 'Test-Resilience.ps1') -Player (Join-Path $copy '圆与莫比乌斯环.exe') -Reports (Join-Path $root '故障注入')
& (Join-Path $PSScriptRoot 'Test-Temple.ps1') -Player (Join-Path $copy '圆与莫比乌斯环.exe') -Reports $reports -Graphics -Fallback -Journey -Resolutions @('1280x720','1920x1080','1024x768') -MaxFrameP95 $MaxFrameP95
if (!(Test-Path -LiteralPath (Join-Path $reports 'results.json'))) { throw '缺少验收结果。' }
if ((Get-FileHash -LiteralPath $archive).Hash -ne $hash) { throw '验收期间压缩包发生变化。' }
Write-Output "通过交付验收。$archive"

# 在 v0.2 随附的 Mono Player 副本上构建。复用已有场景、Unity 引擎和渲染资源。
[CmdletBinding()]
param(
    [string]$Output = (Join-Path $PSScriptRoot 'Build\Windows'),
    [string]$EditorData = "$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Data",
    [switch]$ScriptsOnly,
    [switch]$CheckEditor
)
$ErrorActionPreference = 'Stop'
$preview = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\试走_Windows')).Path
$name = '圆与莫比乌斯环'
$baseName = '新地编_试走'
$sourceData = Join-Path $preview ($baseName + '_Data')
$sourceAssemblies = Join-Path $sourceData 'Managed'
$player = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output).TrimEnd('\')
$destinationData = Join-Path $player ($name + '_Data')
$targetAssembly = Join-Path $destinationData 'Managed\Assembly-CSharp.dll'
$compilerDir = Join-Path $EditorData 'DotNetSdk'
$compiler = Get-ChildItem -Path "$compilerDir\sdk\*\Roslyn\bincore\csc.dll" | Sort-Object FullName -Descending | Select-Object -First 1
if (!$compiler) { throw '找不到 Unity 随附的 .NET 编译器，请指定 -EditorData。' }
if ((Get-Item -LiteralPath (Join-Path $sourceData 'data.unity3d')).Length -lt 1MB) { throw '请先在仓库根目录执行 git lfs pull。' }
if (($player + '\').StartsWith($preview + '\', [StringComparison]::OrdinalIgnoreCase) -or
    ($preview + '\').StartsWith($player + '\', [StringComparison]::OrdinalIgnoreCase)) { throw '请用独立的输出目录。' }
if (Test-Path -LiteralPath $player) {
    $existing = Get-ChildItem -LiteralPath $player -Force | Select-Object -First 1
    if ($existing -and !(Test-Path -LiteralPath $targetAssembly)) { throw '请选择空目录或此前由本脚本生成的试玩目录。' }
}
if ($ScriptsOnly -and !(Test-Path -LiteralPath $targetAssembly)) { throw '首次打包请省略 -ScriptsOnly。' }
$build = Join-Path $PSScriptRoot 'Build'
[IO.Directory]::CreateDirectory($build) | Out-Null
$temporary = Join-Path $build 'Assembly-CSharp.dll'
$references = @(Get-ChildItem -LiteralPath $sourceAssemblies -Filter '*.dll' |
    Where-Object { $_.Name -ne 'Assembly-CSharp.dll' } | Sort-Object Name)
$scripts = @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'Assets\Scripts') -Filter '*.cs' -Recurse |
    Sort-Object FullName | ForEach-Object { $_.FullName })
$encoding = [Text.UTF8Encoding]::new($true)
function Invoke-TempleCompiler([string]$Result, [array]$Source, [array]$Libraries, [string]$Defines) {
    $lines = @('-nostdlib+', '-target:library', '-langversion:9.0', '-utf8output', '-deterministic+', '-optimize+',
        ('-define:' + $Defines), ('-pathmap:"{0}=."' -f $PSScriptRoot), ('-out:"{0}"' -f $Result))
    $lines += @($Libraries | ForEach-Object { '-reference:"{0}"' -f $_.FullName })
    $lines += @($Source | ForEach-Object { '"{0}"' -f $_ })
    $response = $Result + '.rsp'
    [IO.File]::WriteAllLines($response, [string[]]$lines, $encoding)
    & (Join-Path $compilerDir 'dotnet.exe') $compiler.FullName '-nologo' '-noconfig' "@$response"
    if ($LASTEXITCODE -ne 0) { throw "编译失败 $Result" }
}
$defines = 'UNITY_STANDALONE_WIN,UNITY_STANDALONE,UNITY_6000_0_OR_NEWER'
Invoke-TempleCompiler $temporary $scripts $references $defines
if ($CheckEditor) {
    # 只检查 C# API 和语法。仍须在有授权的 Unity 编辑器里另外走一遍 FBX 导入与打包。
    $check = Join-Path $build 'EditorCheck'
    [IO.Directory]::CreateDirectory($check) | Out-Null
    $modules = @(Get-ChildItem -LiteralPath (Join-Path $EditorData 'Managed\UnityEngine') -Filter '*.dll')
    $names = $modules.Name
    $libs = $modules + @($references | Where-Object { $_.Name -notin $names })
    $symbols = $defines + ',UNITY_EDITOR,UNITY_EDITOR_WIN'
    $runtime = Join-Path $check 'Assembly-CSharp.dll'
    Invoke-TempleCompiler $runtime $scripts $libs $symbols
    $libs += Get-Item -LiteralPath $runtime
    $editorScripts = @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'Assets\Editor') -Filter '*.cs' -Recurse |
        Sort-Object FullName | ForEach-Object { $_.FullName })
    Invoke-TempleCompiler (Join-Path $check 'Assembly-CSharp-Editor.dll') $editorScripts $libs $symbols
    Write-Output '编辑器 C# 兼容性检查通过。'
}
if (!$ScriptsOnly) {
    [IO.Directory]::CreateDirectory($player) | Out-Null
    [IO.Directory]::CreateDirectory($destinationData) | Out-Null
    foreach ($part in @('MonoBleedingEdge','D3D12','UnityPlayer.dll','UnityCrashHandler64.exe','dstorage.dll','dstoragecore.dll')) {
        Copy-Item -LiteralPath (Join-Path $preview $part) -Recurse -Destination $player -Force
    }
    Copy-Item -LiteralPath (Join-Path $preview ($baseName+'.exe')) -Destination (Join-Path $player ($name+'.exe')) -Force
    Get-ChildItem -LiteralPath $sourceData -Force | Copy-Item -Destination $destinationData -Recurse -Force
}
Copy-Item -LiteralPath $temporary -Destination $targetAssembly -Force
[IO.File]::WriteAllLines((Join-Path $destinationData 'app.info'), [string[]]@('Yuan',$name), [Text.UTF8Encoding]::new($false))
$streaming = Join-Path $PSScriptRoot 'Assets\StreamingAssets'
$media = Join-Path $destinationData 'StreamingAssets'
[IO.Directory]::CreateDirectory($media) | Out-Null
Copy-Item -LiteralPath (Join-Path $streaming 'SentinelWalk.bytes') -Destination $media -Force
$fonts = Join-Path $media 'Fonts'
[IO.Directory]::CreateDirectory($fonts) | Out-Null
foreach ($item in @('NotoSansSC-VF.ttf','OFL.txt','characters.txt')) {
    Copy-Item -LiteralPath (Join-Path $streaming ("Fonts\"+$item)) -Destination $fonts -Force
}
# Git 的 autocrlf 随开发机而异。只规范输出副本中的文本，按字节保留原编码和文件头。
$format = [Text.Encoding]::GetEncoding(28591)
$texts = @((Join-Path $fonts 'OFL.txt'))
if (!$ScriptsOnly) {
    $texts += @((Join-Path $destinationData 'boot.config'),(Join-Path $destinationData 'RuntimeInitializeOnLoads.json'))
    $texts += @(Get-ChildItem -LiteralPath (Join-Path $player 'MonoBleedingEdge\etc\mono') -Recurse -File |
        Where-Object { $_.Name -eq 'config' -or $_.Extension -in '.config','.aspx','.map','.browser','.ini','.xml' } |
        ForEach-Object { $_.FullName })
}
foreach ($file in $texts) {
    $raw = $format.GetString([IO.File]::ReadAllBytes($file))
    $normalized = $raw.Replace(([string][char]13+[char]10),[string][char]10)
    if ($raw.Length -ne $normalized.Length) { [IO.File]::WriteAllBytes($file,$format.GetBytes($normalized)) }
}
if ((Get-FileHash -LiteralPath $targetAssembly).Hash -ne (Get-FileHash -LiteralPath $temporary).Hash) { throw '程序集写入失败。' }
Write-Output "完成 $($scripts.Count) 个脚本。$player\$name.exe"

[CmdletBinding()]
param(
    [string]$Editor = "$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe",
    [switch]$PrepareOnly,
    [switch]$SceneOnly,
    [switch]$Fast
)
$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$models = Join-Path $project '..\..\模型\FBX'
foreach ($fileName in @('整座神殿.fbx', '位置点与路线.fbx')) {
    $source = Get-Item -LiteralPath (Join-Path $models $fileName)
    if ($source.Length -lt 1024) { throw "$fileName 需要先执行 git lfs pull" }
    $destination = Join-Path $project "Assets\新地编\$fileName"
    if (!(Test-Path -LiteralPath $destination) -or
        (Get-FileHash -LiteralPath $source.FullName).Hash -ne (Get-FileHash -LiteralPath $destination).Hash) {
        Copy-Item -LiteralPath $source.FullName -Destination $destination -Force
    }
}
$compiler = Join-Path $project 'Assets\csc.rsp'
[IO.File]::WriteAllText($compiler, ('-pathmap:"{0}=."' -f $project), [Text.UTF8Encoding]::new($false))
if ($PrepareOnly) { return }
if (!(Test-Path -LiteralPath $Editor)) { throw "找不到 Unity。请用 -Editor 指定 Unity.exe 路径。" }
$log = Join-Path $project 'TempleBuild.log'
$method = if ($SceneOnly) { 'LoopBuilder.MakeScene' } else { 'LoopBuilder.Build' }
$options = '-batchmode -quit -projectPath "{0}" -buildTarget Win64 -executeMethod {1} -logFile "{2}"' -f $project, $method, $log
if ($Fast) { $options += ' -templeFast' }
$buildProcess = Start-Process -FilePath $Editor -ArgumentList $options -WindowStyle Hidden -PassThru -Wait
if ($buildProcess.ExitCode -ne 0) {
    Get-Content -LiteralPath $log -Tail 55
    throw "Unity 构建失败，退出码 $($buildProcess.ExitCode)。详见 $log"
}
Get-Content -LiteralPath (Join-Path $project 'build_log.txt') -Tail 2

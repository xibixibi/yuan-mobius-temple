# 用新目录内的隔离副本检查安装损坏与重复启动。不会写入玩家存档。
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Player,
    [string]$Reports = (Join-Path $PSScriptRoot ('Build\Faults\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')))
)
$ErrorActionPreference='Stop'
$game=Get-Item -LiteralPath $Player
if ($game.Name -ne '圆与莫比乌斯环.exe') { throw '请指定 v0.3 玩家程序' }
$src=$game.DirectoryName
$neg=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Reports).TrimEnd('\')
if (($neg+'\').StartsWith(($src+'\'),[StringComparison]::OrdinalIgnoreCase)) { throw '请在玩家目录之外验收' }
if (Test-Path -LiteralPath $neg) {throw '请设置新的隔离测试目录'}
$dest = Join-Path $neg 'Player'
$data = '圆与莫比乌斯环_Data'
[IO.Directory]::CreateDirectory((Join-Path $dest ($data+'\StreamingAssets'))) | Out-Null
foreach ($item in @('圆与莫比乌斯环.exe','MonoBleedingEdge','D3D12','UnityPlayer.dll','UnityCrashHandler64.exe','dstorage.dll','dstoragecore.dll')) {
    Copy-Item -LiteralPath (Join-Path $src $item) -Destination $dest -Recurse
}
Get-ChildItem -LiteralPath (Join-Path $src $data) | Where-Object Name -ne 'StreamingAssets' | Copy-Item -Destination (Join-Path $dest $data) -Recurse
$exe = Join-Path $dest '圆与莫比乌斯环.exe'
$binary = Join-Path $dest "$data\StreamingAssets\SentinelWalk.bytes"
foreach ($case in @('Missing','Broken')) {
    if ($case -eq 'Broken') {[IO.File]::WriteAllBytes($binary,[byte[]](1..14))}
    $file = Join-Path $neg ($case+'.log')
    $options = '-batchmode -nographics -logFile "{0}" -templeTest "{1}\qa.txt" -suite menus' -f $file,$neg
    $process = Start-Process -FilePath $exe -WorkingDirectory $dest -WindowStyle Hidden -ArgumentList $options -PassThru
    if (!$process.WaitForExit(40000)) {$process.Kill();throw '超时'}
    $log = [IO.File]::ReadAllText($file)
    "$case exit $($process.ExitCode)"
    if ($process.ExitCode -ne 2 -or !$log.Contains('InvalidDataException') -or $log.Contains('NullReferenceException')) { throw '缺失与损坏处理不合预期' }
}
# 还原巡路，保留缺失字体状态，走有图形设备的初始化路径。
Copy-Item -LiteralPath (Join-Path $src "$data\StreamingAssets\SentinelWalk.bytes") -Destination $binary -Force
$fontTest = Join-Path $neg 'font'
[IO.Directory]::CreateDirectory($fontTest) | Out-Null
$options = '-force-d3d11 -screen-fullscreen 0 -screen-width 1280 -screen-height 720 -popupwindow -logFile "{0}\missing.log" -templeLive "{0}\missing.txt" -templeFont bundle' -f $fontTest
$probe = Start-Process -FilePath $exe -WorkingDirectory $dest -WindowStyle Hidden -ArgumentList $options -PassThru
if (!$probe.WaitForExit(60000)) { $probe.Kill(); throw '缺字体测试超时' }
$report = [IO.File]::ReadAllText((Join-Path $fontTest 'missing.log'))
if ($probe.ExitCode -ne 2 -or $report -notmatch 'characters\.txt' -or $report -match 'NullReferenceException') { throw '缺失字库处理不合预期' }
"Missing fonts exit $($probe.ExitCode)"
$exe = Join-Path $src '圆与莫比乌斯环.exe'
foreach ($taskName in @('One','Two')) {
    $line = '-force-d3d11 -screen-fullscreen 0 -screen-width 1280 -screen-height 720 -popupwindow -logFile "{0}\{1}.log" -templeLive "{0}\{1}.txt"' -f $neg,$taskName
    $proc=Start-Process -FilePath $exe -WorkingDirectory $src -WindowStyle Hidden -ArgumentList $line -PassThru
    if ($taskName -eq 'One') {
        $first=$proc
        $started=[Diagnostics.Stopwatch]::StartNew()
        while (!(Test-Path -LiteralPath (Join-Path $neg 'test-live\moon-v3.session')) -and $started.Elapsed.TotalSeconds -lt 12 -and !$proc.HasExited) {
            [void]$proc.WaitForExit(125)
        }
    }
    else { $second=$proc }
}
foreach ($p in @($first,$second)) {
    if (!$p.WaitForExit(65000)) {$p.Kill();throw '锁测试超时'}
}
"First exit $($first.ExitCode) Second exit $($second.ExitCode)"
$secondLog=[IO.File]::ReadAllText((Join-Path $neg 'Two.log'))
if ($first.ExitCode -ne 0 -or $second.ExitCode -ne 2 -or !$secondLog.Contains('Close the other game window') -or $secondLog.Contains('NullReferenceException')) {throw '存档锁未生效'}
[IO.File]::WriteAllLines((Join-Path $neg 'results.txt'), [string[]]@(
    '缺少巡路地面　安全终止 2',
    '损坏巡路地面　安全终止 2',
    '缺少中文字库　安全终止 2',
    '两进程同时启动　第一进程存档续玩通过 0　第二进程拒绝占用 2'
),[Text.UTF8Encoding]::new($false))

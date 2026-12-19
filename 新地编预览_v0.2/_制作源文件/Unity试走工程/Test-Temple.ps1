# 从实际玩家程序验收。测试只使用本次报告下的 test-save 和 test-live 两个独立目录。
[CmdletBinding()]
param(
    [string]$Player = (Join-Path $PSScriptRoot 'Build\Windows\圆与莫比乌斯环.exe'),
    [string]$Reports = (Join-Path $PSScriptRoot ('Build\QA\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))),
    [switch]$Graphics,
    [switch]$Fallback,
    [switch]$Journey,
    [string[]]$Resolutions = @('1280x720','1920x1080'),
    [ValidateRange(0,200)][double]$MaxFrameP95 = 0,
    [ValidateRange(30,900)][int]$Timeout = 180
)
$ErrorActionPreference = 'Stop'
$exe = Get-Item -LiteralPath $Player
$folder = $exe.DirectoryName
$reportsPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Reports)
if ($exe.Extension -ne '.exe') { throw '请指定 Windows 玩家程序。' }
if (Test-Path -LiteralPath $reportsPath) {
    if (Get-ChildItem -LiteralPath $reportsPath -Force | Select-Object -First 1) { throw '请指定新的验收目录。' }
}
[IO.Directory]::CreateDirectory($reportsPath) | Out-Null
$managed = Join-Path $folder ($exe.BaseName + '_Data')
foreach ($file in @('UnityPlayer.dll', ($exe.BaseName + '_Data\Managed\Assembly-CSharp.dll'),
    ($exe.BaseName + '_Data\StreamingAssets\SentinelWalk.bytes'),
    ($exe.BaseName + '_Data\StreamingAssets\Fonts\NotoSansSC-VF.ttf'),
    ($exe.BaseName + '_Data\StreamingAssets\Fonts\characters.txt'),
    ($exe.BaseName + '_Data\StreamingAssets\Fonts\OFL.txt'))) {
    if (!(Test-Path -LiteralPath (Join-Path $folder $file) -PathType Leaf)) { throw "试玩文件不完整，缺少 $file" }
}
if ((Get-Item -LiteralPath (Join-Path $managed 'StreamingAssets\SentinelWalk.bytes')).Length -lt 1024) { throw '缺少可行走地面数据。' }
$manifest = [ordered]@{
    game = '圆 · 莫比乌斯环'
    exe = $exe.Name
    checkedUtc = [DateTime]::UtcNow.ToString('o')
    assemblySha256 = (Get-FileHash -LiteralPath (Join-Path $managed 'Managed\Assembly-CSharp.dll')).Hash
    navigationSha256 = (Get-FileHash -LiteralPath (Join-Path $managed 'StreamingAssets\SentinelWalk.bytes')).Hash
    stages = @()
}
function Invoke-TemplePlayerCheck([string]$Label, [string]$Arguments, [string]$Needle, [switch]$Desktop) {
    $log = Join-Path $reportsPath ($Label+'.log')
    $line = '-logFile "{0}" {1}' -f $log,$Arguments
    if (!$Desktop) { $line = '-batchmode ' + $line }
    $process = Start-Process -FilePath $exe.FullName -ArgumentList $line -WorkingDirectory $folder -WindowStyle Hidden -PassThru
    $limit = if ($Label -eq 'journey') { [Math]::Max($Timeout,360) } else { $Timeout }
    if (!$process.WaitForExit($limit*1000)) {
        $process.Kill()
        $process.WaitForExit()
        throw "$Label 超时，详见 $log"
    }
    $output = [IO.File]::ReadAllText($log)
    if ($process.ExitCode -ne 0 -or $output -notmatch $Needle -or
        $output -match '(?im)(\b[A-Za-z.]*Exception:|shader error|script.*is missing|different serialization layout|Failed to load|fatal error|NullReferenceException|missing=[1-9]|clipped=[1-9]|^Assertion failed|^.*ERROR:|声景已停用)') {
        Get-Content -LiteralPath $log -Encoding UTF8 -Tail 32 | Out-Host
        throw "$Label 未通过，退出码 $($process.ExitCode)。详见 $log"
    }
    if ($Label -in @('fallback','desktop-font') -and $output -notmatch 'TEMPLE_FONT Noto Sans SC / bundled') {
        throw "随包字库未启用 $log"
    }
    if ($output -match '字库缺字或图集未能容纳') { throw "随包字库未完整生成 $log" }
    $result = @([regex]::Matches($output,'(?m)^TEMPLE_(?:RESULTS|RENDER|SCREEN|DESKTOP|JOURNEY).*') | ForEach-Object { $_.Value.Trim() })
    $manifest.stages += [ordered]@{name = $Label; exit = $process.ExitCode; result = $result}
    $result | ForEach-Object { Write-Output "$Label  $_" }
}
foreach ($suite in @('all','readback')) {
    $file = Join-Path $reportsPath ($suite+'.txt')
    Invoke-TemplePlayerCheck $suite ('-nographics -templeTest "{0}" -suite {1}' -f $file,$suite) 'TEMPLE_RESULTS 0 failures / [1-9]'
    $evidence = [IO.File]::ReadAllText($file)
    if ($suite -eq 'all') {
        foreach ($id in @('geometry','systems','subloops','hazards','recovery','audio','menus','corruption','save','circuit','truth','guide','cadence','endurance','exitflow','readback')) {
            if ($evidence -notmatch ("通过\s+" + $id + '\b')) { throw "缺少必测项 $id" }
        }
    }
    if ($evidence -notmatch '验收结束.+失败 0') { throw '验收报告缺失或有失败项。' }
}
if ($Graphics -or $Journey) {
    $desktopPath = Join-Path $reportsPath 'desktop.txt'
    $options = '-screen-fullscreen 0 -screen-width 1280 -screen-height 720 -popupwindow -templeLive "{0}"' -f $desktopPath
    Invoke-TemplePlayerCheck 'desktop' $options 'TEMPLE_DESKTOP 13 checks' -Desktop
    if ($Fallback) {
        $alt = Join-Path $reportsPath 'desktop-font.txt'
        $options = '-force-d3d11 -screen-fullscreen 0 -screen-width 1366 -screen-height 768 -popupwindow -templeLive "{0}" -templeFont bundle' -f $alt
        Invoke-TemplePlayerCheck 'desktop-font' $options 'TEMPLE_DESKTOP 13 checks' -Desktop
    }
    $screens = @($Resolutions)
    if ($Fallback) { $screens += 'fallback' }
    foreach ($screen in $screens) {
        $resolution = if ($screen -eq 'fallback') { '1280x720' } else { $screen }
        if ($resolution -notmatch '^([0-9]{3,4})x([0-9]{3,4})$') { throw "无效画幅 $resolution" }
        $w = [int]$Matches[1]
        $h = [int]$Matches[2]
        $capture = Join-Path $reportsPath $screen
        $options = '-force-d3d11 -screen-fullscreen 0 -screen-width {0} -screen-height {1} -popupwindow -templeScreens "{2}"' -f $w,$h,$capture
        if ($screen -eq 'fallback') { $options += ' -templeFont bundle' }
        Invoke-TemplePlayerCheck $screen $options "TEMPLE_SCREEN .*布局异常 0.*$w x $h"
        $check = [IO.File]::ReadAllText((Join-Path $capture 'render.txt'))
        if ($check -notmatch '画面\s+([0-9]+)') { throw '画面记录不完整。' }
        $expected = [int]$Matches[1]
        $pictures = @(Get-ChildItem -LiteralPath $capture -Filter '*.png' -File)
        if ($check -notmatch '界面交互\s+16\b') { throw "缺少界面操作验收 $resolution" }
        if ($pictures.Count -ne $expected -or $expected -lt 37 -or ($pictures | Where-Object Length -LT 8192)) { throw "画面不完整 $resolution" }
    }
    if ($Journey) {
        # 使用游戏本身的非批处理路径和逐帧时钟，不干预桌面输入。
        $route = Join-Path $reportsPath 'journey.txt'
        $line = '-screen-fullscreen 0 -screen-width 1920 -screen-height 1080 -popupwindow -templeLive "{0}" -templeJourney on' -f $route
        Invoke-TemplePlayerCheck 'journey' $line 'TEMPLE_JOURNEY [1-9]\d* checks' -Desktop
        $trail = [IO.File]::ReadAllText($route)
        if ($trail -notmatch '首圈移动' -or $trail -notmatch '结局 B' -or $trail -notmatch '反面寝殿' -or $trail -notmatch '已绘制') {
            throw '缺少连续实走记录。'
        }
        if ($trail -notmatch '沿途画面 ([0-9]+) 张') { throw '缺少沿途留图统计' }
        $expectedShots = [int]$Matches[1]
        $routePhotos = @(Get-ChildItem -LiteralPath (Join-Path $reportsPath 'route') -Filter '*.jpg' -File)
        if ($routePhotos.Count -ne $expectedShots -or $expectedShots -lt 16) { throw '沿途实机画面数量不足' }
        foreach ($place in @('标题','回忆','寝殿','餐厅','厨房','中枢大厅','历代墓窖','水闸室','排水暗渠','溪谷','反面寝殿')) {
            if (!($routePhotos.Name -like ("*_"+$place+".jpg"))) { throw "缺少关键场景 $place" }
        }
        $unique = @($routePhotos | ForEach-Object { (Get-FileHash -LiteralPath $_.FullName).Hash } | Sort-Object -Unique)
        if ($unique.Count -ne $routePhotos.Count) { throw '不同地点出现完全相同的画面，请检查游戏是否停滞。' }
    }
    $resultPath = Join-Path $reportsPath 'frames.txt'
    $budget = $MaxFrameP95.ToString([System.Globalization.CultureInfo]::InvariantCulture)
    $options = '-force-d3d11 -screen-fullscreen 0 -screen-width 1920 -screen-height 1080 -popupwindow -templePerf "{0}" -templeMaxP95 {1}' -f $resultPath,$budget
    Invoke-TemplePlayerCheck 'frames' $options 'TEMPLE_RENDER 溪谷'
    $samples = @(Import-Csv -LiteralPath (Join-Path $reportsPath 'frames.csv') -Encoding UTF8)
    if ($samples.Count -ne 960) { throw '性能采样数与基线不匹配。' }
}
[IO.File]::WriteAllText((Join-Path $reportsPath 'results.json'), ($manifest | ConvertTo-Json -Depth 6), [Text.UTF8Encoding]::new($false))
Write-Output "验收完成。$reportsPath"

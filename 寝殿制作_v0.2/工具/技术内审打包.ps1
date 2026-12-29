[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[BT][0-9]{2}[a-z]?$')][string]$Version)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$flag=Join-Path (Split-Path -Parent $w) '环境暂停.flag'
function Assert-TdPackageRunning {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-TdPackageRunning
$source="$w\U\Build\Win64"
$batch="$w\取证\$Version"
$records=Import-Csv -LiteralPath "$batch\工程\player.csv"
$target="$w\交付\R01_技术内审"
if(Test-Path -LiteralPath $target){throw '保留现有入口，禁止覆盖'}
if($records.Count -lt 10 -or ($records|Where-Object {$_.path -match 'BackUpThisFolder|\.\.|^\\|:|\.cmd$|\.pdb$'})){throw '清单异常'}
$binary='圆与莫比乌斯环_环境重制.exe'
if(!(Select-String -LiteralPath "$batch\smoke\player.log" -Pattern 'STUDIO PASS Launch R01 .*tripod=False cc=True' -Quiet)){throw '启动尚未复验'}
Assert-TdPackageRunning
New-Item -Path $target -ItemType Directory|Out-Null
foreach($item in $records){
    Assert-TdPackageRunning
    $from=Join-Path $source $item.path
    $to=Join-Path $target $item.path
    if((Get-FileHash -LiteralPath $from).Hash -ne $item.sha256){throw "源漂移 $($item.path)"}
    Assert-TdPackageRunning
    [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
    Assert-TdPackageRunning
    [IO.File]::Copy($from,$to,$false)
    if((Get-FileHash -LiteralPath $to).Hash -ne $item.sha256){throw "包异常 $($item.path)"}
}
Assert-TdPackageRunning
if(!(Test-Path -LiteralPath "$target\$binary")){throw 'missing exe'}
$cmd=@('@echo off','chcp 65001 >nul','setlocal','pushd "%~dp0"','start "" "%~dp0圆与莫比乌斯环_环境重制.exe" -hour dawn -screen-fullscreen 0 -screen-width 1600 -screen-height 1000 -cleanView 1','popd','endlocal','') -join [Environment]::NewLine
[IO.File]::WriteAllText("$target\开始试玩.cmd",($cmd -replace '\r?\n',"`r`n"),[Text.UTF8Encoding]::new($false))
Assert-TdPackageRunning
$note=@"
圆与莫比乌斯环　V0.2 寝殿　$Version 技术内审版

双击「开始试玩」进入清晨的寝殿。保留原出生点，默认隐藏调试提示。
单击画面后用鼠标转身，WASD 行走。先回头看床，再绕过井栅走到门槛，转身沿另一侧红毯走回来。
C 切换蹲姿，左 Shift 快走。靠近灯龛按住 E 超过 1.2 秒翻面。F 开关手灯。
H 恢复或隐藏提示。Tab 打开灯光台，F1 切换晨夜，T 调试翻面，方括号调节污损。Esc 释放鼠标。
按 Tab 后点退出，或按 Alt+F4 关闭。

本包用于内部核查行走与照明。原有藏点和道具按可到达位置保留。本轮美术已集成，独立审图与正式性能验收尚未完成。
"@
[IO.File]::WriteAllText("$target\试走说明.txt",$note,[Text.UTF8Encoding]::new($true))
Assert-TdPackageRunning
Get-ChildItem -LiteralPath $target -Recurse -File|ForEach-Object {
    Assert-TdPackageRunning
    [pscustomobject]@{file=$_.FullName.Substring($target.Length+1);bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash}
}|Export-Csv -LiteralPath "$batch\工程\local-package.csv" -Encoding utf8 -NoClobber
Assert-TdPackageRunning
"已核对 $($records.Count) 个运行文件，另含唯一入口和说明。"


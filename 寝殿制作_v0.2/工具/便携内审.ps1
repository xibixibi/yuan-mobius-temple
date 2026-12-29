[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^B06[a-z]$')][string]$Version)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=Split-Path -Parent $w
$batch="$w\取证\$Version"
$src="$w\U\Build\Win64"
$folder="$root\寝殿样板间_v0.2"
function Assert-Active {if(Test-Path -LiteralPath "$root\环境暂停.flag"){throw '暂停'}}
Assert-Active
if((Test-Path -LiteralPath $folder) -or (Test-Path "$batch\工程\portable.csv") -or (Get-Item $src).LinkType){throw '拒绝覆盖或链接'}
if((Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue)){throw '占用'}
if(!(Select-String -LiteralPath "$batch\smoke\player.log" -Pattern 'STUDIO PASS Launch R01 night=False tripod=False cc=True .*batch=False focused=True cursor=Locked hud=False .*grounded=True' -Quiet)){throw '样板入口未验'}
if(!(Select-String -LiteralPath "$batch\original\player.log" -Pattern 'STUDIO PASS Launch R01 night=True tripod=False cc=True .*batch=False .*hud=True .*grounded=True' -Quiet)){throw '原启动未验'}
$files=Import-Csv -LiteralPath "$batch\工程\player.csv"
if($files.Count -lt 10 -or ($files|Where-Object {$_.path -match 'BackUpThisFolder|\.\.|^\\|:|/|\.cmd$|\.pdb$'})){throw '清单异常'}
$bin='圆与莫比乌斯环_环境重制.exe'
if($bin -notin $files.path){throw '缺程序'}
Assert-Active
New-Item -Path $folder -ItemType Directory|Out-Null
foreach($file in $files){
    Assert-Active
    $from=Join-Path $src $file.path
    $to=Join-Path "$folder\Game" $file.path
    if((Get-FileHash -LiteralPath $from).Hash -ne $file.sha256){throw $from}
    Assert-Active
    [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
    [IO.File]::Copy($from,$to,$false)
    if((Get-FileHash -LiteralPath $to).Hash -ne $file.sha256){throw $to}
}
function Write-NewText([string]$path,[string]$body,[bool]$bom){
    Assert-Active
    $out=[IO.File]::Open($path,'CreateNew','Write')
    try{
        $utf8=[Text.UTF8Encoding]::new($bom)
        $arr=$utf8.GetPreamble()+$utf8.GetBytes($body)
        $out.Write($arr,0,$arr.Length)
    }finally{$out.Dispose()}
}
function Write-Entry([string]$file,[string]$flags){
    $body=@('@echo off','chcp 65001 >nul','setlocal','pushd "%~dp0Game" || exit /b 1',('start "" ".\'+$bin+'" '+$flags),'popd','endlocal','') -join [Environment]::NewLine
    Write-NewText "$folder\$file.cmd" $body $false
}
Write-Entry '01 开始寝殿样板间' '-hour dawn -screen-fullscreen 0 -popupwindow -screen-width 2560 -screen-height 1600 -cleanView 1 -bedroomEntry 1'
Write-Entry '02 原版试走' ''
$note=@"
圆与莫比乌斯环　寝殿样板间 v0.2　$Version
本地内审版　Windows x64

开始
如果拿到的是压缩包，请完整解压到同一个文件夹。移动时保留整个文件夹。
双击「01 开始寝殿样板间」，从清晨的寝殿门内起步。默认无提示，按 H 可以查看提示。
此入口以 2560 × 1600 无边框窗口启动。首次进入会有加载时间。

自由探索
鼠标环顾，W A S D 行走，左 Shift 快走，C 蹲起，F 开关手灯。
靠近灯龛，按住 E 超过 1.2 秒翻面。翻面后仍能原地转头、退步。
Esc 释放鼠标，单击画面继续。按 Alt + F4 退出，也可以按 Tab 在灯光台退出。

其他入口
双击「02 原版试走」可保留原出生点和界面，进入后单击画面接管。
F1 切晨夜，T 调试翻面，方括号调节污损。只想体验场景可不使用这些键。

本包仅供本地复验，不含正式验收结论。
"@
Write-NewText "$folder\使用说明.txt" $note $true
Assert-Active
$list=Get-ChildItem $folder -Recurse -File -Force|ForEach-Object {
    Assert-Active
    [pscustomobject]@{file=$_.FullName.Substring($folder.Length+1);bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash}
}
if($list.Count -ne ($files.Count+3)){throw '多余文件'}
Assert-Active
$list|Export-Csv -LiteralPath "$batch\工程\portable.csv" -Encoding utf8 -NoClobber
"portable $Version $($list.Count) files $folder"
Assert-Active

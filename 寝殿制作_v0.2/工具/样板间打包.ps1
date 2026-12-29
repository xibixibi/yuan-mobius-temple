[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^B[0-9]{2}[a-z]$')][string]$Version,[ValidatePattern('^B[0-9]{2}[a-z]?$')][string]$Prior='B04')
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$flag=Join-Path (Split-Path -Parent $w) '环境暂停.flag'
function Assert-Packing { if(Test-Path -LiteralPath $flag){throw '暂停'} }
Assert-Packing
$batch="$w\取证\$Version"
$source="$w\U\Build\Win64"
$runtime="$w\交付\R01_技术内审"
$archive="$w\取证\$Prior\内审包留档"
$target="$batch\交付暂存"
$shortcut="$w\交付\寝殿样板间.lnk"
$binary='圆与莫比乌斯环_环境重制.exe'
$entryFlags='-hour dawn -screen-fullscreen 0 -screen-width 1600 -screen-height 1000 -cleanView 1 -bedroomEntry 1'
$records=Import-Csv -LiteralPath "$batch\工程\player.csv"
if($records.Count -lt 10 -or ($records|Where-Object {$_.path -match 'BackUpThisFolder|\.\.|^\\|:|\.cmd$|\.pdb$'})){throw '清单异常'}
if(!(Select-String -LiteralPath "$batch\smoke\player.log" -Pattern 'STUDIO PASS Launch R01 night=False tripod=False cc=True .*batch=False focused=True cursor=Locked hud=False .*grounded=True' -Quiet)){throw '启动尚未复验'}
if(!(Select-String -LiteralPath "$batch\original\player.log" -Pattern 'STUDIO PASS Launch R01 night=True tripod=False cc=True .*batch=False .*hud=True .*grounded=True' -Quiet)){throw '旧出生未复验'}
if((Test-Path -LiteralPath $archive) -or (Test-Path -LiteralPath $target)){throw 'duplicate archive/target'}
$keepLink=Test-Path -LiteralPath $shortcut
if($keepLink){
    $previous=Import-Csv -LiteralPath "$w\取证\$Prior\工程\shortcut.csv"
    if((Get-FileHash -LiteralPath $shortcut).Hash -ne $previous.sha256 -or $previous.args -cne $entryFlags){throw 'existing link differs'}
}
if((Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue)){throw '占用'}
function Get-PackageRecords([string]$base){
    Get-ChildItem -LiteralPath $base -Recurse -File -Force|ForEach-Object {
        Assert-Packing
        [pscustomobject]@{file=$_.FullName.Substring($base.Length+1);bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash}
    }
}
if(Compare-Object (Import-Csv "$w\取证\$Prior\工程\local-package.csv") (Get-PackageRecords $runtime) -Property file,bytes,sha256){throw '当前包已被修改，保留'}
Assert-Packing
New-Item -Path $target -ItemType Directory|Out-Null
foreach($item in $records){
    Assert-Packing
    $from=Join-Path $source $item.path
    $to=Join-Path $target $item.path
    if((Get-FileHash -LiteralPath $from).Hash -ne $item.sha256){throw "源漂移 $($item.path)"}
    Assert-Packing
    [IO.Directory]::CreateDirectory((Split-Path -Parent $to))|Out-Null
    Assert-Packing
    [IO.File]::Copy($from,$to,$false)
    if((Get-FileHash -LiteralPath $to).Hash -ne $item.sha256){throw "包异常 $($item.path)"}
}
Assert-Packing
if(!(Test-Path -LiteralPath "$target\$binary")){throw 'missing exe'}
$note=@"
圆与莫比乌斯环　V0.2 寝殿　$Version　内部试走

启动　双击上级目录「寝殿样板间」，清晨从寝殿门内起步。开场就能走动和转头。
操作　鼠标转身，WASD 行走，C 蹲起，左 Shift 快走，F 开关手灯。
翻面　靠近灯龛按住 E 超过 1.2 秒。可以原地转身，也可轻按 S 退半步，松开后转向毯路。
提示　H 显隐，Tab 开关灯光台，F1 切晨夜，T 调试翻面，方括号调节污损。
退出　Esc 释放鼠标，单击画面重新控制。Tab 后点退出，或按 Alt+F4 关闭。

直接运行本目录的程序可从 V0.2 原出生位置走图。样板间内按 1 也能返回原出生点。
本轮仅供内部复验。美术、翻面后的识路和正式持续性能均未放行。
"@
$cmd=@('@echo off','chcp 65001 >nul','setlocal','pushd "%~dp0"',('start "" "%~dp0'+$binary+'" '+$entryFlags),'popd','endlocal','') -join [Environment]::NewLine
[IO.File]::WriteAllText("$target\开始试玩.cmd",$cmd,[Text.UTF8Encoding]::new($false))
Assert-Packing
[IO.File]::WriteAllText("$target\试走说明.txt",$note,[Text.UTF8Encoding]::new($true))
Assert-Packing
$root=(Resolve-Path -LiteralPath $w).Path+'\'
foreach($item in @($target,$archive,$runtime)){
    if(![IO.Path]::GetFullPath($item).StartsWith($root,[StringComparison]::OrdinalIgnoreCase)){throw 'wrong workspace'}
    $parent=Get-Item -LiteralPath (Split-Path -Parent $item)
    if($parent.LinkType){throw 'linked parent'}
    if((Test-Path -LiteralPath $item) -and (Get-Item -LiteralPath $item).LinkType){throw 'linked directory'}
}
if((Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue)){throw '占用'}
Assert-Packing
Move-Item -LiteralPath $runtime -Destination $archive
Assert-Packing
Move-Item -LiteralPath $target -Destination $runtime
Assert-Packing
$obj=New-Object -ComObject WScript.Shell
$link=$obj.CreateShortcut($shortcut)
$link.TargetPath="$runtime\$binary"
$link.Arguments=$entryFlags
$link.WorkingDirectory=$runtime
$link.IconLocation="$runtime\$binary,0"
$link.Description='清晨进入寝殿，鼠标自由转头，WASD 步行'
Assert-Packing
if(!$keepLink){$link.Save()}
$check=$obj.CreateShortcut($shortcut)
if($check.Arguments -ne $entryFlags -or $check.TargetPath -ne "$runtime\$binary"){throw 'shortcut error'}
Assert-Packing
Get-PackageRecords $runtime|Export-Csv -LiteralPath "$batch\工程\local-package.csv" -Encoding utf8 -NoClobber
Assert-Packing
[pscustomobject]@{name='寝殿样板间.lnk';sha256=(Get-FileHash -LiteralPath $shortcut).Hash;args=$entryFlags;exe=$binary}|Export-Csv -LiteralPath "$batch\工程\shortcut.csv" -Encoding utf8 -NoClobber
Assert-Packing
"封存 $Prior，已核对 $Version $($records.Count) 个运行文件，普通入口与寝殿快捷入口分离。"


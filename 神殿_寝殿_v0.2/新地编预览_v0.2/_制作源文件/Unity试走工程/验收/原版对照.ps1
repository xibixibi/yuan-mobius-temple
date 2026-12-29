# Use both unmodified Windows players and their shared V0.2 -shots capture routine.
[CmdletBinding()]
param(
    [string]$Baseline,
    [string]$Player,
    [string]$Result,
    [string]$Python='python'
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$project=Split-Path -Parent $PSScriptRoot
if(!$Baseline){$Baseline=Join-Path $project '..\..\试走_Windows\新地编_试走.exe'}
if(!$Player){$Player=Join-Path $project 'Build\Win64\圆与莫比乌斯环_灯光.exe'}
if(!$Result){$Result=Join-Path $project ('Build\Lookback-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))}
$Result=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Result)
if(Test-Path -LiteralPath $Result){throw '必须使用新目录。'}
$Baseline=(Resolve-Path -LiteralPath $Baseline).Path
$Player=(Resolve-Path -LiteralPath $Player).Path
if ((Get-FileHash -LiteralPath $Baseline).Hash -ne '276528CE6C5E5F2997FA78D8D205F1EE6CA5D7E8506F31E4AA4430541933C78A'){
    throw '原版程序与地编审核版不一致。'
}
$runner=Join-Path $PSScriptRoot 'PlayerStage.py'
foreach($stage in '原版','清晨','深夜'){
    $out=Join-Path $Result $stage
    [IO.Directory]::CreateDirectory($out)|Out-Null
    $which=if($stage -eq '原版'){$Baseline}else{$Player}
    $log=Join-Path $out 'player.log'
    $params=@('-X','utf8','-B',$runner,$which,'-shots',$out,'-force-d3d12','-logFile',$log)
    if($stage -eq '清晨'){$params+=@('-hour','dawn')}
    Write-Output "采集 $stage"
    & $Python @params
    if($LASTEXITCODE){throw "采集失败 $log"}
    if((Get-ChildItem -LiteralPath $out -File -Filter '*.png').Count -ne 30){throw '缺少图片'}
    if(Select-String -LiteralPath $log -Pattern 'Exception:|Shader error|Render Graph Execution error|^ERROR:' -Quiet){throw "请复核日志 $log"}
}
Write-Output "已取得十五房正反面三套入室图 $Result"

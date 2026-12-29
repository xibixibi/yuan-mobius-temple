[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^B[0-9]{2}[a-z]$')][string]$Version,
      [ValidatePattern('^visible[0-9]*$')][string]$Run='visible')
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$flag=Join-Path (Split-Path -Parent $w) '环境暂停.flag'
function Assert-DisplayRunning { if(Test-Path -LiteralPath $flag){throw '暂停'} }
Assert-DisplayRunning
$batch="$w\取证\$Version"
$bin="$w\U\Build\Win64"
$player="$bin\圆与莫比乌斯环_环境重制.exe"
$pm="$env:ProgramFiles\NVIDIA Corporation\FrameViewSDK\bin\PresentMon_x64.exe"
if((Get-AuthenticodeSignature -LiteralPath $pm).Status -ne 'Valid'){throw 'PresentMon signature'}
if((Get-FileHash -LiteralPath "$bin\圆与莫比乌斯环_环境重制_Data\Managed\Assembly-CSharp.dll").Hash -ne (Get-Content "$batch\assembly.sha256" -Raw).Trim()){throw 'wrong package'}
if(Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue){throw 'occupied'}
Assert-DisplayRunning
$out=(New-Item -Path "$batch\$Run" -ItemType Directory).FullName
$line='-force-d3d12 -popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600 -logFile "{0}\player.log" -bedroomVisible "{0}\capture" -r01Stop "{1}"' -f $out,$flag
$timer=[Diagnostics.Stopwatch]::StartNew()
$game=$null
$trace=$null
try {
    Assert-DisplayRunning
    $game=Start-Process -FilePath $player -WorkingDirectory $bin -ArgumentList $line -WindowStyle Normal -PassThru
    $session="R01_"+$game.Id+"_"+[Guid]::NewGuid().ToString('N').Substring(0,6)
    $argsPM='--process_id {0} --session_name {1} --output_file "{2}\present.csv" --v1_metrics --qpc_time --no_track_input --no_console_stats --timed 55 --terminate_after_timed --terminate_on_proc_exit' -f $game.Id,$session,$out
    Assert-DisplayRunning
    $trace=Start-Process -FilePath $pm -WorkingDirectory $out -ArgumentList $argsPM -WindowStyle Hidden -RedirectStandardError "$out\pm.err" -RedirectStandardOutput "$out\pm.out" -PassThru
    "player=$($game.Id) trace=$($trace.Id) session=$session"
    while(!$game.WaitForExit(250)){ Assert-DisplayRunning; if($timer.Elapsed.TotalSeconds -gt 75){throw 'player deadline'} }
    while(!$trace.WaitForExit(250)){ Assert-DisplayRunning; if($timer.Elapsed.TotalSeconds -gt 78){throw 'PresentMon deadline'} }
    Assert-DisplayRunning
    $result="PlayerPID=$($game.Id) PMPid=$($trace.Id) gameExit=$($game.ExitCode) pmExit=$($trace.ExitCode) duration=$($timer.Elapsed.TotalSeconds) tickHz=$([Diagnostics.Stopwatch]::Frequency)"
    $result
    @($result,$argsPM,$line)|Out-File "$out\session.txt" -Encoding utf8 -NoClobber
    Get-Content "$out\pm.err" -Tail 6
    if($game.ExitCode -ne 0){throw 'game failed'}
    Get-Content "$out\capture\visible.txt"
}
finally{
    if($game -and !$game.HasExited){$game.Kill();$null=$game.WaitForExit(4000)}
    if($trace -and !$trace.HasExited -and !$trace.WaitForExit(2600)){$trace.Kill();$null=$trace.WaitForExit(4000)}
}
Assert-DisplayRunning

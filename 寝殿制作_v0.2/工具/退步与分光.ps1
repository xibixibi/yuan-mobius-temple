[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^B[0-9]{2}[a-z]$')][string]$Version,
[string]$Groups='retreat,light,dirt')
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$flag=Join-Path (Split-Path -Parent $w) '环境暂停.flag'
function Assert-RouteRunning {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-RouteRunning
$batch="$w\取证\$Version"
$bin="$w\U\Build\Win64"
$player="$bin\圆与莫比乌斯环_环境重制.exe"
if((Get-FileHash -LiteralPath "$bin\圆与莫比乌斯环_环境重制_Data\Managed\Assembly-CSharp.dll").Hash -ne (Get-Content "$batch\assembly.sha256" -Raw).Trim()){throw 'wrong package'}
$identity=@(Import-Csv -LiteralPath "$batch\工程\player.csv" |Where-Object {$_.path -match '\\(boot.config|data.unity3d)$'})
if($identity.Count -ne 2){throw 'missing content identity'}
foreach($r in $identity){
    Assert-RouteRunning
    if((Get-FileHash -LiteralPath "$bin\$($r.path)").Hash -ne $r.sha256){throw "different art build $($r.path)"}
}
foreach($group in $Groups.Split(',')){
    Assert-RouteRunning
    if($group -notin 'retreat','light','dirt','retreatHUD','retreatLong','retreatTurn'){throw 'group'}
    if(Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue){throw 'occupied'}
    $out=(New-Item -Path "$batch\$group" -ItemType Directory).FullName
    $line='-force-d3d12 -screen-fullscreen 0 -screen-width 1280 -screen-height 800 -logFile "{0}\player.log" -r01Stop "{1}"' -f $out,$flag
    if($group -like 'retreat*'){
        $style='Normal';$timeout=220
        $line+=' -bedroomRetreat "'+$out+'\capture"'
        if($Version -match '^B06'){
            $line=$line.Replace('-screen-fullscreen 0 -screen-width 1280 -screen-height 800','-popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600')+' -retreatNative 1'
        }
        if($group -ne 'retreatLong'){$line+=' -retreatStep short'}
        if($group -ne 'retreatHUD'){$line+=' -cleanView 1 -bedroomEntry 1'}
        $expect='R01_RETREAT runs=8 frames=\d+ errors=0 source=window'
        if($group -eq 'retreatTurn'){
            $line+=' -retreatGroup turnFeet'
            $expect='R01_RETREAT runs=4 frames=\d+ errors=0 source=window halfStep=True group=turnFeet guide=False torch=False'
        }
    }else{
        $style='Hidden';$timeout=315
        $line+=' -batchmode -bedroomIsolate "'+$out+'\capture" -isolateSet '+$group
        $n=if($group -eq 'light'){252}else{352}
        $expect="R01_ISOLATE set=$group frames=$n expected=$n"
    }
    Assert-RouteRunning
    $line|Out-File "$out\arguments.txt" -Encoding utf8 -NoClobber
    $game=Start-Process -FilePath $player -WorkingDirectory $bin -ArgumentList $line -WindowStyle $style -PassThru
    $clock=[Diagnostics.Stopwatch]::StartNew()
    try{while(!$game.WaitForExit(250)){Assert-RouteRunning; if($clock.Elapsed.TotalSeconds -gt $timeout){throw 'deadline'}}}
    finally{if(!$game.HasExited){$game.Kill();$null=$game.WaitForExit(4500)}}
    Assert-RouteRunning
    $logs=Get-Content "$out\player.log" -Raw -Encoding utf8
    "$group pid=$($game.Id) exit=$($game.ExitCode) elapsed=$($clock.Elapsed.TotalSeconds)"
    if($game.ExitCode -ne 0 -or $logs -notmatch $expect -or $logs -match 'Exception:|STUDIO FAIL|Crash!!!'){throw "Failed $group"}
    Select-String -LiteralPath "$out\player.log" -Pattern 'R01_RETREAT|R01_ISOLATE' |ForEach-Object Line
}
Assert-RouteRunning

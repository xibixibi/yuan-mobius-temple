[CmdletBinding()]
param([ValidatePattern('^[BT][0-9]{2}[a-z]?$')][string]$Version='T06',[ValidatePattern('^visible[A-Za-z0-9]+$')][string]$Name='visibleDX',[switch]$Calibration,[switch]$EngineOnly)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=Split-Path -Parent $w
Set-Location -LiteralPath $root
$flag=Join-Path $root '环境暂停.flag'
function Assert-Short {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-Short
$base="$w\取证\$Version"
$bin="$w\U\Build\Win64"
$exe="$bin\圆与莫比乌斯环_环境重制.exe"
$managed="$bin\圆与莫比乌斯环_环境重制_Data\Managed\Assembly-CSharp.dll"
$dll="$bin\圆与莫比乌斯环_环境重制_Data\Plugins\x86_64\R01Display.dll"
if((Get-FileHash -LiteralPath $managed).Hash -ne (Get-Content -LiteralPath "$base\assembly.sha256" -Raw).Trim()){throw 'wrong assembly'}
if((Get-FileHash -LiteralPath $dll).Hash -ne (Get-FileHash -LiteralPath "$base\工程\R01Display.dll").Hash){throw 'wrong plugin'}
if(Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue){throw 'occupied'}
$identity=@(Import-Csv -LiteralPath "$base\工程\player.csv" |Where-Object {$_.path -match '\\(boot.config|data.unity3d)$'})
if($identity.Count -ne 2){throw 'missing content identity'}
foreach($r in $identity){
    Assert-Short
    if((Get-FileHash -LiteralPath "$bin\$($r.path)").Hash -ne $r.sha256){throw "different art build $($r.path)"}
}
if($Calibration -and $EngineOnly){throw 'calibration requires native stats'}
Assert-Short
$out=(New-Item -Type Directory -Path "$base\$Name").FullName
$line='-force-d3d12 -popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600 -logFile "{0}\player.log" -bedroomVisible "{0}\capture" -r01Stop "{1}"' -f $out,$flag
if(!$EngineOnly){$line+=' -r01Display 1'}
if($Calibration){$line+=' -r01Calibration 1'}
Assert-Short
$line | Out-File "$out\arguments.txt" -Encoding utf8 -NoClobber
$timer=[Diagnostics.Stopwatch]::StartNew()
$proc=Start-Process -FilePath $exe -WorkingDirectory $bin -ArgumentList $line -WindowStyle Normal -PassThru
try{
    while(!$proc.WaitForExit(250)){
        Assert-Short
        if($timer.Elapsed.TotalSeconds -gt 75){throw "player deadline pid=$($proc.Id)"}
    }
}finally{if(!$proc.HasExited){$proc.Kill();if(!$proc.WaitForExit(4000)){throw "exit not confirmed pid=$($proc.Id)"}}}
Assert-Short
$result="pid=$($proc.Id) exit=$($proc.ExitCode) wall_s=$($timer.Elapsed.TotalSeconds) calibration=$([bool]$Calibration)"
$result|Out-File "$out\status.txt" -Encoding utf8 -NoClobber
$result
if($proc.ExitCode -ne 0){Get-Content "$out\player.log" -Tail 14;throw "player failed"}
Get-Content "$out\capture\visible.txt"
if(!$EngineOnly){Get-Content "$out\capture\display.txt"}
Assert-Short

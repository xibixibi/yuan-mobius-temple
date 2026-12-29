[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[BT][0-9]{2}[a-z]?$')][string]$Version,[Parameter(Mandatory)][ValidateSet('cycle','matrix','sustained')][string]$Protocol,[switch]$Exclusive,[ValidatePattern('^[a-z][0-9A-Za-z]*$')][string]$Name)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=Split-Path -Parent $w
Set-Location -LiteralPath $root
$flag=Join-Path $root '环境暂停.flag'
function Assert-Foreground {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-Foreground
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
    Assert-Foreground
    if((Get-FileHash -LiteralPath "$bin\$($r.path)").Hash -ne $r.sha256){throw "different art build $($r.path)"}
}
if($Protocol -eq 'sustained' -and !$Exclusive){throw '仅限制作人批准独占时段'}
$deadline=switch($Protocol){'cycle'{100};'matrix'{246};'sustained'{2160}}
if(!$Name){$Name=switch($Protocol){'cycle'{'cycle'};'matrix'{'visibleMatrix'};'sustained'{'visibleStress'}}}
if($Protocol -eq 'sustained' -and ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($base))).AvailableFreeSpace -lt 5GB){throw '压力取证空间不足'}
Assert-Foreground
$out=(New-Item -Type Directory -Path "$base\$Name").FullName
$line='-force-d3d12 -popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600 -logFile "{0}\player.log" -bedroomVisible "{0}\capture" -r01Stop "{1}"' -f $out,$flag
if($Protocol -eq 'cycle'){$line=$line.Replace('-bedroomVisible','-bedroomCycle')}
else{$line+=" -r01Display 1 -r01Series $Protocol"}
Assert-Foreground
$line | Out-File "$out\arguments.txt" -Encoding utf8 -NoClobber
$timer=[Diagnostics.Stopwatch]::StartNew()
$lastSize=0L;$lastAdvance=0.0;$checkAt=4.0
$proc=Start-Process -FilePath $exe -WorkingDirectory $bin -ArgumentList $line -WindowStyle Normal -PassThru
try{
    while(!$proc.WaitForExit(250)){
        Assert-Foreground
        $now=$timer.Elapsed.TotalSeconds
        if($Protocol -ne 'cycle' -and $now -ge $checkAt){
            $checkAt=$now+4
            $beat="$out\capture\progress.csv"
            if(Test-Path -LiteralPath $beat){
                $stream=[IO.File]::Open($beat,'Open','Read','ReadWrite')
                try{$size=$stream.Length}finally{$stream.Dispose()}
                if($size -gt $lastSize){$lastSize=$size;$lastAdvance=$now}
            }
            if($now - $lastAdvance -gt 60){throw '无新心跳'}
        }
        if($timer.Elapsed.TotalSeconds -gt $deadline){throw "player deadline pid=$($proc.Id)"}
    }
}finally{if(!$proc.HasExited){$proc.Kill();if(!$proc.WaitForExit(4000)){throw "exit not confirmed pid=$($proc.Id)"}}}
Assert-Foreground
$result="pid=$($proc.Id) exit=$($proc.ExitCode) wall_s=$($timer.Elapsed.TotalSeconds) protocol=$Protocol"
$result|Out-File "$out\status.txt" -Encoding utf8 -NoClobber
$result
if($proc.ExitCode -ne 0){Get-Content "$out\player.log" -Tail 14;throw "player failed"}
$log=Get-Content "$out\player.log" -Raw -Encoding utf8
if($log -match 'Exception:|STUDIO FAIL|Crash!!!'){throw "runtime error $Protocol"}
if($Protocol -eq 'cycle'){
    if($log -notmatch 'R01_CYCLE frames=\d+ pictures=\d+ stages=18'){throw 'cycle failed'}
    $Matches[0]
}else{
    if($log -notmatch "R01_SERIES kind=$Protocol " -or $log -notmatch 'R01_VISIBLE PASS'){throw 'series not finished'}
    Get-Content "$out\capture\visible.txt","$out\capture\display.txt"
}
Assert-Foreground


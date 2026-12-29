[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$Version,
      [string]$Groups='verify,walk,site,access,transit,smoke',
      [ValidateRange(1,60)][int]$Rate=30,[ValidateRange(640,2560)][int]$Width=1920)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=Split-Path -Parent $w
Set-Location -LiteralPath $root
$dir="$w\取证\$Version"
$stage="$w\U"
$bin="$stage\Build\Win64"
$exe="$bin\圆与莫比乌斯环_环境重制.exe"
$flag=Join-Path $root '环境暂停.flag'
function Assert-TDRunning {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-TDRunning
function Invoke-TDProcess([string]$Exe,[string]$Arguments,[string]$Folder,[int]$Timeout=90,[switch]$Visible){
if(Test-Path -LiteralPath './环境暂停.flag'){throw 'STOP'}
$style=if($Visible){'Normal'}else{'Hidden'}
$proc=Start-Process -FilePath $Exe -WorkingDirectory $Folder -ArgumentList $Arguments -WindowStyle $style -PassThru
$clock=[Diagnostics.Stopwatch]::StartNew()
try{while(!$proc.WaitForExit(300)){if((Test-Path -LiteralPath './环境暂停.flag') -or $clock.Elapsed.TotalSeconds -gt $Timeout){throw "Paused or timeout pid $($proc.Id)"}}}
finally{if(!$proc.HasExited){$proc.Kill();if(!$proc.WaitForExit(4000)){throw "Unable to confirm exit pid $($proc.Id)"}}}
if(Test-Path -LiteralPath './环境暂停.flag'){throw 'STOP'}; "pid=$($proc.Id) exit=$($proc.ExitCode) t=$($clock.Elapsed.TotalSeconds)";if($proc.ExitCode -ne 0){throw 'Nonzero exit'}
}

$manifest=Import-Csv -LiteralPath "$dir\工程\hashes.csv"
$ident=(Get-FileHash -LiteralPath "$bin\圆与莫比乌斯环_环境重制_Data\Managed\Assembly-CSharp.dll").Hash
if($ident -ne ($manifest|Where-Object file -like '*\Managed\Assembly-CSharp.dll').sha256){throw 'wrong player'}
$seal="$dir\assembly.sha256"
if(Test-Path -LiteralPath $seal){
    if((Get-Content -LiteralPath $seal -Raw).Trim() -ne $ident){throw 'wrong batch'}
}else{Assert-TDRunning;[IO.File]::WriteAllText($seal,$ident,[Text.Encoding]::ASCII)}
$files=Get-ChildItem -LiteralPath $bin -File -Recurse|Where-Object {$_.FullName -notlike '*BackUpThisFolder*' -and $_.Extension -notin '.cmd','.txt','.gitattributes'} | Sort-Object FullName
$records=foreach($f in $files){
    Assert-TDRunning
    [pscustomobject]@{path=$f.FullName.Substring($bin.Length+1);bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $f.FullName).Hash}
}
$inventory="$dir\工程\player.csv"
if(Test-Path -LiteralPath $inventory){
    if(Compare-Object (Import-Csv -LiteralPath $inventory) $records -Property path,bytes,sha256){throw 'player inventory mismatch'}
}else{Assert-TDRunning;$records|Export-Csv -LiteralPath $inventory -Encoding utf8}
foreach($group in $Groups.Split(',')){
    Assert-TDRunning
    if($group -notin 'verify','walk','site','smoke','visible','original','access','transit','walkVideo','prayer','footing','visit','film','duo','layers','review','native','detail','bedroom'){throw "group $group"}
    if(Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue){throw '现场进程冲突'}
    $out=(New-Item -ItemType Directory -Path "$dir\$group").FullName
    $log="$out\player.log"
    $job='-batchmode -force-d3d12 -screen-fullscreen 0 -screen-width 1280 -screen-height 720 -logFile "{0}" ' -f $log
    $mode=switch($group){
        'verify' {'-bedroomProof "{0}"'}
        'walk' {'-nographics -walktest "{0}\walk.txt"'}
        'site' {'-nographics -siteAudit "{0}\site.csv"'}
        'smoke' {'-hour dawn -cleanView 1 -bedroomEntry 1 -inspectLaunch "{0}"'}
        'original' {'-inspectLaunch "{0}"'}
        'visible' {'-bedroomVisible "{0}\capture" -r01Stop "'+$flag+'"'}
        'access' {'-bedroomAccess "{0}"'}
        'transit' {'-bedroomTransit "{0}"'}
        'walkVideo' {'-bedroomTransit "{0}" -transitVideo 1'}
        'prayer' {'-bedroomTransit "{0}" -walkLamp 1'}
        'footing' {'-bedroomFooting "{0}"'}
        'visit' {'-bedroomVisit "{0}"'}
        'native' {'-bedroomNative "{0}\capture"'}
        'review' {'-bedroomReview "{0}"'}
        'detail' {'-envProof "{0}" -envRooms 1 -envSet detail -envGray 0 -envSize '+$Width+' -envAA 1'}
        'bedroom' {'-envProof "{0}" -envRooms 1 -envSet bedroom -envGray 0 -envSize '+$Width+' -envAA 1'}
        'film' {'-bedroomFilm "{0}" -reelRate '+$Rate+' -reelWidth '+$Width}
        default {'-envProof "{0}" -envRooms 1 -envSet '+$(if($group -eq 'duo'){'duo'}else{'layers'})+' -envGray 0 -envSize '+$Width+' -envAA 1'}
    }
    if($group -eq 'native'){$job=$job.Replace('1280 -screen-height 720','2560 -screen-height 1600')}
    $onScreen=$group -in 'smoke','original','visible'
    if($onScreen){$job=$job.Replace('-batchmode ','').Replace('1280 -screen-height 720','1600 -screen-height 1000')}
    if($group -eq 'visible'){$job=$job.Replace('-screen-fullscreen 0 -screen-width 1600 -screen-height 1000','-screen-fullscreen 1 -window-mode borderless -screen-width 2560 -screen-height 1600')}
    $job+=($mode -f $out)
    Write-Output "Start $Version $group"
    $timeout=if($group -eq 'film'){360}elseif($group -eq 'native'){88}else{150}
    if($group -eq 'visible'){$timeout=75}
    Invoke-TDProcess $exe $job $bin $timeout -Visible:$onScreen
    Assert-TDRunning
    $text=Get-Content -LiteralPath $log -Raw -Encoding utf8
    if($text -match 'Exception:|Shader error|ENV FAIL|STUDIO FAIL|Crash!!!'){throw "runtime errors $group"}
    $pattern=switch($group){
        'verify' {'R01_AUDIT checks=\d+ errors=0'}
        'walk' {'Null Device|NullGfxDevice|Null Graphics'}
        'site' {'SITE CHECK total=154 review=\d+'}
        'smoke' {'STUDIO PASS Launch R01 night=False tripod=False cc=True .*hdrProbe=256 ggx=True .*batch=False focused=True cursor=Locked hud=False .*grounded=True'}
        'original' {'STUDIO PASS Launch R01 night=True tripod=False cc=True .*hdrProbe=256 ggx=True .*batch=False .*hud=True .*grounded=True'}
        'visible' {'R01_VISIBLE PASS frames=\d+ callbacks=\d+'}
        'access' {'R01_ACCESS routes=4 errors=0'}
        'transit' {'R01_TRANSIT runs=4 frames=\d+ errors=0'}
        'walkVideo' {'R01_TRANSIT runs=1 frames=\d+ errors=0'}
        'prayer' {'R01_TRANSIT runs=2 frames=\d+ errors=0'}
        'footing' {'R01_FOOTING routes=10 errors=0 frames=\d+'}
        'visit' {'R01_VISIT routes=16 errors=0 frames=\d+'}
        'native' {'R01_NATIVE PASS frames=\d+ submits=\d+ callbacks=\d+'}
        'review' {'R01_REVIEW frames=171 standing=20'}
        'film' {'R01_MOVIE PASS \d+ frames'}
        default {'ENV PASS'}
    }
    if($text -notmatch $pattern){throw "missing marker $group"}
    Write-Output $Matches[0]
    switch($group){
        'verify' {$qa=Import-Csv "$out\qa.csv";if($qa.Count -lt 109 -or ($qa|Where-Object pass -ne 1) -or ($qa|Group-Object face,check|Where-Object Count -ne 1)){throw 'qa records'}}
        'site' {$site=@(Import-Csv "$out\site.csv"|Where-Object id -in 1,2,3,46,51,52);if($site.Count -ne 12 -or ($site|Where-Object result -ne 'PASS') -or ($site|Group-Object face,id|Where-Object Count -ne 1)){throw 'R01 site records'}}
        'walk' {if((Get-Item "$out\walk.txt").Length -lt 500 -or (Select-String -LiteralPath "$out\walk.txt" -Pattern '不对|失败|出错' -Quiet -Encoding utf8)){throw 'walk records'}}
        'access' {$r=Import-Csv "$out\access.csv";if($r.Count -ne 28 -or ($r|Where-Object pass -ne 1)){throw 'access records'}}
    }
}
Assert-TDRunning


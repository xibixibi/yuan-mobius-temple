[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9_.-]+$')][string]$Version,[string]$Groups="shell,duo",[int]$Width=1600,[int]$Samples=1,[string]$Player,[int]$Timeout=600)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=(Get-Item -LiteralPath $w).Parent.FullName
if(!$Player){$Player=Join-Path $w 'U\Build\Win64\圆与莫比乌斯环_环境重制.exe'}
$Player=(Get-Item -LiteralPath $Player).FullName
$flag=Join-Path $root '环境暂停.flag'
$dir=Join-Path $w ('取证\'+$Version)
[IO.Directory]::CreateDirectory($dir)|Out-Null
$dll=Get-ChildItem -Path (Join-Path (Split-Path -Parent $Player) '*_Data\Managed\Assembly-CSharp.dll') -File
if(!$dll){$dll=Get-Item -LiteralPath (Join-Path (Split-Path -Parent $Player) 'GameAssembly.dll')}
$identity=((Get-FileHash $dll.FullName).Hash)
$proof=Join-Path $dir 'assembly.sha256'
if((Test-Path $proof) -and (Get-Content $proof -Raw).Trim() -ne $identity){throw '该证据目录属于旧构建'}
Set-Content -LiteralPath $proof -Encoding ascii -Value $identity
foreach($group in $Groups.Split(',')){
    if(Test-Path -LiteralPath $flag){throw '暂停'}
    if($group -notin 'shell','duo','detail','bedroom','layers','layersDay','layersGray','walk','smoke','verify','film','clay','all'){throw $group}
    $out=Join-Path $dir $group
    if(Test-Path -LiteralPath $out){throw "请用新目录保留证据 $out"}
    [IO.Directory]::CreateDirectory($out)|Out-Null
    $log=Join-Path $out 'player.log'
    $mode=$group
    if($group -eq 'clay'){$mode='duo'}
    if($group.StartsWith('layers')){$mode='layers'}
    $gray=if($group -in 'shell','clay','layersGray'){1}else{0}
    $argv='-batchmode -force-d3d12 -screen-fullscreen 0 -screen-width 1280 -screen-height 720 -logFile "{0}" ' -f $log
    switch($group){
      'walk' {$argv+='-nographics -walktest "'+$out+'\walk.txt"'}
      'smoke' {$argv+='-inspectLaunch "'+$out+'"'}
      'verify' {$argv+='-bedroomProof "'+$out+'"'}
      'film' {$argv+='-bedroomFilm "'+$out+'"'}
      default {$argv+='-envProof "{0}" -envRooms 1 -envSet {1} -envGray {2} -envSize {3} -envAA {4}' -f $out,$mode,$gray,$Width,$Samples}
    }
    $p=Start-Process -FilePath $Player -ArgumentList $argv -WindowStyle Hidden -WorkingDirectory (Split-Path -Parent $Player) -PassThru
    "$group PID=$($p.Id) > $log"
    while(!$p.WaitForExit(750)){
        if((Test-Path -LiteralPath $flag) -or ((Get-Date)-$p.StartTime).TotalSeconds -gt $Timeout){
           if(!$p.HasExited){$p.Kill()}
           throw "停止或超时 $group"
        }
    }
    if(Test-Path -LiteralPath $flag){throw '暂停'}
    Select-String -LiteralPath $log -Pattern 'ENV PASS|LAUNCH PASS|R01_AUDIT|R01_MOVIE|Exception:|Shader error|Error:|FAIL|Direct3D:|Renderer: ' |Select-Object -Last 8 |ForEach-Object{$_.Line.Substring(0,[Math]::Min(225,$_.Line.Length))}
    if($p.ExitCode -ne 0 -or (Select-String -LiteralPath $log -Pattern 'Exception:|Shader error|ENV FAIL' -Quiet)){throw "$group exit=$($p.ExitCode)"}
    if($group -eq 'walk'){if(Select-String "$out\walk.txt" -Pattern '不对|失败|出错' -Quiet){throw '行走未过'};continue}
    if($group -notin 'smoke','verify','film' -and !(Select-String -LiteralPath $log -Pattern 'ENV PASS' -Quiet)){throw "未收到通过标志 $group"}
}

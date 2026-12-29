[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^B[0-9]{2}[a-z]$')][string]$Version,
      [ValidateSet('sample','original','replay')][string]$Mode='sample',
      [ValidatePattern('^[a-zA-Z0-9]+$')][string]$Run='entry')
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$flag=Join-Path (Split-Path -Parent $w) '环境暂停.flag'
function Assert-EntryRunning {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-EntryRunning
$bin="$w\交付\R01_技术内审"
$exe="$bin\圆与莫比乌斯环_环境重制.exe"
$link="$w\交付\寝殿样板间.lnk"
$batch="$w\取证\$Version"
$argsInfo=Import-Csv -LiteralPath "$batch\工程\shortcut.csv"
if((Get-FileHash -LiteralPath $link).Hash -ne $argsInfo.sha256){throw 'different shortcut'}
if((Get-FileHash -LiteralPath "$bin\圆与莫比乌斯环_环境重制_Data\Managed\Assembly-CSharp.dll").Hash -ne (Get-Content "$batch\assembly.sha256" -Raw).Trim()){throw 'wrong package'}
if(Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue){throw 'occupied'}
Assert-EntryRunning
$identity=@(Import-Csv -LiteralPath "$batch\工程\player.csv" |Where-Object {$_.path -match '\\(boot.config|data.unity3d)$'})
if($identity.Count -ne 2){throw 'missing content identity'}
foreach($r in $identity){
    Assert-EntryRunning
    if((Get-FileHash -LiteralPath "$bin\$($r.path)").Hash -ne $r.sha256){throw "different art build $($r.path)"}
}
$out=(New-Item -Path "$batch\$Run" -ItemType Directory).FullName
$env:R01_LOCAL_CAPTURE=$out
$clock=[Diagnostics.Stopwatch]::StartNew()
$proc=$null
try{
    Assert-EntryRunning
    $start=[DateTime]::UtcNow
    if($Mode -eq 'sample'){
        Start-Process -FilePath $link -WindowStyle Normal
    }elseif($Mode -eq 'original'){
        Start-Process -FilePath $exe -WorkingDirectory $bin -WindowStyle Normal
    }else{
        Start-Process -FilePath $exe -ArgumentList $argsInfo.args -WorkingDirectory $bin -WindowStyle Normal
    }
    do{
        $candidate=@(Get-Process -Name 圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq $exe -and $_.StartTime.ToUniversalTime() -ge $start.AddSeconds(-1)})
        if($candidate.Count -eq 1){$proc=$candidate[0];$null=$proc.Handle;break}
        Start-Sleep -Milliseconds 80
    }while($clock.Elapsed.TotalSeconds -lt 8)
    if(!$proc){throw 'player not located'}
    $firstObserved=$null
    while(!$proc.WaitForExit(200)){
        Assert-EntryRunning
        if(!$firstObserved -and (Test-Path "$out\entry.csv")){$firstObserved=$clock.Elapsed.TotalSeconds}
        if($clock.Elapsed.TotalSeconds -gt 100){throw "exit deadline $($proc.Id)"}
    }
    Assert-EntryRunning
    $record="mode=$Mode pid=$($proc.Id) startUTC=$($start.ToString('o')) exit=$($proc.ExitCode) firstFileObservedAt=$firstObserved end=$($clock.Elapsed.TotalSeconds)"
    $record|Out-File "$out\session.txt" -Encoding utf8 -NoClobber
    $record
}finally{if($proc -and !$proc.HasExited){$proc.Kill();$null=$proc.WaitForExit(4500)}}
Assert-EntryRunning


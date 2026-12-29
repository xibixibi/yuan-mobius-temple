[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$Version,
      [Parameter(Mandatory)][ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$Base,[ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$ResumeFailed)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=Split-Path -Parent $w
$stage=Join-Path $w 'U'
$src=Join-Path $root '神殿_寝殿_v0.2\新地编预览_v0.2\_制作源文件\Unity试走工程'
$flag=Join-Path $root '环境暂停.flag'
function Assert-TDRunning {if(Test-Path -LiteralPath $flag){throw '暂停'}}
Assert-TDRunning
$dest=Join-Path $w "取证\$Version"
if(Test-Path -LiteralPath "$stage\Temp\UnityLockfile"){
    if(!$ResumeFailed){throw '检查工作副本锁'}
    # A failed script compilation can leave an unlocked zero-byte sentinel.
    # Never remove it. Ask Windows for exclusive access and let Unity reuse it.
    $lock=[IO.File]::Open("$stage\Temp\UnityLockfile",'Open','Read','None')
    try{if($lock.Length -ne 0){throw 'unexpected Unity lock'}}finally{$lock.Dispose()}
}
if((Test-Path -LiteralPath $dest) -or
   (Get-Process -Name Unity,圆与莫比乌斯环_环境重制 -ErrorAction SilentlyContinue)){throw "版本或进程冲突 $Version"}
$manifest=Import-Csv -LiteralPath "$w\取证\$Base\工程\hashes.csv"
if($manifest.Count -lt 116){throw "缺少基线 $Base"}
if($ResumeFailed){
    if(Test-Path "$w\取证\$ResumeFailed\工程"){throw '不可覆盖已成功批次'}
    foreach($patch in (Import-Csv "$w\取证\$ResumeFailed\overlay.csv")){
        if($patch.base -ne $Base -or (Get-FileHash -LiteralPath "$stage\Assets\$($patch.path)").Hash -ne $patch.after){throw 'failed overlay mismatch'}
        $entry=$manifest|Where-Object file -eq "Assets\$($patch.path)"
        if($entry){if($entry.sha256 -ne $patch.before){throw 'base mismatch'};$entry.sha256=$patch.after}
    }
}
foreach($row in $manifest){
    Assert-TDRunning
    if((Get-FileHash -LiteralPath "$stage\$($row.file)").Hash -ne $row.sha256){throw "工作副本偏离 $Base $($row.file)"}
}
$files=@('Scripts\LoopWalker.cs','Scripts\Lighting\BedroomCycle.cs','Scripts\Lighting\BedroomVisible.cs','Scripts\Lighting\BedroomRetreat.cs','Scripts\Lighting\BedroomReview.cs','Scripts\Lighting\BedroomVisit.cs')
$plugin="$w\工具\性能\交换链"
$dll="$plugin\build\R01Display.dll"
$sha=(Get-FileHash -LiteralPath $dll).Hash
if($sha -ne 'CFDF1CA2B5DDB5963E7B565565232E1430C2A98E42C0B924D6B1C113BDF31B7F'){throw 'DLL identity'}
$plugdest="$stage\Assets\Plugins\x86_64"
Assert-TDRunning
[IO.Directory]::CreateDirectory($plugdest)|Out-Null
Assert-TDRunning
Copy-Item -LiteralPath $dll -Destination "$plugdest\R01Display.dll" -Force
if((Get-FileHash -LiteralPath "$plugdest\R01Display.dll").Hash -ne $sha){throw 'plugin mismatch'}
Assert-TDRunning
New-Item -Path $dest -ItemType Directory |Out-Null
$overlay=foreach($rel in $files){
    $from="$src\Assets\$rel"
    $to="$stage\Assets\$rel"
    $hash=(Get-FileHash -LiteralPath $from).Hash
    $old=if(Test-Path -LiteralPath $to){(Get-FileHash -LiteralPath $to).Hash}else{'new'}
    if($old -ne $hash){Assert-TDRunning; Copy-Item -LiteralPath $from -Destination $to -Force}
    if((Get-FileHash -LiteralPath $to).Hash -ne $hash){throw "覆盖冲突 $rel"}
    [pscustomobject]@{base=$Base;path=$rel;before=$old;after=$hash}
}
Assert-TDRunning
$overlay|Export-Csv -LiteralPath "$dest\overlay.csv" -NoTypeInformation -Encoding utf8
$editor="$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe"
$log=Join-Path $stage ('Build\Env-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$line='-batchmode -nographics -quit -projectPath "{0}" -logFile "{1}" -job-worker-count 3 -executeMethod LoopBuilder.Build -bakeVault -checkBedroomWicks' -f $stage,$log
Assert-TDRunning
$p=Start-Process -FilePath $editor -ArgumentList $line -WorkingDirectory $stage -WindowStyle Hidden -PassThru
"build $Version from $Base pid=$($p.Id) log=$log"
$timer=[Diagnostics.Stopwatch]::StartNew()
try{
    while(!$p.WaitForExit(350)){Assert-TDRunning;if($timer.Elapsed.TotalSeconds -gt 480){throw 'Unity timeout'}}
}finally{if(!$p.HasExited){$p.Kill();if(!$p.WaitForExit(5000)){throw "未确认退出 $($p.Id)"}}}
Assert-TDRunning
Select-String -LiteralPath $log -Pattern 'error CS|Shader error|Exception:|ENVIRONMENT BUILD|R01_SHELL_PASS|R01_BOUNCE'|Select-Object -Last 12|ForEach-Object Line
if($p.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch 'ENVIRONMENT BUILD Succeeded errors=0 warnings=0' -Quiet)){throw "构建失败 $Version"}
foreach($rel in $files){
    if($rel -eq $files[0] -and (!(Select-String -LiteralPath $log -Pattern 'R01_WICK_PASS' -Quiet) -or
        (Select-String -LiteralPath $log -Pattern 'R01_WICK_FAIL' -Quiet) -or
        @(Select-String -LiteralPath $log -Pattern 'R01_BOARD_BIND Fresco').Count -lt 4)){throw '未确认焰体导入或壁画绑定'}
    $meta="$src\Assets\$rel.meta"
    if(!(Test-Path -LiteralPath $meta)){
        Assert-TDRunning
        [IO.File]::Copy("$stage\Assets\$rel.meta",$meta,$false)
    }elseif((Get-FileHash -LiteralPath $meta).Hash -ne (Get-FileHash -LiteralPath "$stage\Assets\$rel.meta").Hash){throw "meta conflict $rel"}
}
Assert-TDRunning
& "$PSScriptRoot\冻结验证清单.ps1" -Version $Version
Assert-TDRunning
$after=Import-Csv -LiteralPath "$dest\工程\hashes.csv"
foreach($r in $manifest|Where-Object {$_.file -like 'Assets\Environment\Models\*'}){
    if(($after|Where-Object file -eq $r.file).sha256 -ne $r.sha256){throw "layer changed $($r.file)"}
}
Assert-TDRunning
$runtime=(Get-Item -Path "$stage\Build\Win64\*_Data\Plugins\x86_64\R01Display.dll").FullName
if((Get-FileHash -LiteralPath $runtime).Hash -ne $sha){throw 'Player missing DXGI plugin'}
Copy-Item -LiteralPath "$plugin\build.ps1","$plugin\R01Display.cpp",$dll,"$plugdest\R01Display.dll.meta" -Destination "$dest\工程"
Assert-TDRunning
Get-FileHash -LiteralPath "$plugin\R01Display.cpp",$dll,$runtime | ForEach-Object {[pscustomobject]@{name=(Split-Path $_.Path -Leaf);sha256=$_.Hash}}|Export-Csv "$dest\工程\native.csv" -Encoding utf8
"PASS $Version elapsed=$($timer.Elapsed.TotalSeconds)"





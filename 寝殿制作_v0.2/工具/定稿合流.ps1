[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$Version,
      [Parameter(Mandatory)][ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$Base,[ValidatePattern('^[A-Z][0-9]{2}[a-z]?$')][string]$ResumeFailed,[switch]$LD06)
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
$files=@('Scripts\LoopWalker.cs','Scripts\Lighting\BedroomFilm.cs','Scripts\Lighting\BedroomAccess.cs',
         'Scripts\Lighting\BedroomTransit.cs','Scripts\Lighting\BedroomFooting.cs','Editor\EnvAssembler.cs','Editor\EnvPalette.cs','Shaders\Stone.shader',
         'Editor\BedroomWickImport.cs','Editor\LoopBuilder.cs','Scripts\Lighting\LightingStudio.cs','Scripts\Lighting\BedroomVisit.cs')
$s=Split-Path -Parent $src
$a=Join-Path $s '环境美术'
$edPath="$w\部门\ED\核验\ED_05_合流\B06.csv"
if((Get-FileHash $edPath).Hash -ne 'B3177CFEE4E1AA2A0B99C2CF0E1503A15008F0C9EA35E98EDEF7BD34A6D48D1D'){throw 'ED_05 changed'}
if(!$LD06){throw 'B06 requires LD_06'}
$ed=Import-Csv $edPath -Encoding utf8
$counts=@{'02'='110564/21/57';'09'='119970/13/64';'42'='105578/1/4';'43'='26780/4/15'}
$art=@('02','09','42','43')
$pass=@('03','04','10','11','22','40')
$expected=@{'09'='5d208a2840f0eb2edf968e039579f049a176050ed1f9eafa59f78caf8b22a36a';'10'='264707603127';'11'='8dacbcca2c5679cd95110e0c54b1cfc5f36a6f77a665a410957dace1ffe299a4'}
$inputs=foreach($f in $ed){
    Assert-TDRunning
    if((Get-FileHash -LiteralPath "$s\$($f.file)").Hash -ne $f.sha256){throw "ED_05 drift $($f.file)"}
    [pscustomobject]@{file=$f.file;sha256=$f.sha256}
}
if((Get-FileHash -LiteralPath "$src\Assets\Shaders\ChapelIrradiance.hlsl").Hash -ne 'E59BDB0D92A12538A72678520D96F41D39587AF77948B5478A893ED8E66AC978'){throw 'LD_04 drift'}
if((Get-FileHash -LiteralPath "$w\部门\AD\收件\E07_03\board-contours.json").Hash -ne '6c232b72c229cfd3a6a95070109a587ef373a89cc95bd8da3098b81405765a72'){throw 'board control drift'}
if((Get-FileHash -LiteralPath "$stage\Assets\新地编\data.json").Hash -ne '1EF162B6BFCE91253F867D06B88F874508813288A88616C821C767122F39693E'){throw 'marker drift'}
foreach($id in $art+$pass){
    Assert-TDRunning
    $source=Get-Item -Path "$a\$($id)_*\build.py"
    $digest=(Get-FileHash -LiteralPath $source.FullName).Hash
    if($expected[$id] -and !$digest.ToLowerInvariant().StartsWith($expected[$id])){throw "artist drift $id"}
    $items=@(Get-ChildItem "$a\$($id)_*\*" -File|Where-Object Extension -in '.py','.json')
    $items+=Get-Item "$a\00_集成\export.py"
    if(((Get-Content "$w\导出记录\Env$id.sha256" -Raw).Trim()) -ne (($items|Sort-Object FullName|Get-FileHash).Hash -join ',')){throw "未导出或制作源变化 $id"}
    foreach($item in $items){$inputs+=[pscustomobject]@{file=$item.FullName.Substring($s.Length+1);sha256=(Get-FileHash -LiteralPath $item.FullName).Hash}}
    $model="$src\Assets\Environment\Models\Env$id"
    $payload=Get-Content -LiteralPath "$model.json" -Encoding UTF8 -Raw|ConvertFrom-Json
    if($payload.module -ne $id -or (Get-FileHash -LiteralPath "$model.fbx").Hash -ne $payload.sha256){throw "pair mismatch $id"}
    $hi=@($payload.objects|Where-Object {$_.room -eq 'R01' -and $_.lod -eq 0})
    $sum=($hi|Measure-Object tri -Sum).Sum
    $slots=($hi|ForEach-Object {$_.mats.Count}|Measure-Object -Sum).Sum
    if($counts[$id] -and "$sum/$($hi.Count)/$slots" -ne $counts[$id]){throw "art geometry mismatch $id $sum"}
    if($id -eq '09' -and ($sum -ne 119970 -or $hi.Count -ne 13 -or $payload.boxes.Count -ne 11)){throw 'ND_06 mismatch'}
    if($id -eq '43' -and ($payload.boxes.Count -or $payload.remove.Count -or ($hi|Where-Object state -ne 'S'))){throw 'invalid screen'}
    if($id -eq '11' -and $sum -ne 39066){throw "AD mismatch $sum"}
    if($id -in $art){$files+="Environment\Models\Env$id.json";$files+="Environment\Models\Env$id.fbx"}
    "Validated $id high=$sum"
}
$files+=@('Shaders\EnvironmentSurface.hlsl','Shaders\ChapelIrradiance.hlsl','Scripts\Lighting\BedroomNative.cs','Scripts\Lighting\BedroomReview.cs','Scripts\Lighting\StudioProof.cs','Scripts\Lighting\BedroomRetreat.cs','Scripts\Lighting\BedroomCycle.cs','Scripts\Lighting\BedroomVisible.cs')
Assert-TDRunning
New-Item -Path $dest -ItemType Directory |Out-Null
Assert-TDRunning
$inputs|Sort-Object file -Unique|Export-Csv -LiteralPath "$dest\source.csv" -Encoding utf8
$plugin="$w\工具\性能\交换链"
$dll="$plugin\build\R01Display.dll"
$sha=(Get-FileHash -LiteralPath $dll).Hash
$plugdest="$stage\Assets\Plugins\x86_64"
if($sha -ne 'CFDF1CA2B5DDB5963E7B565565232E1430C2A98E42C0B924D6B1C113BDF31B7F' -or (Get-FileHash "$plugdest\R01Display.dll").Hash -ne $sha){throw 'native source drift'}
if($LD06){
    Assert-TDRunning
    $ld="$w\取证\T06\对照原件\LD06\ChapelIrradiance.hlsl"
    if((Get-FileHash "$w\部门\LD\收件\LD_06*.patch").Hash -ne '216CC6A6D23C273D51CF5A0F30231E5D3C45C3888CFF5C94596820B33F4A4463'){throw 'LD06 changed'}
    if((Get-FileHash $ld).Hash -ne '448C935F8B068ABBFC239DFC21550DA60A9CECD11C9A48D9734D82DC6B94BCDF'){throw 'LD06 unverified'}
    Copy-Item -LiteralPath $ld -Destination "$dest\ChapelIrradiance.hlsl"
}
$overlay=foreach($rel in $files){
    $from="$src\Assets\$rel"
    if($LD06 -and $rel -eq 'Shaders\ChapelIrradiance.hlsl'){$from="$dest\ChapelIrradiance.hlsl"}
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
    }elseif((Get-FileHash -LiteralPath $meta).Hash -ne (Get-FileHash -LiteralPath "$stage\Assets\$rel.meta").Hash){
        $left=(Get-Content -LiteralPath $meta -Encoding utf8|ForEach-Object {$_.TrimEnd()}) -join [Environment]::NewLine
        $right=(Get-Content -LiteralPath "$stage\Assets\$rel.meta" -Encoding utf8|ForEach-Object {$_.TrimEnd()}) -join [Environment]::NewLine
        if($left -cne $right){throw "meta conflict $rel"}
    }
}
Assert-TDRunning
& "$PSScriptRoot\冻结验证清单.ps1" -Version $Version
Assert-TDRunning
$after=Import-Csv -LiteralPath "$dest\工程\hashes.csv"
foreach($r in $manifest|Where-Object {$_.file -like 'Assets\Environment\Models\*'}){
    if(($r.file -notmatch '\\Env(02|09|42|43)\.') -and ($after|Where-Object file -eq $r.file).sha256 -ne $r.sha256){throw "layer changed $($r.file)"}
}
foreach($item in $overlay){
    if(($after|Where-Object file -eq "Assets\$($item.path)").sha256 -ne $item.after){throw "mismatched build $($item.path)"}
}
Assert-TDRunning
$marks=Get-FileHash -LiteralPath "$stage\Assets\新地编\data.json"
$marks.Hash | Set-Content "$dest\工程\data.sha256" -Encoding ascii
Assert-TDRunning
Select-String -LiteralPath $log -Pattern 'R01_BOARD|R01_WICK|RADIANCE baked|R01_SHELL_PASS|ENVIRONMENT layers='|ForEach-Object Line|Set-Content "$dest\工程\艺术接口.txt" -Encoding utf8
$runtime=(Get-Item -Path "$stage\Build\Win64\*_Data\Plugins\x86_64\R01Display.dll").FullName
if((Get-FileHash -LiteralPath $runtime).Hash -ne $sha){throw 'Player missing DXGI plugin'}
Copy-Item -LiteralPath "$plugin\build.ps1","$plugin\R01Display.cpp",$dll,"$plugdest\R01Display.dll.meta" -Destination "$dest\工程"
Assert-TDRunning
Get-FileHash -LiteralPath "$plugin\R01Display.cpp",$dll,$runtime | ForEach-Object {[pscustomobject]@{name=(Split-Path $_.Path -Leaf);sha256=$_.Hash}}|Export-Csv "$dest\工程\native.csv" -Encoding utf8
"PASS $Version elapsed=$($timer.Elapsed.TotalSeconds)"





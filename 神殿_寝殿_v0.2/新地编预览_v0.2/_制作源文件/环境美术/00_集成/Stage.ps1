[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Destination, [switch]$SceneOnly,[switch]$SkipBake,[switch]$PrepareOnly)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$src=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\Unity试走工程'))
$dest=[IO.Path]::GetFullPath($Destination)
if($dest -eq $src -or $dest.StartsWith($src+'\')){ throw '请将工作副本放在源工程之外。' }
if(!(Test-Path -LiteralPath $dest)){& (Join-Path $src 'Build-Environment.ps1') -PrepareOnly -StageTo $dest}
foreach($f in 'Assets\新地编\data.json','Assets\新地编\整座神殿.fbx'){
   if((Get-FileHash -LiteralPath (Join-Path $src $f)).Hash -ne (Get-FileHash -LiteralPath (Join-Path $dest $f)).Hash){throw '请核对工程基线。'}
}
if(Test-Path (Join-Path $dest 'Temp\UnityLockfile')){throw '目标工作副本已打开。'}
foreach($folder in 'Assets','开发版入口','美术','验收'){
    & robocopy.exe (Join-Path $src $folder) (Join-Path $dest $folder) /E /COPY:DAT /R:2 /W:1 /NFL /NDL /NJH /NJS /NP /XJ /XD __pycache__ | Out-Null
    if($LASTEXITCODE -ge 8){throw "复制失败 $folder"}
}
foreach($file in 'Build-Environment.ps1','Build-Lighting.ps1','Verify-Lighting.py','README.md'){
   Copy-Item -LiteralPath (Join-Path $src $file) -Destination $dest -Force
}
if($PrepareOnly){return}
$unity="$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe"
$mode=if($SceneOnly){'LoopBuilder.Scene'}else{'LoopBuilder.Build'}
$cache=Join-Path $dest 'Build'
[IO.Directory]::CreateDirectory($cache)|Out-Null
$log=Join-Path $cache ('Env-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$argsList='-batchmode -nographics -quit -projectPath "{0}" -logFile "{1}" -job-worker-count 3 -executeMethod {2}' -f $dest,$log,$mode
if(!$SkipBake){$argsList+=' -bakeVault'}
$editor=Start-Process -FilePath $unity -ArgumentList $argsList -WorkingDirectory $dest -WindowStyle Hidden -PassThru
"pid=$($editor.Id) log=$log"
$editor.WaitForExit()
Select-String -LiteralPath $log -Pattern 'ENVIRONMENT |error CS|Exception:|Shader error|LOOP 物件|Exiting batchmode'|ForEach-Object Line | Select-Object -Last 28
if($editor.ExitCode -ne 0){throw "Unity 构建失败。$log"}
if(!$SceneOnly){
  if(!(Select-String -LiteralPath $log -SimpleMatch 'ENVIRONMENT BUILD Succeeded errors=0 warnings=0' -Quiet)){throw "检查警告和构建状态。$log"}
  $target=Join-Path $cache 'Win64'
  foreach($entry in (Get-ChildItem -LiteralPath (Join-Path $dest '开发版入口') -File)){
     Copy-Item -LiteralPath $entry.FullName -Destination $target -Force
  }
}
exit 0
[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9_.-]+$')][string]$Version)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$stage=Join-Path $w 'U'
$dir=Join-Path $w ("取证\"+$Version)
$dst=Join-Path $dir '工程'
if(Test-Path -LiteralPath "$w\..\环境暂停.flag"){throw '暂停'}
if(Test-Path -LiteralPath $dst){throw '已封存'}
$log=(Get-ChildItem "$stage\Build\Env-*.log" |Sort-Object LastWriteTime|Select-Object -Last 1).FullName
if(!(Select-String -LiteralPath $log -Pattern 'ENVIRONMENT BUILD Succeeded errors=0 warnings=0' -Quiet)){throw '当前未完成'}
[IO.Directory]::CreateDirectory($dst)|Out-Null
$files=Get-ChildItem "$stage\Assets\Environment\Models\Env*.json","$stage\Assets\Environment\Models\Env*.fbx","$stage\Assets\Scripts\*.cs","$stage\Assets\Scripts\Lighting\*.cs","$stage\Assets\Shaders\*.shader","$stage\Assets\Shaders\*.hlsl","$stage\Assets\Editor\*.cs","$stage\Assets\Resources\*.asset","$stage\Build\Win64\*_Data\Managed\Assembly-CSharp.dll","$stage\Build\Win64\*.exe" -File
$rows=foreach($f in $files){
 [pscustomobject]@{file=$f.FullName.Substring($stage.Length+1);bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $f.FullName).Hash}
}
$rows|Export-Csv (Join-Path $dst 'hashes.csv') -Encoding utf8 -NoTypeInformation
Copy-Item -LiteralPath $log,"$stage\Build\EnvironmentObjects.csv","$stage\Build\EnvironmentTopology.csv","$stage\glass-bounds.txt" -Destination $dst
Copy-Item -Path "$stage\Assets\Environment\Models\Env*.json" -Destination $dst
Get-Content $log |Select-String 'R01_SHELL_PASS|R01_BOUNCE|R01 Oculus|R01_LAMP|ENVIRONMENT BUILD|ENVIRONMENT layers=' |ForEach-Object{$_.Line}|Set-Content "$dst\关键记录.txt" -Encoding utf8
"已留存 $Version 有 $($rows.Count) 条哈希"

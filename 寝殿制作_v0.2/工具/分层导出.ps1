[CmdletBinding()]
param([Parameter(Mandatory)][string]$Layers,[string]$Stamp=(Get-Date -Format 'MMdd-HHmmss'),[switch]$SkipUnchanged)
$ErrorActionPreference='Stop'
$w=(Get-Item -LiteralPath $PSScriptRoot).Parent.FullName
$root=(Get-Item -LiteralPath $w).Parent.FullName
$s=Join-Path $root '神殿_寝殿_v0.2\新地编预览_v0.2\_制作源文件'
$a=Join-Path $s '环境美术'
$u=Join-Path $s 'Unity试走工程'
$bl='C:\AI\blender-5.3.1-windows-x64\blender.exe'
$log=Join-Path $w '导出记录'
$flag=Join-Path $root '环境暂停.flag'
$env:PYTHONIOENCODING='utf-8'
[IO.Directory]::CreateDirectory($log)|Out-Null
function Get-SourceSignature([string]$id) {
    $items=@(Get-ChildItem -Path (Join-Path $a ($id+'_*\*')) -File | Where-Object {$_.Extension -in '.py','.json'})
    $items+=Get-Item -LiteralPath (Join-Path $a '00_集成\export.py')
    return (($items|Sort-Object FullName|Get-FileHash -Algorithm SHA256).Hash -join ',')
}
$bad=@()
foreach($id in ($Layers -split ',')){
    if(Test-Path -LiteralPath $flag){throw '暂停'}
    if($id -notin '02','03','04','09','10','11','22','40','42','43'){throw "意外层 $id"}
    $sig=Get-SourceSignature $id
    $receipt=Join-Path $log "Env$id.sha256"
    $out=Join-Path $log "$Stamp-Env$id.log"
    $err=Join-Path $log "$Stamp-Env$id.err"
    if($SkipUnchanged -and (Test-Path -LiteralPath $receipt) -and (Get-Content -LiteralPath $receipt -Raw).Trim() -eq $sig){"$id current";continue}
    $argv='--background --factory-startup -t 2 --python-exit-code 1 --python "{0}" -- {1}' -f "$a\00_集成\export.py",$id
    $proc=Start-Process -FilePath $bl -ArgumentList $argv -WindowStyle Hidden -WorkingDirectory $s -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
    while(!$proc.WaitForExit(900)){
        if((Test-Path -LiteralPath $flag) -or ((Get-Date)-$proc.StartTime).TotalSeconds -gt 600){
            if(!$proc.HasExited){$proc.Kill()}
            throw "paused/timeout $id"
        }
    }
    if(Test-Path -LiteralPath $flag){throw '暂停'}
    if($proc.ExitCode -ne 0 -or !(Select-String -Path $out -Pattern '^EXPORTED ' -Quiet) -or (Get-SourceSignature $id) -ne $sig){
        "FAILED OR CHANGED $id $out"
        Get-Content -LiteralPath $out -Tail 9
        Get-Content -LiteralPath $err -Tail 4
        $bad+=$id
        continue
    }
    Set-Content -LiteralPath $receipt -Value $sig -Encoding ascii
    (Select-String -LiteralPath $out -Pattern '^EXPORTED ').Line
}
if($bad.Count -gt 0){throw "复查层 $bad"}

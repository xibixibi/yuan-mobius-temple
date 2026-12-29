# Re-run finite tests on a Windows build. No account, network service or timer.
[CmdletBinding()]
param(
    [ValidateSet('Smoke','Images','Bench','Motion','Media','All','Passages','Repeat','RepeatFsr')][string]$Suite='Smoke',
    [string]$Player,
    [string]$Result,
    [string]$Python='python',
    [string]$Ffmpeg
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$project=Split-Path -Parent $PSScriptRoot
if(!$Player){$Player=Join-Path $project 'Build\Win64\圆与莫比乌斯环_环境重制.exe'}
$Player=(Resolve-Path -LiteralPath $Player).Path
if(!(Test-Path -LiteralPath (Join-Path (Split-Path -Parent $Player) '圆与莫比乌斯环_环境重制_Data\Managed\Assembly-CSharp.dll'))){throw '请指定完整的 Windows 试走程序。'}
if(!$Result){$Result=Join-Path $project ('Build\Review-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))}
$Result=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Result)
if(Test-Path -LiteralPath $Result){throw '请使用新的结果目录。'}
if($Suite -in 'Images','Bench','All','Passages','Repeat','RepeatFsr'){
    & $Python -X utf8 -B -c "import sys,numpy,PIL.Image;assert sys.version_info>=(3,10)"
    if($LASTEXITCODE){throw '请用 -Python 指定已安装 NumPy 和 Pillow 的 Python 3.10 或更新版本。'}
}
if($Ffmpeg -and $Suite -in 'Media','All'){
    $encoders=& $Ffmpeg -hide_banner -encoders 2>&1
    if($LASTEXITCODE -or !($encoders -match 'libx264')){throw '此项编码需要带 libx264 的 FFmpeg。'}
}
$raw=Join-Path $Result '验收\实测数据'
$runner=Join-Path $PSScriptRoot 'PlayerStage.py'
$native=@('-screen-fullscreen','0','-popupwindow','-screen-width','2560','-screen-height','1600','-force-d3d12')
[IO.Directory]::CreateDirectory($raw)|Out-Null
function Invoke-YuanCase {
    param([string]$Label,[string]$Mode,[string[]]$Options=@(),[int]$Width=2560,[int]$Height=1600)
    $dir=Join-Path $raw $Label
    [IO.Directory]::CreateDirectory($dir)|Out-Null
    $params=@('-X','utf8','-B',$runner,$Player)
    if($Mode -ne '-inspectLaunch'){
        $screen=$native.Clone()
        $screen[4]=[string]$Width
        $screen[6]=[string]$Height
        $params+=$screen
    }
    $params+=@($Mode,$dir)+$Options+@('-logFile',(Join-Path $dir 'player.log'))
    Write-Output "正在采集 $Label"
    & $Python @params
    if($LASTEXITCODE){throw "$Label 失败，详见 $dir\player.log"}
    if($Mode -eq '-benchStudio'){
        if(!(Select-String -LiteralPath (Join-Path $dir 'run.log') -SimpleMatch 'exit=0' -Quiet)){throw "性能记录未完成 $Label"}
    }elseif(!(Select-String -LiteralPath (Join-Path $dir 'player.log') -SimpleMatch 'STUDIO PASS' -Quiet)){
        throw "采样未完成 $Label"
    }
}
if($Suite -in 'Smoke','All'){
    $walk=Join-Path $raw 'walk'
    [IO.Directory]::CreateDirectory($walk)|Out-Null
    $line='-batchmode -nographics -walktest "{0}\walk.txt" -logFile "{0}\player.log"' -f $walk
    $p=Start-Process -FilePath $Player -WindowStyle Hidden -WorkingDirectory (Split-Path -Parent $Player) -ArgumentList $line -PassThru
    $p.WaitForExit()
    if($p.ExitCode){throw '原版碰撞回归失败'}
    $log=& $Python -B -X utf8 (Join-Path $project 'Verify-Lighting.py') --walk (Join-Path $walk 'walk.txt')
    if($LASTEXITCODE){throw ($log -join ' ')}
    [IO.File]::WriteAllLines((Join-Path $walk 'gate.txt'),[string[]]$log,[Text.UTF8Encoding]::new($false))
    Invoke-YuanCase 'default' '-inspectLaunch'
    Invoke-YuanCase 'opening' '-inspectLaunch' @('-hour','dawn')
    Invoke-YuanCase 'chapel' '-inspectLaunch' @('-startRoom','6','-hour','dawn','-gallery','1')
    Invoke-YuanCase 'actions' '-driveStudio' @('-controls','1') 1920 1200
    if($Suite -eq 'Smoke'){Invoke-YuanCase 'quick' '-benchStudio' @('-benchQuick','1')}
}
if($Suite -in 'Images','All'){
    foreach($row in @('album all 2560 1600','pairs pairs 2560 1600','tiers compare 2560 1600',
        'panel panel 2560 1600','doors seams 1232 770','sign-front frontSign 1600 1000',
        'signs allSigns 1216 760','landing arrival 1632 1020')){
        $name,$mode,$w,$h=$row.Split(' ')
        Invoke-YuanCase $name '-studioProof' @('-proofMode',$mode) $w $h
        if($name -in 'album','pairs','tiers'){
            $path=if($name -eq 'album'){'高清实机'}elseif($name -eq 'tiers'){'画质对照\四档'}else{'画质对照'}
            $dest=Join-Path $Result $path
            [IO.Directory]::CreateDirectory($dest)|Out-Null
            Get-ChildItem -LiteralPath (Join-Path $raw $name) -File -Filter '*.jpg'|Copy-Item -Destination $dest
        }
    }
    Invoke-YuanCase 'thumbnails' '-studioProof' @('-proofMode','clean') 448 280
    $index=Join-Path $Result '高清实机\索引'
    [IO.Directory]::CreateDirectory($index)|Out-Null
    Get-ChildItem -LiteralPath (Join-Path $raw 'thumbnails') -File -Filter '*.jpg' |
        Where-Object { $_.Name -match '^R(0[1-6]_Dawn|0[7-9]_Night|1[0-5]_Night)_A_D0_Q3\.jpg$' } |
        Copy-Item -Destination $index
}
if($Suite -in 'Bench','All'){
    Invoke-YuanCase 'native' '-benchStudio' @('-benchAll','1')
    Invoke-YuanCase 'fsr' '-benchStudio' @('-benchFSRAll','1')
    Invoke-YuanCase 'levels' '-benchStudio' @('-benchPresets','1')
}
if($Suite -eq 'Repeat'){
    Invoke-YuanCase 'repeat' '-benchStudio' @('-benchAll','1')
}
if($Suite -eq 'RepeatFsr'){
    Invoke-YuanCase 'repeatFsr' '-benchStudio' @('-benchFSRAll','1')
}
if($Suite -in 'Motion','All'){
    Invoke-YuanCase 'moveA' '-driveStudio' @('-hand','0')
    Invoke-YuanCase 'moveB' '-driveStudio' @('-driveBack','1','-hand','1')
    Invoke-YuanCase 'moveFsr' '-driveStudio' @('-driveBack','1','-hand','1','-driveFsr','1')
    Invoke-YuanCase 'sunA' '-driveStudio' @('-hour','dawn','-hand','0','-driveWalk','1')
    Invoke-YuanCase 'sunB' '-driveStudio' @('-hour','dawn','-driveBack','1','-hand','1')
    Invoke-YuanCase 'switch' '-driveStudio' @('-switches','1')
}
if($Suite -in 'Media','All'){
    Invoke-YuanCase 'film' '-studioFilm' @('-framesPerShot','210','-filmRate','60') 1920 1080
    Invoke-YuanCase 'guide' '-driveStudio' @('-guide','1','-guideRate','60') 1920 1080
    if($Ffmpeg){
        $out=Join-Path $Result '影像'
        [IO.Directory]::CreateDirectory($out)|Out-Null
        foreach($prefix in 'film','guide'){
            $title=if($prefix -eq 'film'){'神殿巡礼.mp4'}else{'操作示范.mp4'}
            $pattern=Join-Path (Join-Path $raw $prefix) '%05d.jpg'
            & $Ffmpeg -v error -framerate 60 -start_number 0 -i $pattern -vf 'scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=full:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p' -c:v libx264 -threads 5 -preset medium -crf 16 -profile:v high -an -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -g 120 -movflags +faststart (Join-Path $out $title)
            if($LASTEXITCODE){throw "编码失败 $title"}
        }
    }
}
if($Suite -eq 'Passages'){
    if(!(Test-Path -LiteralPath (Join-Path $project 'Assets\Scripts\Lighting\PassageAudit.cs'))){throw '仅可用于附带验收脚本的独立复核工程。'}
    Invoke-YuanCase 'passages' '-passageAudit' @() 896 560
    & $Python -B -X utf8 (Join-Path $PSScriptRoot 'inspect_passages.py') $Result
    if($LASTEXITCODE){throw '门槛复核失败，请检查逐帧采集。'}
}
$part=if($Suite -eq 'Images'){'image'}elseif($Suite -eq 'Bench'){'perf'}elseif($Suite -eq 'All'){'all'}elseif($Suite -eq 'Repeat'){'repeat'}elseif($Suite -eq 'RepeatFsr'){'repeatFsr'}else{''}
if($part){
    & $Python -B -X utf8 (Join-Path $PSScriptRoot 'inspect_release.py') $Result --part $part
    if($LASTEXITCODE){throw '日志复核失败。'}
}
Write-Output "本轮记录已写入 $Result"

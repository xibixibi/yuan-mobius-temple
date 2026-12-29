# Runs from a versioned V0.2 worktree or the self-contained source delivery.
[CmdletBinding()]
param(
    [string]$Unity = "$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe",
    [switch]$PrepareOnly,
    [switch]$Rebake,
    [string]$StageTo
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$project=[IO.Path]::GetFullPath($PSScriptRoot)
$source=Join-Path $project 'Assets\新地编'
$library=Join-Path $project '..\..\模型\FBX'
$hashes=[ordered]@{
    '整座神殿.fbx'='043D2CA6983B498FD694115C38A302E407F42F343130D00CE522EBC4CDACE8CE'
    '位置点与路线.fbx'='6DB26196D1B2A1A14A9B345B1445F7BF873B0C147E02A362156344E65BE4A2A8'
    'data.json'='1EF162B6BFCE91253F867D06B88F874508813288A88616C821C767122F39693E'
    'colors.json'='EFF1FE043E9D7B237A83B8166452EA54D492646C768466714ABE630327F5770E'
}
foreach($name in $hashes.Keys) {
    $path=Join-Path $source $name
    if(!(Test-Path -LiteralPath $path -PathType Leaf) -and $name.EndsWith('.fbx')){
        $published=Join-Path $library $name
        if(!(Test-Path -LiteralPath $published -PathType Leaf) -or (Get-FileHash -Algorithm SHA256 -LiteralPath $published).Hash -ne $hashes[$name]){
            throw "找不到审核版模型或它仍是 LFS 指针，请先在仓库根目录执行 git lfs pull。缺少 $name"
        }
        Copy-Item -LiteralPath $published -Destination $path
    }
    if((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $hashes[$name]){throw "与 V0.2 审核版文件不一致，已停止生成。$name"}
}
Write-Output '审核版模型、位置、路线、房间和色板均已校验。'
if($StageTo){
    # A short, clean project path also keeps Unity's internal tool paths short.
    $destination=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($StageTo)
    if(Test-Path -LiteralPath $destination){throw "目标目录已经存在，请选一个新目录。$destination"}
    foreach($part in 'Assets','Packages','ProjectSettings','美术','验收','开发版入口') {
        $branch=(Join-Path $project $part)+'\'
        if($destination.StartsWith($branch,[System.StringComparison]::OrdinalIgnoreCase)){throw '请勿把新工程放进要复制的目录。'}
    }
    [IO.Directory]::CreateDirectory($destination)|Out-Null
    foreach($part in 'Assets','Packages','ProjectSettings','美术','验收','开发版入口','Build-Environment.ps1','Build-Lighting.ps1','Verify-Lighting.py','README.md'){
        $item=Join-Path $project $part
        if(Test-Path -LiteralPath $item){Copy-Item -LiteralPath $item -Destination $destination -Recurse}
    }
    $project=$destination
    Write-Output "已创建独立工程 $project"
}
if($PrepareOnly){return}
if(!(Test-Path -LiteralPath $Unity -PathType Leaf)){throw '请安装 Unity 6000.6.12f1 的 Windows Build Support，或用 -Unity 指定编辑器路径。'}
$folder=Join-Path $project 'Build'
[IO.Directory]::CreateDirectory($folder)|Out-Null
$log=Join-Path $folder ('Unity-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
$line='-batchmode -nographics -quit -projectPath "{0}" -logFile "{1}" -job-worker-count 3 -executeMethod LoopBuilder.Build' -f $project,$log
if($Rebake){$line+=' -bakeVault'}
$p=Start-Process -FilePath $Unity -ArgumentList $line -WindowStyle Hidden -WorkingDirectory $project -PassThru
$p.WaitForExit()
$output=Join-Path $folder 'Win64\圆与莫比乌斯环_环境重制.exe'
if($p.ExitCode -ne 0 -or !(Test-Path -LiteralPath $output) -or !(Select-String -LiteralPath $log -SimpleMatch 'ENVIRONMENT BUILD Succeeded errors=0 warnings=0' -Quiet)){
    throw "请查看构建日志 $log"
}
$entries=Join-Path $project '开发版入口'
if(Test-Path -LiteralPath $entries -PathType Container){
    $target=Split-Path -Parent $output
    foreach($item in '01 清晨主殿.cmd','02 清晨试走.cmd','03 窗口试走.cmd','04 四倍抗锯齿.cmd','启动说明.txt'){
        Copy-Item -LiteralPath (Join-Path $entries $item) -Destination $target -Force
    }
}
Write-Output "Windows 构建通过 $output"
Write-Output "日志 $log"

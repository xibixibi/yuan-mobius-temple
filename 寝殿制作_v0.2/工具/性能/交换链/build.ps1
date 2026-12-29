# Standalone x64 build. No vcvars, registry changes or engine launch.
[CmdletBinding()]
param(
    [string]$PluginAPI='C:\Program Files\Unity\Hub\Editor\6000.6.12f1\Editor\Data\PluginAPI',
    [string]$VC='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207',
    [string]$SDK='C:\Program Files (x86)\Windows Kits\10',
    [string]$Version='10.0.26100.0'
)
$ErrorActionPreference='Stop'
function Test-R01WorkAllowed {
    if(Test-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..\..\环境暂停.flag')){throw 'STOP'}
}
Test-R01WorkAllowed
$build=Join-Path $PSScriptRoot 'build'
[IO.Directory]::CreateDirectory($build) | Out-Null
$oldTemp=$env:TEMP
$oldTmp=$env:TMP
$obj=Join-Path $build ("R01_"+[guid]::NewGuid().ToString("N")+".obj")
Push-Location -LiteralPath $build
try {
    $env:TEMP=$build
    $env:TMP=$build
    $bin=Join-Path $VC 'bin\Hostx64\x64'
    $includes=@($PluginAPI,"$VC\include","$SDK\Include\$Version\ucrt","$SDK\Include\$Version\um","$SDK\Include\$Version\shared")
    $argsCl=@('/nologo','/utf-8','/std:c++17','/permissive-','/W4','/O2','/EHsc','/MT','/LD',"/Fo$obj",'/FeR01Display.dll')
    foreach($header in $includes){$argsCl+="/I$header"}
    $argsCl+=@('..\R01Display.cpp','/link','/NOIMPLIB','/NOEXP','/INCREMENTAL:NO','/MACHINE:X64',"/LIBPATH:$VC\lib\x64","/LIBPATH:$SDK\Lib\$Version\ucrt\x64","/LIBPATH:$SDK\Lib\$Version\um\x64",'user32.lib','kernel32.lib')
    Test-R01WorkAllowed
    & "$bin\cl.exe" @argsCl
    Test-R01WorkAllowed
    if($LASTEXITCODE -ne 0){throw 'R01Display build failed'}
    $exports=& "$bin\dumpbin.exe" /nologo /exports R01Display.dll
    if($LASTEXITCODE -ne 0){throw 'dumpbin failed'}
    foreach($entry in 'UnityPluginLoad','UnityPluginUnload','R01DisplayArm','R01DisplayArmLong','R01DisplayEvent','R01DisplayStatus','R01DisplayStop','R01DisplayQpc','R01DisplayFrequency'){
        if(-not ($exports -match "\b$entry\b")){throw "Missing export $entry"}
    }
    $exports
    Get-FileHash -LiteralPath (Join-Path $build 'R01Display.dll') | Select-Object -ExpandProperty Hash
    Test-R01WorkAllowed
} finally {
    $env:TEMP=$oldTemp
    $env:TMP=$oldTmp
    Pop-Location
    if($obj -and (Test-Path -LiteralPath $obj)){
        Test-R01WorkAllowed
        Remove-Item -LiteralPath $obj -Force
    }
}
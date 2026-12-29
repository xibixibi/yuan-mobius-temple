# Compatibility entry point on the dedicated environment branch.
[CmdletBinding()]
param(
    [string]$Unity = "$env:ProgramFiles\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe",
    [switch]$PrepareOnly,
    [switch]$Rebake,
    [string]$StageTo
)
& (Join-Path $PSScriptRoot 'Build-Environment.ps1') @PSBoundParameters
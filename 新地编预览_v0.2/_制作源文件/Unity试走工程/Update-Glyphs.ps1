# 新增中文文本后执行，更新无系统中文字体时的字形集合。
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'Assets\Scripts'
$target = Join-Path $PSScriptRoot 'Assets\StreamingAssets\Fonts\characters.txt'
$set = [System.Collections.Generic.HashSet[char]]::new()
foreach ($value in 32..126) { [void]$set.Add([char]$value) }
$all = [Text.StringBuilder]::new()
foreach ($script in Get-ChildItem -LiteralPath $source -Recurse -Filter '*.cs' -File) {
    [void]$all.Append([IO.File]::ReadAllText($script.FullName))
}
$scene = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Assets\新地编\data.json'))
[void]$all.Append([Regex]::Unescape($scene))
foreach ($match in [Regex]::Matches($all.ToString(),'[^\x00-\x7F]')) {
    $symbol = [char]$match.Value[0]
    if (![char]::IsControl($symbol) -and $symbol -ne [char]0xfeff) { [void]$set.Add($symbol) }
}
$characters = [char[]]$set
[Array]::Sort($characters)
[IO.File]::WriteAllText($target, (-join $characters), [Text.UTF8Encoding]::new($false))
Write-Output "备用字库收录 $($characters.Count) 个字符。"

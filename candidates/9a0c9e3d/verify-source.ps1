[CmdletBinding()]
param([string]$Game=(Join-Path $PSScriptRoot 'game'))
$ErrorActionPreference='Stop'
$Game=(Resolve-Path -LiteralPath $Game).Path
$record=@{}
foreach ($line in Get-Content -LiteralPath (Join-Path $PSScriptRoot 'rc-night.sha256') -Encoding UTF8) {
    $sha,$name=$line -split '  ',2
    $p=Join-Path $Game $name
    if ($record.ContainsKey($name) -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $sha) {throw "Mismatch $name"}
    $record[$name]=$sha
}
$extra=Get-ChildItem -LiteralPath $Game -File -Force -Recurse | Where-Object { $_.FullName -notmatch '\\.godot\\' -and !$record.ContainsKey($_.FullName.Substring($Game.Length+1)) }
if ($extra) {throw "Unexpected files $($extra.FullName)"}
"Verified $($record.Count) project files"

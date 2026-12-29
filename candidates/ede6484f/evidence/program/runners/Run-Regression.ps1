param([Parameter(Mandatory=$true)][string]$Imported, [Parameter(Mandatory=$true)][string]$OutDir, [Parameter(Mandatory=$true)][string]$Editor,[Parameter(Mandatory=$true)][string]$Queue)
$ErrorActionPreference='Stop'
$pin='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124'
$source=(Resolve-Path -LiteralPath $Imported).Path
$root=Split-Path $source
$out=[IO.Path]::GetFullPath($OutDir)
if ((Get-FileHash -LiteralPath "$root/manifest.json").Hash -ne $pin -or !(Test-Path "$root/imported.sha256") -or !(Test-Path "$source/.godot/uid_cache.bin")) {throw "unverified snapshot"}
if ((Test-Path $out) -or $out.StartsWith($root,[StringComparison]::OrdinalIgnoreCase)) {throw "new isolated directory required"}
New-Item -Path $out -ItemType Directory|Out-Null
Copy-Item -LiteralPath $source -Destination "$out/game" -Recurse -Force
$old=@{}
$issues=@()
try {
    foreach($key in 'APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_DATA_HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME'){
        $old[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        New-Item -Path "$out/$key" -ItemType Directory|Out-Null
        [Environment]::SetEnvironmentVariable($key,"$out/$key",'Process')
    }
    try {
        & "$out/game/tests/Verify-Game.ps1" -Editor $Editor -Queue $Queue 2>&1 |Tee-Object -FilePath "$out/driver.log"
    } catch { $issues+=$_.ToString() }
    if ($issues.Count -gt 0 -and (Get-Content "$out/driver.log" -Tail 15|Out-String) -match 'wait timeout|no child started|access denied|already queued'){throw $issues[0]}
    try {
        & "$PSScriptRoot/../ready-ede6484f/tools/Verify-Visual.ps1" -Imported $source -OutDir "$out/probes" -Editor $Editor -Queue $Queue 2>&1 |Tee-Object -FilePath "$out/probes.log"
    } catch { $issues+=$_.ToString() }
    if ($issues.Count) { throw ($issues -join ', ') }
    Write-Output "23+4 COMPLETE"
} finally {
    foreach($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
}

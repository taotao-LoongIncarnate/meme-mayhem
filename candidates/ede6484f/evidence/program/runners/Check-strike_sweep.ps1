param([Parameter(Mandatory=$true)][string]$Editor,[Parameter(Mandatory=$true)][string]$Queue)
$ErrorActionPreference='Stop'
$base=Split-Path $PSScriptRoot
$root=Join-Path $base 'check-ede6484f/sweep_checked'
$inputGame=Join-Path $base 'ready-ede6484f/imported/game'
$log=Join-Path $root 'strike_sweep.log'
if (Test-Path $root){throw "existing evidence"}
New-Item -Path $root -ItemType Directory|Out-Null
Copy-Item -LiteralPath $inputGame -Destination "$root/game" -Recurse -Force
Copy-Item -LiteralPath "$PSScriptRoot/strike_sweep.gd" -Destination "$root/game/"
$old=@{}
try {
    foreach($key in 'APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_DATA_HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME'){
        $old[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        New-Item -Path "$root/$key" -ItemType Directory|Out-Null
        [Environment]::SetEnvironmentVariable($key,"$root/$key",'Process')
    }
    & python -B $Queue -- $Editor --headless --audio-driver Dummy --single-threaded-scene --max-fps 60 --path "$root/game" --log-file $log --script "res://strike_sweep.gd" --quit-after 900 2>&1|Tee-Object -FilePath "$root/strike_sweep-queue.log"
    if ($LASTEXITCODE -ne 0 -or !(Test-Path $log) -or !(Select-String -LiteralPath $log -Pattern 'STRIKE runs=362 pairs=4984 mirrored_mm=0\.0 held=1934 drift_mm=0\.0 cancels=260 errors=0') -or (Select-String -LiteralPath $log -Pattern 'FAIL |ERROR:|WARNING:')){throw 'strike_sweep failed'}
} finally {
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key],'Process')}
}

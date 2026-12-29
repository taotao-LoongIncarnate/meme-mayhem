param([Parameter(Mandatory=$true)][string]$Editor,[Parameter(Mandatory=$true)][string]$Queue)
$ErrorActionPreference='Stop'
$base=Split-Path $PSScriptRoot
$root=Join-Path $base 'check-ede6484f/entry'
$inputGame=Join-Path $base 'ready-ede6484f/imported/game'
$log=Join-Path $root 'parry_entry.log'
if (Test-Path $root){throw "existing evidence"}
New-Item -Path $root -ItemType Directory|Out-Null
Copy-Item -LiteralPath $inputGame -Destination "$root/game" -Recurse -Force
Copy-Item -LiteralPath "$PSScriptRoot/parry_entry.gd" -Destination "$root/game/"
$old=@{}
try {
    foreach($key in 'APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_DATA_HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME'){
        $old[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        New-Item -Path "$root/$key" -ItemType Directory|Out-Null
        [Environment]::SetEnvironmentVariable($key,"$root/$key",'Process')
    }
    & python -B $Queue -- $Editor --headless --audio-driver Dummy --single-threaded-scene --max-fps 60 --path "$root/game" --log-file $log --script "res://parry_entry.gd" --quit-after 900 2>&1|Tee-Object -FilePath "$root/entry-queue.log"
    if ($LASTEXITCODE -ne 0 -or !(Test-Path $log) -or !(Select-String -LiteralPath $log -Pattern 'PARRY_ENTRY seats=2 frames=22 failures=0') -or (Select-String -LiteralPath $log -Pattern 'FAIL |ERROR:|WARNING:')){throw 'entry check failed'}
} finally {
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key],'Process')}
}

$ErrorActionPreference='Stop'
$p = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$n = "$p/.runs/next_fighters"
$l = "$PSScriptRoot/.lab"
New-Item -ItemType Directory -Force -Path "$l/combat","$l/cache","$l/user","$l/local" | Out-Null
Copy-Item -LiteralPath "$n/rig/checks/project.godot","$p/candidates/2b866e6d/game/visual/fighter_motion.gd","$PSScriptRoot/inspect_echo.gd" -Destination "$l"
Copy-Item -LiteralPath "$p/candidates/2b866e6d/game/combat/duel.gd" -Destination "$l/combat"
$env:APPDATA="$l/user"
$env:LOCALAPPDATA="$l/local"
$env:XDG_DATA_HOME="$l/user"
$env:XDG_CONFIG_HOME="$l/local"
$env:XDG_CACHE_HOME="$l/cache"
python -B "$n/tools/run_serial.py" -- "Godot_v4.8-stable_win64_console.exe" --headless --audio-driver Dummy --max-fps 60 --single-threaded-scene --path "$l" --log-file "$PSScriptRoot/headless.log" --script res://inspect_echo.gd --quit-after 30
if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath "$PSScriptRoot/headless.log" -Pattern 'Sampled 26 poses' -Quiet)) { throw "Missing Echo validation output" }





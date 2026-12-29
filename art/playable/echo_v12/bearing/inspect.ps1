$ErrorActionPreference='Stop'
if (!$env:GODOT_48 -or !(Test-Path -LiteralPath $env:GODOT_48)) {throw 'GODOT_48 missing'}
if (Test-Path -LiteralPath "$PSScriptRoot/live_motion.json") {throw 'Use an empty working copy for output'}
$p = if ($env:FIGHTER_PROJECT_ROOT) { $env:FIGHTER_PROJECT_ROOT } else { (Resolve-Path -LiteralPath "$PSScriptRoot/../../../..").Path }
$n = "$p/.runs/next_fighters"
$l = "$PSScriptRoot/.lab"
New-Item -ItemType Directory -Force -Path "$l/combat","$l/cache","$l/user","$l/local" | Out-Null
Copy-Item -LiteralPath "$n/rig/checks/project.godot","$n/motion/contact_fix/fighter_motion.gd","$PSScriptRoot/inspect_echo.gd" -Destination "$l"
Copy-Item -LiteralPath "$p/candidates/eab22801/game/combat/duel.gd" -Destination "$l/combat"
$env:APPDATA="$l/user"
$env:LOCALAPPDATA="$l/local"
$env:XDG_DATA_HOME="$l/user"
$env:XDG_CONFIG_HOME="$l/local"
$env:XDG_CACHE_HOME="$l/cache"
python "$n/tools/run_serial.py" -- "$env:GODOT_48" --headless --audio-driver Dummy --max-fps 60 --single-threaded-scene --path "$l" --log-file "$PSScriptRoot/headless.log" --script res://inspect_echo.gd --quit-after 30
if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath "$PSScriptRoot/headless.log" -Pattern 'Sampled 26 poses' -Quiet)) { throw "Missing Echo validation output" }




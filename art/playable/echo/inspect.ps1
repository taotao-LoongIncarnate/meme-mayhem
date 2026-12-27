param([string]$Project=$env:NEXT_FIGHTERS_PROJECT,[string]$Godot=$env:GODOT_BIN)
$ErrorActionPreference='Stop'
if (!$Project) { $Project="$PSScriptRoot/../../.." }
if (!$Godot) { $Godot=(Get-Command godot -CommandType Application).Source }
$p=(Resolve-Path -LiteralPath $Project).Path
$n="$p/tooling/next_fighters"
$l="$PSScriptRoot/.lab/$([guid]::NewGuid().ToString())/game"
New-Item -ItemType Directory -Force -Path "$l/combat","$l/cache","$l/user","$l/local" | Out-Null
Copy-Item -LiteralPath "$PSScriptRoot/echo.glb" -Destination "$l/.."
Copy-Item -LiteralPath "$n/rig/checks/project.godot","$n/motion/fighter_motion.gd","$PSScriptRoot/inspect_echo.gd" -Destination "$l"
Copy-Item -LiteralPath "$p/candidates/f0d3fa29/game/combat/duel.gd" -Destination "$l/combat"
$env:APPDATA="$l/user"
$env:LOCALAPPDATA="$l/local"
$env:XDG_DATA_HOME="$l/user"
$env:XDG_CONFIG_HOME="$l/local"
$env:XDG_CACHE_HOME="$l/cache"
python -B "$p/.runs/next_fighters/tools/run_serial.py" -- "$Godot" --headless --audio-driver Dummy --max-fps 60 --single-threaded-scene --path "$l" --log-file "$PSScriptRoot/headless.log" --script res://inspect_echo.gd --quit-after 30
if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath "$PSScriptRoot/headless.log" -Pattern 'Sampled 15 poses' -Quiet)) { throw "Missing Echo validation output" }

if ((Select-String -LiteralPath "$PSScriptRoot/headless.log" -Pattern 'ERROR:' -Quiet) -or !(Test-Path -LiteralPath "$l/../live_motion.json")) {throw 'Godot did not produce the requested poses'}
Copy-Item -LiteralPath "$l/../live_motion.json" -Destination "$PSScriptRoot/live_motion.json"

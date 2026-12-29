param([string]$Godot = "Godot_v4.8-stable_win64_console.exe")
$ErrorActionPreference = "Stop"
$game = Join-Path $PSScriptRoot "game"
$reports = Join-Path $PSScriptRoot "reports"
if (!(Test-Path -LiteralPath "$game/project.godot")) { throw "Missing local integration snapshot" }
New-Item -ItemType Directory -Force -Path $reports | Out-Null
foreach ($name in @("inspect_palm","performance_main","performance_compare","night_trajectory","night_cues","throw_symmetry","cross_facing","sweep_response","charged_chords","regression","render_geometry","navigation")) {
    $log = Join-Path $reports "$name.log"
    & $Godot --headless --path $game --max-fps 60 --single-threaded-scene --log-file $log --script "res://tests/$name.gd" --quit-after 600
    if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $log -Pattern "SCRIPT ERROR|ERROR:|FAIL |WARNING:")) { throw "Check $log" }
}
python "$PSScriptRoot/compare.py"
if ($LASTEXITCODE -ne 0) { throw "Check target measurements" }


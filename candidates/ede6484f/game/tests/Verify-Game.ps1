[CmdletBinding()]
param(
    [string] $Editor = "$env:LOCALAPPDATA\Programs\Godot\4.8-stable\Godot_v4.8-stable_win64_console.exe",
    [string] $Queue = $env:FIGHTER_QUEUE,
    [switch] $Pace,
    [switch] $MeasureAudio
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$folder = Join-Path (Split-Path $project) ".runs\verification"
New-Item -Path $folder -ItemType Directory -Force | Out-Null
function Invoke-DuelCheck([string]$Name, [string]$Expected, [string[]]$Options) {
    $log = Join-Path $folder "$Name.log"
    if (!$Queue) { throw "设置 FIGHTER_QUEUE 或传入 -Queue" }
    $output = & python -B $Queue -- $Editor --headless --audio-driver Dummy --single-threaded-scene --max-fps 60 --path $project --log-file $log @Options 2>&1
    $result = $LASTEXITCODE
    $lines = $output | Out-String
    Write-Output $lines
    $content = Get-Content -LiteralPath $log -Raw -Encoding UTF8
    if ($result -ne 0 -or $content -notmatch $Expected -or ($lines+$content) -match 'SCRIPT ERROR|ERROR:|FAIL |WARNING:') {
        throw "Godot $Name failed, see $log"
    }
}
Invoke-DuelCheck "trajectory" "floor .* errors 0" @("--script","tests/night_trajectory.gd")
Invoke-DuelCheck "guard_impact" "GUARD_IMPACT cases=12 checks=\d+ failures=0" @("--script","tests/guard_impact.gd","--quit-after","900")
Invoke-DuelCheck "regression" "RESULT cases=\d+ failures=0" @("--script","tests/regression.gd")
Invoke-DuelCheck "render_geometry" "RENDER cases=\d+ failures=0" @("--script","tests/render_geometry.gd")
Invoke-DuelCheck "charged_chords" "CHORD cases=\d+ failures=0" @("--script","tests/charged_chords.gd")
Invoke-DuelCheck "throw_symmetry" "THROW_SYMMETRY cases=664 failures=0" @("--script","tests/throw_symmetry.gd")
Invoke-DuelCheck "cross_facing" "CROSS pairs=1242 cases=\d+ failures=0" @("--script","tests/cross_facing.gd")
Invoke-DuelCheck "sweep_response" "SWEEP_RESPONSE cases=302 failures=0" @("--script","tests/sweep_response.gd")
Invoke-DuelCheck "ninth_lifetime" "NINTH cases=360 steps=56918 failures=0" @("--script","tests/ninth_lifetime.gd")
Invoke-DuelCheck "fast_pressure" "FAST_PRESSURE cases=\d+ failures=0" @("--script","tests/fast_pressure.gd")
Invoke-DuelCheck "after_round" "AFTER_ROUND cases=290 failures=0" @("--script","tests/after_round.gd")
Invoke-DuelCheck "navigation" "NAV cases=\d+ failures=0" @("--script","tests/navigation.gd")
Invoke-DuelCheck "local_controls" "INPUT cases=\d+ failures=0" @("--script","tests/local_controls.gd")
Invoke-DuelCheck "options" "OPTIONS cases=\d+ failures=0" @("--fixed-fps","60","--script","tests/options.gd","--",$folder)
Invoke-DuelCheck "training" "TRAINING checks=\d+ failures=0" @("--script","training/verify.gd")
Invoke-DuelCheck "audio_hooks" "AUDIO_HOOKS checks=35 failures=0" @("--script","tests/audio_hooks.gd")
Invoke-DuelCheck "camera_full" "CAMERA cases=38 frames=3894 .*ok=true" @("--script","tests/camera_bounds.gd")
Invoke-DuelCheck "camera_half" "CAMERA cases=38 frames=1947 .*ok=true" @("--script","tests/camera_bounds.gd","--","half")
Invoke-DuelCheck "camera_extended" "CAMERA cases=46 frames=.*ok=true" @("--script","tests/camera_bounds.gd","--","expanded")
Invoke-DuelCheck "camera_extended_half" "CAMERA cases=46 frames=.*ok=true" @("--script","tests/camera_bounds.gd","--","expanded","half")
Invoke-DuelCheck "audio_audit" "AUDIO cases=38 checks=2373 failures=0" @("--script","tests/audio_audit.gd")
if ($MeasureAudio) {
    Invoke-DuelCheck "audio_repeat" "AUDIO cases=38 checks=2373 failures=0" @("--script","tests/audio_audit.gd","--","rerun")
    $measurement = & python -B -X utf8 "$PSScriptRoot/audio_measure.py" 2>&1
    $measurement | Set-Content -LiteralPath "$folder/audio-measure.log" -Encoding UTF8
    if ($LASTEXITCODE -ne 0 -or $measurement -notcontains "AUDIO_MEASURE OK") { throw 'Audio measurement failed' }
    Write-Output "AUDIO_MEASURE OK"
}
Invoke-DuelCheck "cues" "CUES assertions=\d+ ticks=\d+ failures=0" @("--script","tests/night_cues.gd")
Invoke-DuelCheck "match" "MATCH COMPLETE" @("--fixed-fps","60","--quit-after","9000","--","--auto")
if ($Pace) { Invoke-DuelCheck "pace" "level=2 n=24" @("--script","tests/pace.gd") }

[CmdletBinding()]
param(
    [string] $Editor = "$env:LOCALAPPDATA\Programs\Godot\4.8-stable\Godot_v4.8-stable_win64_console.exe",
    [switch] $Pace
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$folder = Join-Path (Split-Path $project) ".runs\verification"
New-Item -Path $folder -ItemType Directory -Force | Out-Null
function Invoke-DuelCheck([string]$Name, [string]$Expected, [string[]]$Options) {
    $log = Join-Path $folder "$Name.log"
    $output = & $Editor --headless --single-threaded-scene --path $project --log-file $log @Options 2>&1
    $result = $LASTEXITCODE
    $lines = $output | Out-String
    Write-Output $lines
    $content = Get-Content -LiteralPath $log -Raw -Encoding UTF8
    if ($result -ne 0 -or $content -notmatch $Expected -or ($lines+$content) -match 'SCRIPT ERROR|ERROR:|FAIL |WARNING:') {
        throw "Godot $Name failed, see $log"
    }
}
Invoke-DuelCheck "regression" "RESULT cases=\d+ failures=0" @("--script","tests/regression.gd")
Invoke-DuelCheck "render_geometry" "RENDER cases=\d+ failures=0" @("--script","tests/render_geometry.gd")
Invoke-DuelCheck "charged_chords" "CHORD cases=\d+ failures=0" @("--script","tests/charged_chords.gd")
Invoke-DuelCheck "throw_symmetry" "THROW_SYMMETRY cases=664 failures=0" @("--script","tests/throw_symmetry.gd")
Invoke-DuelCheck "cross_facing" "CROSS pairs=1242 cases=\d+ failures=0" @("--script","tests/cross_facing.gd")
Invoke-DuelCheck "sweep_response" "SWEEP_RESPONSE cases=302 failures=0" @("--script","tests/sweep_response.gd")
Invoke-DuelCheck "ninth_lifetime" "NINTH cases=360 steps=56918 failures=0" @("--script","tests/ninth_lifetime.gd")
Invoke-DuelCheck "navigation" "NAV cases=\d+ failures=0" @("--script","tests/navigation.gd")
Invoke-DuelCheck "local_controls" "INPUT cases=\d+ failures=0" @("--script","tests/local_controls.gd")
Invoke-DuelCheck "options" "OPTIONS cases=\d+ failures=0" @("--fixed-fps","60","--script","tests/options.gd","--",$folder)
Invoke-DuelCheck "training" "TRAINING checks=\d+ failures=0" @("--script","training/verify.gd")
Invoke-DuelCheck "cues" "CUES assertions=\d+ ticks=\d+ failures=0" @("--script","tests/night_cues.gd")
Invoke-DuelCheck "trajectory" "floor .* errors 0" @("--script","tests/night_trajectory.gd")
Invoke-DuelCheck "match" "MATCH COMPLETE" @("--fixed-fps","60","--quit-after","9000","--","--auto")
if ($Pace) { Invoke-DuelCheck "pace" "level=2 n=24" @("--script","tests/pace.gd") }

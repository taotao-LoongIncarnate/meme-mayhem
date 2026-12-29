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
    $output = & $Editor --headless --path $project --log-file $log @Options 2>&1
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
Invoke-DuelCheck "navigation" "NAV cases=\d+ failures=0" @("--script","tests/navigation.gd")
Invoke-DuelCheck "match" "MATCH COMPLETE" @("--fixed-fps","60","--quit-after","9000","--","--auto")
if ($Pace) { Invoke-DuelCheck "pace" "level=2 n=24" @("--script","tests/pace.gd") }

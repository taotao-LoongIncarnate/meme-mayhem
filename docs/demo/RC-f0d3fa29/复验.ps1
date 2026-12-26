[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $Editor,
    [switch] $Export,
    [switch] $PrepareOnly
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot/../../..").Path
$src = Join-Path $repo 'candidates/f0d3fa29'
$bin = Get-Item -LiteralPath $Editor
if ($bin.Name -match '_console\.exe$' -or $bin.Extension -ne '.exe') {throw 'Use the official non-console editor'}
$console = Get-Item -LiteralPath (Join-Path $bin.DirectoryName ($bin.BaseName + '_console.exe'))
if ((Get-FileHash $bin.FullName).Hash -ne '8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c') {throw 'Editor SHA-256 mismatch'}
if ((Get-FileHash $console.FullName).Hash -ne 'ed6b4ff9746751385a42427bc2000307002a220d3672a9aed9c0fea44669527e') {throw 'Console SHA-256 mismatch'}
$work = (New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ("f0-" + [guid]::NewGuid()))).FullName
"Working directory $work"
$engine = New-Item -ItemType Directory -Path "$work/engine"
Copy-Item -LiteralPath $bin.FullName,$console.FullName -Destination $engine.FullName
New-Item -ItemType File -Path "$engine/_sc_" | Out-Null
if ($Export) {
    $templates = Join-Path $env:APPDATA 'Godot/export_templates/4.8.stable'
    $dest = New-Item -ItemType Directory -Path "$engine/editor_data/export_templates/4.8.stable" -Force
    foreach ($file in 'version.txt','windows_release_x86_64.exe','windows_release_x86_64_console.exe') {
        Copy-Item -LiteralPath "$templates/$file" -Destination $dest.FullName
    }
    if ((Get-FileHash "$dest/windows_release_x86_64.exe").Hash -ne '582330ed96d4981bc408e6db5cf2c46033c5e46c43254f229a6ab1ee1711f9eb') { throw 'Template mismatch' }
}
$settings = @{}
try {
    foreach ($name in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS') {
        $settings[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
        $value = if ($name.EndsWith('_NUM_THREADS')) { '1' } else { (New-Item -ItemType Directory -Path "$work/$name").FullName }
        [Environment]::SetEnvironmentVariable($name,$value,'Process')
    }
    $game = "$work/game"
    $ed = Join-Path $engine.FullName $console.Name
    $standard = Join-Path $engine.FullName $bin.Name
    $flags = @('--headless','--audio-driver','Dummy','--single-threaded-scene','--max-fps','60','--path',$game)
    function Invoke-SceneProbe([string]$Name,[string[]]$Options,[string]$Marker) {
        $log = "$work/$Name.log"
        & $ed @flags --log-file $log @Options
        if ($LASTEXITCODE -or !(Test-Path $log) -or (Select-String -LiteralPath $log -Pattern 'ERROR:|WARNING:|FAIL ') -or ($Marker -and !(Select-String -LiteralPath $log -SimpleMatch $Marker))) { throw $Name }
    }
    python -B -X utf8 "$PSScriptRoot/verify_source.py"
    if ($LASTEXITCODE) {throw 'Source failed'}
    Copy-Item -Recurse -LiteralPath "$src/game" -Destination $game
    & "$src/verify-source.ps1" -Game $game
    python -B -X utf8 "$src/checks/pace_inputs.py" --qa "$repo/tooling/combat_qa" --out "$work/qa"
    if ($LASTEXITCODE) {throw 'Timing patch mismatch'}
    if ($PrepareOnly) { 'PREPARE OK'; return }
    Invoke-SceneProbe 'import' @('--import') ''
    & "$game/tests/Verify-Game.ps1" -Editor $ed -MeasureAudio -Pace
    if ($LASTEXITCODE) { throw 'Project failed' }
    Invoke-SceneProbe 'replay' @('--quit-after','30','--script',"$src/checks/replay.gd") 'REPLAY hits=16'
    if ((Get-FileHash "$work/.runs/verification/replay.bin").Hash -ne '3f4e0ebb1fdfd8cac09ac2d20cf80088bcf0cf15c734ffbc2d1a492f447d4bf4') { throw 'Replay mismatch' }
    Invoke-SceneProbe 'shake' @('--quit-after','30','--script',"$src/checks/check_shake.gd") 'SHAKE tests=10 ok=true'
    python -B -X utf8 "$work/qa/verify.py" "$src/game"
    if ($LASTEXITCODE) {throw 'Paced QA failed'}
    foreach ($probe in 'pause','preview') {
        python -B -X utf8 "$src/checks/verify_$probe.py" --editor $standard --game "$src/game" --out "$work/$probe"
        if ($LASTEXITCODE) {throw $probe}
    }
    & "$src/verify-source.ps1" -Game $game
    if ($Export) {
        New-Item -ItemType Directory -Path "$work/isolated" | Out-Null
        $out = "$work/isolated/Meme-Mayhem.exe"
        Invoke-SceneProbe 'export' @('--export-release','Win64',$out) ''
        Get-FileHash -LiteralPath $out
    }
} finally {
    foreach ($name in $settings.Keys) { [Environment]::SetEnvironmentVariable($name,$settings[$name],'Process') }
}

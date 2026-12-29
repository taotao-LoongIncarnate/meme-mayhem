[CmdletBinding()]
param(
    [string] $Editor = "$env:LOCALAPPDATA\Programs\Godot\4.8-stable\Godot_v4.8-stable_win64_console.exe",
    [string] $Queue = $env:FIGHTER_QUEUE,
    [string] $Output
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot
$project = Join-Path $root "game"
$required = "fighters/oath.glb","fighters/echo.glb","visual/fighter_motion.gd"
$absent = @($required | Where-Object { !(Test-Path -LiteralPath (Join-Path $project $_) -PathType Leaf) })
if ($absent.Count) { throw ("FIGHTER_ASSETS 缺少 " + ($absent -join "、")) }
if (!$Queue -or !(Test-Path -LiteralPath $Queue -PathType Leaf)) { throw "请设置 FIGHTER_QUEUE 或传入 -Queue 指向项目共享的 run_serial.py" }
if (!(Test-Path -LiteralPath $Editor -PathType Leaf)) { throw "缺少 Godot 4.8 编辑器" }
if ($Output) {
    $Output = [IO.Path]::GetFullPath($Output)
    if ((Test-Path -LiteralPath $Output) -or [IO.Path]::GetExtension($Output) -ne ".exe") { throw "仅写入全新的 .exe 文件" }
}
$tmp = Join-Path $root (".runs/build-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
$game = Join-Path $tmp "game"
New-Item -ItemType Directory -Path $game | Out-Null
Get-ChildItem -Force -LiteralPath $project | Where-Object Name -ne ".godot" | Copy-Item -Destination $game -Recurse
& python -B -X utf8 "$PSScriptRoot/check_source.py" --game $game
if ($LASTEXITCODE -ne 0) { throw "角色与工程预检不通过" }
function Invoke-Stage([string]$Name, [string[]]$Options) {
    $log = Join-Path $tmp "$Name.log"
    & python -B $Queue -- $Editor --headless --audio-driver Dummy --single-threaded-scene --max-fps 60 --path $game --log-file $log @Options
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $log) -or (Select-String -LiteralPath $log -Pattern 'ERROR:|WARNING:|FAIL ')) { throw "失败 $log" }
}
if ($Output) {
    $templates = "Godot/export_templates/4.8.stable"
    $destination = Join-Path $tmp $templates
    New-Item -ItemType Directory -Path $destination -Force | Out-Null
    foreach ($name in "version.txt","windows_release_x86_64.exe","windows_release_x86_64_console.exe") {
        Copy-Item -LiteralPath (Join-Path $env:APPDATA "$templates/$name") -Destination $destination
    }
}
$old = @{}
try {
    foreach ($key in "APPDATA","LOCALAPPDATA","TEMP","TMP") {
        $old[$key] = [Environment]::GetEnvironmentVariable($key,"Process")
        [Environment]::SetEnvironmentVariable($key,$tmp,"Process")
    }
    Write-Output "Isolated source $game"
    Invoke-Stage "import" @("--import")
    & "$game/tests/Verify-Game.ps1" -Editor $Editor -Queue $Queue
    if ($Output) {
        $result = Join-Path $tmp "Fighters.exe"
        Invoke-Stage "export" @("--export-release","Win64",$result)
        [IO.File]::Copy($result,$Output,$false)
    }
} finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],"Process") }
}

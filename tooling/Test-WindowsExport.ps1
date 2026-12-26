param(
    [string]$Editor = "$env:LOCALAPPDATA\Programs\Godot\4.8-stable\Godot_v4.8-stable_win64.exe"
)
$ErrorActionPreference = 'Stop'
$Editor = (Get-Item -LiteralPath $Editor).FullName
$expected = '4.8.stable.official.6b1d9928d'
$root = Join-Path ([IO.Path]::GetTempPath()) ("GodotWinProbe-" + [guid]::NewGuid().ToString('N'))
$src = Join-Path $root 'src'
New-Item -ItemType Directory -Path $src | Out-Null
Write-Host "Test directory: $root"

function Invoke-GodotProbe([string]$File, [string]$Step, [string[]]$Options) {
    $stdout = Join-Path $root "$Step.stdout.txt"
    $stderr = Join-Path $root "$Step.stderr.txt"
    $arguments = ($Options | ForEach-Object { '"' + $_ + '"' }) -join ' '
    # Keep the process handle so Windows PowerShell also returns a real exit code.
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo.FileName = $File
    $p.StartInfo.Arguments = $arguments
    $p.StartInfo.WorkingDirectory = $root
    $p.StartInfo.UseShellExecute = $false
    $p.StartInfo.CreateNoWindow = $true
    $p.StartInfo.RedirectStandardOutput = $true
    $p.StartInfo.RedirectStandardError = $true
    $p.StartInfo.StandardOutputEncoding = [Text.Encoding]::UTF8
    $p.StartInfo.StandardErrorEncoding = [Text.Encoding]::UTF8
    try {
        [void]$p.Start()
        $outTask = $p.StandardOutput.ReadToEndAsync()
        $errTask = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit(90000)) { $p.Kill(); throw "Timed out: $Step" }
        $code = $p.ExitCode
        [IO.File]::WriteAllText($stdout, $outTask.Result)
        [IO.File]::WriteAllText($stderr, $errTask.Result)
    } finally { $p.Dispose() }
    $log = Get-Content -LiteralPath $stdout,$stderr -Encoding UTF8
    if ($code -ne 0 -or ($log -match '(SCRIPT )?ERROR:')) {
        $log | Write-Host
        throw "$Step failed (exit $code)"
    }
    Write-Host "$Step exit=0"
    return $log
}

$version = (Invoke-GodotProbe $Editor 'version' @('--version') | Out-String).Trim()
if ($version -ne $expected) { throw "Expected $expected, found $version" }
Write-Host "Editor $version"
@'
config_version=5
[application]
config/name="GodotWinProbe"
run/main_scene="res://main.tscn"
[rendering]
renderer/rendering_method="gl_compatibility"
'@ | Set-Content -LiteralPath "$src\project.godot" -Encoding ASCII
@'
[gd_scene load_steps=2 format=3]
[ext_resource type="Script" path="res://main.gd" id="1"]
[node name="Probe" type="Node"]
script = ExtResource("1")
'@ | Set-Content -LiteralPath "$src\main.tscn" -Encoding ASCII
@'
extends Node

func _ready() -> void:
    var info := Engine.get_version_info()
    var mode := "debug" if OS.is_debug_build() else "release"
    var path := OS.get_executable_path().get_basename() + ".result"
    var report := FileAccess.open(path, FileAccess.WRITE)
    if report == null or not OS.has_feature("template") or not OS.has_feature("x86_64"):
        get_tree().quit(2)
        return
    var version := "%d.%d" % [info.major, info.minor]
    if info.patch != 0:
        version += ".%d" % info.patch
    report.store_line("READY %s %s x86_64 %s %s.%s.%s.%s" % [
        OS.get_name(), DisplayServer.get_name(), mode, version,
        info.status, info.build, info.hash.left(9)])
    report.close()
    get_tree().quit(0)
'@ | Set-Content -LiteralPath "$src\main.gd" -Encoding ASCII
@'
[preset.0]
name="Win64"
platform="Windows Desktop"
runnable=true
export_filter="all_resources"
include_filter=""
exclude_filter=""
[preset.0.options]
binary_format/architecture="x86_64"
binary_format/embed_pck=false
application/modify_resources=false
debug/export_console_wrapper=0
'@ | Set-Content -LiteralPath "$src\export_presets.cfg" -Encoding ASCII

$project = @('--headless', '--path', $src)
Invoke-GodotProbe $Editor 'import' ($project + '--import') | Out-Null
foreach ($mode in 'debug','release') {
    $exe = Join-Path $root "$mode.exe"
    Invoke-GodotProbe $Editor "export-$mode" ($project + @("--export-$mode", 'Win64', $exe)) | Out-Null
    $files = Get-Item -LiteralPath $exe,"$root\$mode.pck"
    if ($files[0].Length -eq 0 -or $files[1].Length -eq 0) { throw "Empty export: $mode" }
    Invoke-GodotProbe $exe "run-$mode" @('--headless', '--log-file', "$root\$mode.log") | Out-Null
    $result = (Get-Content -LiteralPath "$root\$mode.result" -Raw).Trim()
    if ($result -cne "READY Windows headless x86_64 $mode $expected") { throw "Unexpected result: $result" }
    Write-Host "$result (exe=$($files[0].Length), pck=$($files[1].Length) bytes)"
}

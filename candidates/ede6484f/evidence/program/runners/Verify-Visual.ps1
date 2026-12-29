[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string]$Imported,
    [Parameter(Mandatory)] [string]$OutDir,
    [string]$Editor=$env:GODOT4,
    [string]$Queue=$env:FIGHTER_QUEUE
)
$ErrorActionPreference="Stop"
if (!(Test-Path -LiteralPath "$Imported/.godot/imported")) { throw "请指定含 .godot 的完整导入副本" }
if (!(Test-Path -LiteralPath $Editor) -or !(Test-Path -LiteralPath $Queue)) { throw "请指定 Godot 4.8 和项目共享串行器" }
if (Test-Path -LiteralPath $OutDir) { throw "请指定空闲的新目录" }
$out=[IO.Path]::GetFullPath($OutDir)
if ($out.StartsWith((Resolve-Path -LiteralPath $Imported).Path,[StringComparison]::OrdinalIgnoreCase)) {throw "测试目录不能是导入副本子目录"}
New-Item -ItemType Directory -Path $out |Out-Null
Copy-Item -LiteralPath $Imported -Destination "$out/game" -Recurse -Force
Copy-Item -Path "$PSScriptRoot/final_probes/*.gd" -Destination "$out/game"
$old=@{}
try {
    foreach($key in "APPDATA","LOCALAPPDATA","TMP","TEMP") {
        $old[$key]=[Environment]::GetEnvironmentVariable($key,"Process")
        [Environment]::SetEnvironmentVariable($key,$out,"Process")
    }
    $checks=[ordered]@{
        'verify'='FINISH pairs=2 checks=\d+ failures=0'
        'knockdown'='KNOCKDOWN frames=12 positions=\d+ failures=0'
        'upper'='UPPER COMPLETE 8'
    }
    if (Test-Path -LiteralPath "$out/game/fonts/ui_fonts.gd") {
        $checks["verify_font"]='RESULT glyphs=\d+ layout=\d+ tests=\d+ failures=0'
    }
    foreach($name in $checks.Keys) {
        $log="$out/$name.log"
        $flags=@('--headless','--audio-driver','Dummy','--single-threaded-scene','--max-fps','60','--path',"$out/game",'--log-file',$log,'--script',"res://$name.gd",'--quit-after','900')
        if ($name -eq 'upper') { $flags+=@('--',"$out/upper.tsv") }
        $output=& python -B $Queue -- $Editor @flags 2>&1
        $rc=$LASTEXITCODE
        $content=Get-Content -Raw -LiteralPath $log
        if ($rc -ne 0 -or $content -notmatch $checks[$name] -or (($output|Out-String)+$content) -match 'ERROR:|WARNING:|FAIL ') {
            throw "专项失败，日志 $log"
        }
        if($name -eq "verify" -and $content -notmatch "BODY calls=216 errors=0"){throw "角色专项缺失"}
        Get-Content -LiteralPath $log -Tail 1
    }
    $rows=@(Import-Csv -LiteralPath "$out/upper.tsv" -Delimiter "`t"|Where-Object { $_.scope -eq "hand_trunk" })
    if ($rows.Count -ne 8) {throw "上挑测试不完整"}
    foreach ($row in $rows) {
        if ($row.steps -eq 26) {
            if ($row.hit -ne 'false' -or [double]$row.min_same_band_gap_px -le 0) {throw "挥空投影仍然重叠"}
        } elseif ($row.hit -ne 'true' -or [double]$row.palm_fx_dx_px -lt 0) {throw "上挑命中或火花缺失"}
    }
    Write-Output "VISUAL OK"
} finally {
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key],"Process")}
}

param([string]$Editor="$env:USERPROFILE/AppData/Local/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64_console.exe")
$ErrorActionPreference="Stop"
Push-Location -LiteralPath $PSScriptRoot
try {
    $dir=$PSScriptRoot.Replace('\','/')
    python -B make_patch.py
    if ($LASTEXITCODE) {throw 'patch context mismatch'}
    foreach($folder in @('game','recheck/game')){
        $tag=$folder.Replace('/','-')
        $extra=@()
        if ($folder -ne 'game') {$extra=@('--',$dir)}
        foreach ($script in @('audit','hooks')){
            if ($script -eq 'hooks') {$extra=@('--',$dir)}
            $log="$dir/evidence/$tag-$script.log"
            & $Editor --headless --audio-driver Dummy --single-threaded-scene --path "$dir/$folder" --log-file $log --script "$dir/$script.gd" @extra
            if ($LASTEXITCODE -ne 0 -or (Select-String -LiteralPath $log -Pattern 'ERROR|WARNING|FAIL ') -or !(Select-String -LiteralPath $log -Pattern 'failures=0')) {throw "Review $log"}
        }
    }
    python -B measure.py
    if ($LASTEXITCODE) {throw 'waveform or routing regression'}
    Write-Output "PASS. See evidence/metrics.json"
} finally {
    Pop-Location
}

[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Editor,
    [Parameter(Mandatory)][string]$Reference,
    [Parameter(Mandatory)][string]$Output,
    [string]$Candidate=(Join-Path $PSScriptRoot '../game')
)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Output){throw 'Choose an unused output directory'}
$work=(New-Item -ItemType Directory -Path $Output).FullName
$script=Join-Path $PSScriptRoot 'replay.gd'
$flags=@('--headless','--audio-driver','Dummy','--single-threaded-scene','--max-fps','60')
$hashes=@{}
foreach($name in 'safe','reference'){
    $source=if($name -eq 'safe'){$Candidate}else{$Reference}
    $folder=(New-Item -ItemType Directory -Path "$work/$name/game").FullName
    $source=(Resolve-Path -LiteralPath $source).Path
    if($folder.StartsWith($source+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Output must be outside the game tree'}
    foreach($item in Get-ChildItem -LiteralPath $source -Force){
        if ($item.Name -ne '.godot'){Copy-Item -Recurse -LiteralPath $item.FullName -Destination $folder}
    }
    $log="$work/$name-import.log"
    & $Editor @flags --path $folder --log-file $log --import | Out-Null
    if ($LASTEXITCODE -or (Select-String -LiteralPath $log -Pattern 'ERROR:|WARNING:')) {throw "$name import"}
    $log="$work/$name.log"
    & $Editor @flags --path $folder --log-file $log --quit-after 30 --script $script | Out-Null
    Get-Content -LiteralPath $log -Tail 3
    if ($LASTEXITCODE -or (Select-String -LiteralPath $log -Pattern 'ERROR:|WARNING:|FAIL ') -or !(Select-String -LiteralPath $log -Pattern '^REPLAY hits=.* ok=true$')){throw "$name replay"}
    $hashes[$name]=(Get-FileHash -LiteralPath "$work/$name/.runs/verification/replay.bin").Hash
    "$name SHA256 "+$hashes[$name]
}
if($hashes.safe -ne $hashes.reference){throw 'Replay differs'}
'PASS identical frame records'

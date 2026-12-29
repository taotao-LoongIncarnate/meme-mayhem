# Run one step only, from a copy with the original project hierarchy.
param([Parameter(Mandatory=$true)][string]$Blender,[Parameter(Mandatory=$true)][ValidateSet('old','L','R','native','pack','carve','readback','slices','photos','publish')][string]$Step)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$root=(Resolve-Path '../../..').Path
$q=Join-Path $root '.runs/next_fighters/tools/run_serial.py'
$T=Join-Path $root '.runs/next_fighters/maquette_faces'
if (-not (Test-Path $T)) {New-Item -ItemType Directory -Path $T | Out-Null}
$env:TEMP=$T
$env:TMP=$T
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:BLENDER_USER_RESOURCES=Join-Path $T 'profile'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:CUDA_VISIBLE_DEVICES='-1'
python $q --status
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
if ($Step -eq 'publish') {
    python -B -X utf8 publish.py
    exit $LASTEXITCODE
}
if ($Step -in 'old','L','R','pack') {
    $script=if ($Step -eq 'old'){'visual.py'}elseif($Step -eq 'pack'){'pack.py'}else{'study_hand.py'}
    $task=@('python','-B','-X','utf8',$script,$Step)
} else {
    $script=if ($Step -eq 'native'){'join_native.py'}else{"$Step.py"}
    $task=@($Blender,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',$script,'--',$Step)
}
python -B $q --plan -- @task
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
python -B $q --require-review -- @task
exit $LASTEXITCODE

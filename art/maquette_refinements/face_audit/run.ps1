# Requires PowerShell 7, Blender 4.5.18, Python, numpy, Pillow. Run one step at a time.
param([Parameter(Mandatory=$true)][string]$Blender,[Parameter(Mandatory=$true)][ValidateSet('source','group1','group2','group3','trial','tongue','index','build','verify','studio','compare','repair','checkfinal','proof','contact','confirm','handproof','publish')][string]$Step,[ValidateSet('04','61')][string]$Id='04')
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
if ($Step -in 'build','verify','studio','compare','repair','checkfinal','proof','contact','confirm','handproof') {
  $env:OMP_NUM_THREADS='2'
  $script=if ($Step -in 'build','studio'){'rebuild.py'}elseif($Step -eq 'handproof'){'proof.py'}elseif($Step -eq 'repair'){'cleanup.py'}else{"$Step.py"}
  python $q -- $Blender -b -t 2 --factory-startup --python-exit-code 1 -P $script -- $Step $Id
} elseif ($Step -in 'source','group1','group2','group3') {
  $groups=@{source='source';group1='01 03 12 16 43 09';group2='02 04 05 14 19 41';group3='30 55 61 67 69 95'}
  $ids=$groups[$Step].Split(' ')
  python $q -- python -B -X utf8 inspect_faces.py @ids
} else {python $q -- python -B -X utf8 "$Step.py"}
exit $LASTEXITCODE

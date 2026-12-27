# PowerShell 7. Run from this folder. Use an isolated copy to rebuild.
param(
  [Parameter(Mandatory=$true)][string]$Project,
  [Parameter(Mandatory=$true)][string]$Blender,
  [ValidateSet('model','oldPortrait','newClose','newPortrait','newViews','newHands','newStudio','newDetail','check','report','sheets')][string]$Step='check'
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Project).Path
$program=(Resolve-Path -LiteralPath $Blender).Path
$src=Join-Path $root 'art/maquettes/yu'
$q=Join-Path $root '.runs/next_fighters/tools/run_serial.py'
Set-Location -LiteralPath $PSScriptRoot
if ($PSScriptRoot -eq $src) { throw 'Use a separate directory for this edition.' }
$env:OMP_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='1'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:PYTHONDONTWRITEBYTECODE='1'
$tmp=Join-Path $PSScriptRoot '.runs'
if (-not (Test-Path $tmp)) { New-Item -ItemType Directory -Path $tmp | Out-Null }
$env:TMP=$tmp
$env:TEMP=$tmp
$env:BLENDER_USER_RESOURCES=Join-Path $tmp 'profile'
if ($Step -eq 'sheets') {
  python -B sheets.py $src
  exit $LASTEXITCODE
}
$script='render.py'
$extra=@()
switch($Step) {
  'model' { $script='sculpt.py' }
  'oldPortrait' { $extra=@($src) }
  'check' { $script='verify.py'; $extra=@('--reference',$src) }
  'report' { $script='verify.py'; $extra=@('--reference',$src,'--images') }
}
python $q --status
if ($LASTEXITCODE -ne 0) {exit $LASTEXITCODE}
python $q -- $program -b -t 2 --factory-startup --python-exit-code 1 -P $script -- $Step @extra
exit $LASTEXITCODE

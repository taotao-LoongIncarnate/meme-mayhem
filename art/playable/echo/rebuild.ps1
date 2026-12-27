param([ValidateSet('final','check','skull','pose')][string]$View='final',
      [string]$Project=$env:NEXT_FIGHTERS_PROJECT,[string]$Blender=$env:BLENDER_BIN)
$ErrorActionPreference='Stop'
if (!$Project) { $Project="$PSScriptRoot/../../.." }
$env:NEXT_FIGHTERS_PROJECT=(Resolve-Path -LiteralPath $Project).Path
if (!$Blender) { $Blender=(Get-Command blender -CommandType Application).Source }
$q=Join-Path $env:NEXT_FIGHTERS_PROJECT '.runs/next_fighters/tools/run_serial.py'
if (!(Test-Path -LiteralPath $q)) {throw 'Restore the shared queue before building.'}
Set-Location -LiteralPath $PSScriptRoot
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:BLENDER_USER_RESOURCES="$PSScriptRoot/.lab/profile"
python -B "$q" -- "$Blender" -b -t 2 --factory-startup --python-exit-code 1 -P "$PSScriptRoot/echo.py" -- $View
if ($LASTEXITCODE -ne 0) {throw "Blender exited $LASTEXITCODE"}
if ($View -ne 'skull') {
    python -B "$PSScriptRoot/audit.py"
    if ($LASTEXITCODE) {throw 'Audit failed'}
}

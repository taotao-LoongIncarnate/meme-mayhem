param([Parameter(Mandatory=$true)][string]$Editor,[Parameter(Mandatory=$true)][string]$Queue)
$ErrorActionPreference='Stop'
& "$PSScriptRoot/Check-Entry.ps1" -Editor $Editor -Queue $Queue
& "$PSScriptRoot/Check-boundary.ps1" -Editor $Editor -Queue $Queue
& "$PSScriptRoot/Check-strike_sweep.ps1" -Editor $Editor -Queue $Queue
Write-Output "SUPPLEMENT COMPLETE"

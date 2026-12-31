param([string]$Workspace=(Join-Path $env:USERPROFILE 'Documents/FlightlineDev'),[switch]$Resume)
$ErrorActionPreference='Stop'
$seed=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$arguments=@((Join-Path $PSScriptRoot 'setup_gamepc.py'),'--source',$seed,'--workspace',$Workspace)
if($Resume){$arguments+='--resume'}
& (Join-Path $seed 'FdmRuntime/python/python.exe') @arguments
if($LASTEXITCODE -ne 0){throw 'Setup did not complete; inspect the error. Source files already copied remain intact.'}

param([switch]$Automatic)
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$arguments=@((Join-Path $PSScriptRoot 'run_backup.py'))
if($Automatic){$arguments+='--automatic'}
& (Join-Path $root 'FdmRuntime/python/python.exe') @arguments
if($LASTEXITCODE -ne 0){throw 'Backup failed; local source was preserved. See Saved/DevelopmentStorage/last-backup-error.json.'}

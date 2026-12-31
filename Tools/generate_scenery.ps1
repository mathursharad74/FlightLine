param(
 [ValidateSet('run','status','plan','preflight')][string]$Action='run',
 [string]$Profile='SceneryProfiles/northeast-great-lakes.json',
 [switch]$Resume,
 [string]$Through='validate'
)
$ErrorActionPreference='Stop'
$project=(Resolve-Path -LiteralPath (Split-Path $PSScriptRoot -Parent)).Path
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
if(!(Test-Path -LiteralPath $python)){$python=(Get-Command python -ErrorAction Stop).Source}
Push-Location -LiteralPath $project
try {
 $arguments=@('Tools/scenery.py',$Action,'--profile',$Profile,'--through',$Through)
 if($Resume){$arguments+='--resume'}
 & $python @arguments
 if($LASTEXITCODE -ne 0){throw "Scenery generator stopped with exit $LASTEXITCODE. Inspect the active stage log; no release was promoted."}
} finally {Pop-Location}

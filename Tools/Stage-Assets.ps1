param([string]$NativeRoot = (Join-Path $PSScriptRoot '../../Flightline-Native'), [string]$PythonPath = '')
$ErrorActionPreference = 'Stop'
$NativeRoot = (Resolve-Path -LiteralPath $NativeRoot).Path
if (!$PythonPath) { $PythonPath = Join-Path $NativeRoot 'fdm/python/python.exe' }
if (!(Test-Path -LiteralPath $PythonPath)) { throw 'Provide -PythonPath pointing to Python 3.11 or newer.' }
& $PythonPath (Join-Path $PSScriptRoot 'stage_assets.py') --native $NativeRoot
if ($LASTEXITCODE -ne 0) { throw 'Asset staging failed.' }

param([string]$EngineRoot, [switch]$ImportAssets, [switch]$Package, [string]$ArchiveDirectory)
$ErrorActionPreference='Stop'
$projectFile=Join-Path $PSScriptRoot 'Flightline.uproject'
if (-not $EngineRoot) {
 $registryRoot=Get-ItemProperty 'HKLM:\SOFTWARE\EpicGames\Unreal Engine\5.8' -ErrorAction SilentlyContinue
 if ($registryRoot) { $EngineRoot=$registryRoot.InstalledDirectory }
 if (-not $EngineRoot -and (Test-Path 'C:\Program Files\Epic Games\UE_5.8')) { $EngineRoot='C:\Program Files\Epic Games\UE_5.8' }
}
if (-not $EngineRoot) { throw 'Unreal Engine is missing. Install UE5.8 in Epic Games Launcher, or pass -EngineRoot with its installed folder.' }
$buildScript=Join-Path $EngineRoot 'Engine\Build\BatchFiles\Build.bat'
$editor=Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
if (-not (Test-Path -LiteralPath $buildScript)) { throw 'EngineRoot must contain Engine\Build\BatchFiles\Build.bat.' }
& $buildScript FlightlineEditor Win64 Development $projectFile -WaitMutex -NoHotReloadFromIDE -gather
if ($LASTEXITCODE -ne 0) { throw 'Unreal C++ compilation failed. Inspect the UnrealBuildTool output.' }
if ($ImportAssets) {
 $importScript=Join-Path $PSScriptRoot 'Tools\import_assets.py'
 & $editor $projectFile ('-ExecutePythonScript='+$importScript) -unattended -nop4 -nosplash -NullRHI
 if ($LASTEXITCODE -ne 0) { throw 'Unreal asset import failed.' }
 $reportFile=Join-Path $PSScriptRoot 'Saved\Flightline-asset-import.json'
 $mapFile=Join-Path $PSScriptRoot 'Content\Flightline\Maps\Logan.umap'
 if (-not (Test-Path $mapFile)) { throw 'Logan map was not produced; inspect asset import log.' }
 $configFile=Join-Path $PSScriptRoot 'Config\DefaultEngine.ini'
 (Get-Content $configFile -Raw).Replace('/Engine/Maps/Entry','/Game/Flightline/Maps/Logan') | Set-Content $configFile -Encoding utf8
}
if ($Package) {
 # Runtime dependency wildcard expansion is cached in the target makefile.
 # Refresh the game receipt after acquiring new offline pack directories.
 & $buildScript Flightline Win64 Development $projectFile -WaitMutex -NoHotReloadFromIDE -gather
 if ($LASTEXITCODE -ne 0) { throw 'Game dependency receipt refresh failed.' }
 $uat=Join-Path $EngineRoot 'Engine\Build\BatchFiles\RunUAT.bat'
 $archive=if ($ArchiveDirectory) { [IO.Path]::GetFullPath($ArchiveDirectory,$PSScriptRoot) } else { Join-Path $PSScriptRoot 'WindowsBuild' }
 & $uat BuildCookRun ('-project='+$projectFile) -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive ('-archivedirectory='+$archive) -utf8output
 if ($LASTEXITCODE -ne 0) { throw 'Unreal Windows packaging failed.' }
 foreach ($releaseFile in @('CREDITS.txt','Launch-Quest3S.cmd','Launch-Desktop.cmd','VR-QUEST3S.md','NORTHEAST-TERRAIN.md','MONTREAL-GUIDES.md','ALPINE-SNOW.md','REGIONAL-CITIES.md','TOWNS.md')) { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $releaseFile) -Destination $archive -Force }
}


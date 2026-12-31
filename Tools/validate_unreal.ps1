param([string]$EngineRoot='C:\Program Files\Epic Games\UE_5.8')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
$editor=Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project=Join-Path $projectRoot 'Flightline.uproject'
$report=Join-Path $projectRoot 'Saved\Automation\Flightline'
$log=Join-Path $PSScriptRoot 'unreal-automation.log'
if (!(Test-Path -LiteralPath $editor)) {throw "Unreal command editor missing: $editor"}
# Requires a newly compiled Editor module. NullRHI tests real engine C++ logic, not rendered visuals.
$runStarted=[DateTime]::UtcNow
& $editor $project '-unattended' '-nullrhi' '-nosound' '-nop4' '-nosplash' '-stdout' '-FullStdOutLogOutput' '-ExecCmds=Automation RunTests Flightline.' '-TestExit=Automation Test Queue Empty' "-ReportExportPath=$report" "-abslog=$log"
if ($LASTEXITCODE -ne 0) {throw "Unreal automation exited $LASTEXITCODE; inspect $log"}
$reportJson=Join-Path $report 'index.json'
if (!(Test-Path -LiteralPath $reportJson)) {throw 'Unreal produced no automation report; tests cannot be counted as passed.'}
if ((Get-Item -LiteralPath $reportJson).LastWriteTimeUtc -lt $runStarted) {throw 'Unreal automation report is stale; this run produced no current evidence.'}
$result=Get-Content -LiteralPath $reportJson -Raw | ConvertFrom-Json
$completed=$result.succeeded+$result.succeededWithWarnings
if ($result.failed -gt 0 -or $completed -lt 34 -or $result.notRun -gt 0) {throw "Unreal automation failed or skipped required tests; inspect $reportJson"}
$required=@('Flightline.Scenery.TownSearch','Flightline.Scenery.RegionalCities','Flightline.Terrain.AlpineSnow','Flightline.Navigation.MontrealGates','Flightline.Terrain.ReliefAndShorelineVisuals','Flightline.Scenery.AsphaltMipSafety','Flightline.Scenery.BridgeAndRoadContinuity','Flightline.Scenery.LandmarkCoordinates','Flightline.VR.SessionSafetyGate','Flightline.VR.CameraAndJoystickIsolation','Flightline.Session.ValidatedPersistence','Flightline.Session.MissionLifecycle','Flightline.Combat.F16AdversaryMesh','Flightline.Combat.DogfightRules','Flightline.Fighter.CockpitConstruction','Flightline.Controls.JoystickMapping','Flightline.Input.JoystickControlSafety','Flightline.Audio.ProceduralTelemetry','Flightline.Cockpit.GaugeCalibration','Flightline.Cockpit.OpaqueCabinCoverage','Flightline.Cockpit.RenderMeshIntegrity','Flightline.Pawn.TelemetryResetAndIndependentView','Flightline.Scenery.RoadTrafficMotion','Flightline.Scenery.RoadSurfaceContact','Flightline.Scenery.RunwayLightColors','Flightline.Scenery.VegetationSourceMasks','Flightline.Scenery.VegetationMeshWinding','Flightline.Scenery.VegetationUVStreaming','Flightline.Scenery.VegetationWorkerCandidates','Flightline.Scenery.WeatherContract','Flightline.Terrain.RegionalGeodesy','Flightline.Terrain.RegionalRenderedHeight','Flightline.Terrain.ElevationSampling','Flightline.Terrain.RenderedTriangleConsistency')
foreach ($identity in $required) {
 $test=@($result.tests | Where-Object { $_.fullTestPath -eq $identity })
 if ($test.Count -ne 1 -or $test[0].state -ne 'Success') { throw "Required test did not pass: $identity" }
}
Write-Output "Unreal automation succeeded: $completed tests ($($result.succeededWithWarnings) with warnings). Report: $reportJson"









param(
 [ValidateSet('Mission','Combat','Cabin','Exterior')][string[]]$Only=@('Mission','Combat','Cabin','Exterior'),
 [string]$BuildDirectory,
 [string]$ResultDirectory,
 [switch]$Desktop
)
$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
if(!$BuildDirectory){$BuildDirectory=Join-Path $project 'WindowsBuild'}
$BuildDirectory=(Resolve-Path -LiteralPath $BuildDirectory).Path
if(!$ResultDirectory){$ResultDirectory=Join-Path $project ('Saved/Validation/PlayerLoop-'+(Get-Date -Format yyyyMMdd-HHmmss))}
$ResultDirectory=[IO.Path]::GetFullPath($ResultDirectory)
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe'
$saved=Join-Path $BuildDirectory 'Flightline/Saved/Validation'
if(!(Test-Path -LiteralPath $exe)){throw "Game executable missing: $exe"}
if(Get-Process Flightline -ErrorAction SilentlyContinue | Where-Object {$_.Path -and $_.Path.StartsWith($BuildDirectory+'\',[StringComparison]::OrdinalIgnoreCase)}){throw 'Exit the running packaged simulator before starting the validation fixtures.'}
[IO.Directory]::CreateDirectory($ResultDirectory)|Out-Null
$views=@('forward-wide','left','right','rear','floor','roof','lean-left','lean-right','lean-forward-floor','lean-rear-roof','panel-close','panel-oblique','door-left-framed','door-right-framed','left-console','right-console','sun-direct','sun-edge','sun-away')
$fixtures=@{
 Mission=@{Args='-FlightlineMissionValidation';Timeout=75;Files=@('mission-menu.png','unreal-mission-menu.json')}
 Combat=@{Args='-FlightlineDogfightValidation';Timeout=100;Files=@('dogfight-radar-search.png','dogfight-contact.png','dogfight-flight.png','unreal-dogfight.json')}
 Cabin=@{Args='-FlightlineCapture -FlightlineCabinCapture';Timeout=150;Files=@('unreal-cabin-gap-review.json')+@($views|ForEach-Object{"cabin-$_.png"})}
 Exterior=@{Args='-FlightlineEnemyShowcase';Timeout=85;Files=@('enemy-f16-front-quarter.png','enemy-f16-belly.png','enemy-f16-rear-quarter.png')}
}
$results=@()
foreach($name in $Only){
 $case=$fixtures[$name];$start=Get-Date;$log=Join-Path $ResultDirectory "$name-runtime.log"
 $arg="$($case.Args) -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -ExecCmds=DisableAllScreenMessages -abslog=`"$log`""
 if($Desktop){$arg+=' -nohmd -FlightlineDesktop'}
 $game=Start-Process -FilePath $exe -ArgumentList $arg -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
 if(!$game.WaitForExit(1000*$case.Timeout)){Stop-Process -Id $game.Id -Force;throw "$name timed out. Log: $log"}
 $game.Refresh()
 foreach($file in $case.Files){$path=Join-Path $saved $file;if(!(Test-Path -LiteralPath $path) -or (Get-Item -LiteralPath $path).LastWriteTimeUtc -lt $start.ToUniversalTime()){throw "$name did not produce fresh $file; game exit $($game.ExitCode); log $log"};Copy-Item -LiteralPath $path -Destination $ResultDirectory -Force}
 if($game.ExitCode -ne 0){throw "$name failed with game exit $($game.ExitCode). Fresh evidence: $ResultDirectory"}
 if(Select-String -LiteralPath $log -Pattern 'Fatal error:|Ensure condition failed:|Failed to compile Material|Please fix material usage flag InstancedStaticMeshes' -Quiet){throw "$name reported a runtime/material error: $log"}
 if($name -eq 'Combat'){$report=Get-Content -LiteralPath (Join-Path $ResultDirectory 'unreal-dogfight.json') -Raw | ConvertFrom-Json;if(!$report.passed){throw 'The closed-loop pilot did not pass.'}}
 if($name -eq 'Mission'){$report=Get-Content -LiteralPath (Join-Path $ResultDirectory 'unreal-mission-menu.json') -Raw | ConvertFrom-Json;if(!$report.passed){throw 'The mission/menu/reset workflow did not pass.'}}
 if($name -eq 'Cabin'){$report=Get-Content -LiteralPath (Join-Path $ResultDirectory 'unreal-cabin-gap-review.json') -Raw | ConvertFrom-Json;if($report.captures.Count -ne $views.Count){throw 'Cabin capture did not finish all poses.'}}
 $results+=[PSCustomObject]@{fixture=$name;exit_code=$game.ExitCode;files=$case.Files}
 Write-Output "$name passed; fresh files copied to $ResultDirectory"
}
[PSCustomObject]@{executable=$exe;binary_write_time_utc=(Get-Item -LiteralPath $exe).LastWriteTimeUtc;fixtures=$results;note='Inspect the fresh images; existence is not visual acceptance.'} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $ResultDirectory 'manifest.json') -Encoding utf8

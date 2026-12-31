param([string]$BuildDirectory=(Join-Path (Split-Path $PSScriptRoot -Parent) 'WindowsBuild-VR-Candidate'))
$ErrorActionPreference='Stop';$r=Split-Path $PSScriptRoot -Parent;$out=Join-Path $r 'Saved/Validation/MontrealGuides-20261215';New-Item -ItemType Directory -Path $out -Force | Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe'
$start=[DateTime]::UtcNow;$log=Join-Path $out 'render.log'
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineRouteReview -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force;throw 'Owned route review timed out'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Route review failed'}
foreach($name in @('route-guide-0.png','route-guide-1.png','route-guide-2.png','route-guides.json')){$src=Join-Path $BuildDirectory ('Flightline/Saved/Validation/'+$name);if(!(Test-Path -LiteralPath $src) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw "Missing fresh route evidence: $name"};Copy-Item -LiteralPath $src -Destination $out -Force}
$j=Get-Content (Join-Path $out 'route-guides.json') -Raw | ConvertFrom-Json
if($j.gates -lt 100 -or $j.altitude_m -ne 3048 -or $j.rendered_beams -ne 4 -or $j.views_requested -ne 3){throw 'Unexpected route rendering report'}
if(Select-String -LiteralPath $log -Pattern 'Fatal error:|Ensure condition failed:|Failed to compile Material' -Quiet){throw 'Runtime route failure'}
Write-Output 'Three cooked gate views saved; visual inspection required.'
$log=Join-Path $out 'flight.log';$start=[DateTime]::UtcNow
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineLiveFlightBenchmark -FlightlineLiveFlightSeconds=60 -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force;throw 'Owned route-enabled flight timed out'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Moving flight failed'}
$src=Join-Path $BuildDirectory 'Flightline/Saved/Validation/unreal-live-flight-performance.json';if((Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw 'Stale flight evidence'};Copy-Item -LiteralPath $src -Destination $out -Force
$j=Get-Content -LiteralPath $src -Raw|ConvertFrom-Json;if(!$j.solver_ready -or $j.distance_m -lt 5000 -or $j.hitches_over_50ms.Count -gt 0){throw 'Moving flight failed acceptance'}
Write-Output "Route-enabled flight: $($j.distance_m)m, median $($j.wall_frame.median_ms)ms, max $($j.wall_frame.max_ms)ms, no frames over50ms"

param([string]$City='NewYork',[double]$Seconds=90,[string]$BuildDirectory=(Join-Path (Split-Path $PSScriptRoot -Parent) 'WindowsBuild-Cities-Candidate'),[string]$ReportRoot='Saved/Validation/MajorCities-20261215',[int]$MinimumParts=2000,[string]$DiagnosticArguments='',[switch]$PriorityDiagnostic,[switch]$VisibleDiagnostic)
$ErrorActionPreference='Stop';$r=Split-Path $PSScriptRoot -Parent;$out=Join-Path $r ($ReportRoot+'/Flight-'+$City);New-Item -ItemType Directory -Path $out -Force | Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe';$log=Join-Path $out 'runtime.log';$start=[DateTime]::UtcNow
$offscreen=if($VisibleDiagnostic){''}else{'-RenderOffscreen'};$style=if($VisibleDiagnostic){'Normal'}else{'Hidden'}
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineCityBenchmark -FlightlineLiveFlightBenchmark -FlightlineLiveFlightSeconds=$Seconds -FlightlineStartCity=$City $offscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes $DiagnosticArguments -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle $style -PassThru
if($PriorityDiagnostic){$p.PriorityClass='AboveNormal'}
if(!$p.WaitForExit(240000)){Stop-Process -Id $p.Id -Force;throw 'Owned dense-city flight timed out'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'City flight failed'}
$src=Join-Path $BuildDirectory 'Flightline/Saved/Validation/unreal-live-flight-performance.json';if(!(Test-Path -LiteralPath $src) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw 'Stale city flight report'};Copy-Item -LiteralPath $src -Destination $out -Force
$j=Get-Content -LiteralPath $src -Raw|ConvertFrom-Json
if(!$j.solver_ready -or $j.distance_m -lt 5000 -or $j.scenery_game_thread_work.city_max_rendered_building_parts -lt $MinimumParts){throw 'No actual solver/city traversal evidence'}
Write-Output "$City actual flight $($j.distance_m)m, $($j.scenery_game_thread_work.city_max_rendered_building_parts) city parts, median $($j.wall_frame.median_ms)ms p95 $($j.wall_frame.p95_ms)ms max $($j.wall_frame.max_ms)ms"
if($j.hitches_over_50ms.Count -gt 0){throw "Dense city had $($j.hitches_over_50ms.Count) frames over50ms; inspect preserved report"}


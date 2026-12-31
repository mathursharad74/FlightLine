param([string]$Region='Boston',[string]$BuildDirectory=(Join-Path (Split-Path $PSScriptRoot -Parent) 'WindowsBuild-VR-Candidate'))
$ErrorActionPreference='Stop';$project=Split-Path $PSScriptRoot -Parent
$out=Join-Path $project "Saved/Validation/ReliefCoastAsphalt-20261215/Flight-$Region";New-Item -ItemType Directory -Path $out -Force | Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe';$log=Join-Path $out 'runtime.log';$start=[DateTime]::UtcNow
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineLiveFlightBenchmark -FlightlineLiveFlightSeconds=60 -FlightlineStartRegion=$Region -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force;throw 'Owned regional moving-flight timeout'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Regional moving flight failed'}
$src=Join-Path $BuildDirectory 'Flightline/Saved/Validation/unreal-live-flight-performance.json'
if((Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw 'Stale performance report'}
Copy-Item -LiteralPath $src -Destination $out -Force
$r=Get-Content -LiteralPath $src -Raw | ConvertFrom-Json
if(!$r.solver_ready -or $r.distance_m -lt 5000){throw 'No valid moving flight'}
Write-Output "Actual $Region flight $($r.distance_m)m, median $($r.wall_frame.median_ms)ms, p95 $($r.wall_frame.p95_ms)ms, max $($r.wall_frame.max_ms)ms"
exit 0

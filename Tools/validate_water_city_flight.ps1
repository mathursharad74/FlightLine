param([string]$Label='Baseline')
$ErrorActionPreference='Stop'
$out=Join-Path $PWD "Saved/Validation/WaterCity-20261215/$Label";[IO.Directory]::CreateDirectory($out)|Out-Null
$log=Join-Path $out 'runtime.log';$exe=Join-Path $PWD 'WindowsBuild-VR-Candidate/Flightline/Binaries/Win64/Flightline.exe';$started=[DateTime]::UtcNow
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineLiveFlightBenchmark -FlightlineLiveFlightSeconds=60 -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
$gpu=Join-Path $out 'gpu-samples.csv'
'utc,utilization_gpu,memory_used_mib,memory_total_mib,temperature_c,power_w,graphics_clock_mhz,pstate'|Set-Content $gpu
while(!$p.HasExited){
 if(([DateTime]::UtcNow-$started).TotalSeconds -gt 150){Stop-Process -Id $p.Id -Force;throw 'Owned downtown benchmark timed out'}
 $sample=& nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,clocks.gr,pstate --format=csv,noheader,nounits
 Add-Content $gpu (([DateTime]::UtcNow.ToString('o'))+','+$sample)
 Start-Sleep -Milliseconds 2000;$p.Refresh()
}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Downtown benchmark failed'}
$src=Join-Path $PWD 'WindowsBuild-VR-Candidate/Flightline/Saved/Validation/unreal-live-flight-performance.json'
if((Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $started){throw 'Stale performance report'}
Copy-Item -LiteralPath $src -Destination $out -Force
Write-Output "$Label downtown moving flight completed"
exit 0

$ErrorActionPreference='Stop';$r=Split-Path $PSScriptRoot -Parent;$b=Join-Path $r 'WindowsBuild-Density-Candidate';$out=Join-Path $r 'Saved/Validation/Density-20261216/Views';New-Item -ItemType Directory $out -Force|Out-Null
foreach($job in @(@{Name='Boston-Baseline';Id='Boston';Args='-FlightlineDensityLevel=0'},@{Name='Boston-AcceptedDensity';Id='Boston';Args='-FlightlineDensityLevel=2'},@{Name='NewYork-AcceptedDensity';Id='NewYork';Args='-FlightlineDensityLevel=1'})){
 $start=[DateTime]::UtcNow;$name=$job.Name;$log=Join-Path $out ($name+'.log');$exe=Join-Path $b 'Flightline/Binaries/Win64/Flightline.exe'
 $p=Start-Process -FilePath $exe -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineCityReview -FlightlineStartCity=$($job.Id) $($job.Args) -RenderOffscreen -unattended -Windowed -ResX=1600 -ResY=900 -ForceRes -abslog=`"$log`""
 if(!$p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force;throw 'Owned density review timed out'}
 $src=Join-Path $b 'Flightline/Saved/Validation/city-review.json';if(!(Test-Path $src) -or (Get-Item $src).LastWriteTimeUtc -lt $start){throw 'Missing fresh density capture'}
 Copy-Item $src (Join-Path $out ($name+'.json')) -Force;Copy-Item (Join-Path $b 'Flightline/Saved/Validation/city-review.png') (Join-Path $out ($name+'.png')) -Force
 $j=Get-Content $src -Raw|ConvertFrom-Json;if($j.rejected_tiles -ne 0 -or $j.pending_tiles -ne 0){throw 'Incomplete density view'}
 Write-Output "$name $($j.rendered_building_parts) parts, $($j.density_extra_parts) optional parts, density level $($j.density_level)"
}


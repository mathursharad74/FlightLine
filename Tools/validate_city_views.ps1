param([string[]]$Cities=@('Boston','NewYork','Burlington','Manchester','Hartford','Providence','Montreal','QuebecCity'))
$ErrorActionPreference='Stop'
$r=Split-Path $PSScriptRoot -Parent
$b=Join-Path $r 'WindowsBuild-Cities-Candidate'
$exe=Join-Path $b 'Flightline/Binaries/Win64/Flightline.exe'
$out=Join-Path $r 'Saved/Validation/MajorCities-20261215/Rendered'
New-Item -ItemType Directory -Path $out -Force|Out-Null
foreach($city in $Cities){
 $start=[DateTime]::UtcNow
 $log=Join-Path $out "$city.log"
 $p=Start-Process -FilePath $exe -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineCityReview -FlightlineStartCity=$city -RenderOffscreen -unattended -Windowed -ResX=1600 -ResY=900 -ForceRes -abslog=`"$log`""
 if(!$p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force;throw "$city timed out"}
 $src=Join-Path $b 'Flightline/Saved/Validation/city-review.json'
 if(!(Test-Path $src) -or (Get-Item $src).LastWriteTimeUtc -lt $start){throw "$city missing fresh report"}
 $j=Get-Content $src -Raw|ConvertFrom-Json
 Copy-Item $src (Join-Path $out "$city.json") -Force
 Copy-Item (Join-Path $b 'Flightline/Saved/Validation/city-review.png') (Join-Path $out "$city.png") -Force
 if($j.pending_tiles -ne 0 -or $j.rejected_tiles -ne 0 -or $j.catalogue_centers -lt 257 -or $j.rendered_building_parts -lt 50){throw "$city incomplete scenery"}
 Write-Output "$city $($j.rendered_building_parts) parts captured"
}

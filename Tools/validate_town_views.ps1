param([string]$Only='')
$ErrorActionPreference='Stop';$r=Split-Path $PSScriptRoot -Parent;$b=Join-Path $r 'WindowsBuild-Towns-Candidate';$out=Join-Path $r 'Saved/Validation/AllTowns-20261215/Rendered';New-Item -ItemType Directory -Path $out -Force|Out-Null;$exe=Join-Path $b 'Flightline/Binaries/Win64/Flightline.exe'
$cases=(Get-Content (Join-Path $r 'SourceAssets/RegionalTowns/acceptance-cases.json') -Raw|ConvertFrom-Json).cases
foreach($c in $cases){
 if($Only -and $c.label -ne $Only){continue}
 $start=[DateTime]::UtcNow;$log=Join-Path $out ($c.label+'.log');$id=$c.id
 $p=Start-Process -FilePath $exe -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineTownReview -FlightlineStartCity=$id -RenderOffscreen -unattended -Windowed -ResX=1600 -ResY=900 -ForceRes -abslog=`"$log`""
 if(!$p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force;throw 'Owned town review timed out'}
 $src=Join-Path $b 'Flightline/Saved/Validation/city-review.json';if(!(Test-Path $src) -or (Get-Item $src).LastWriteTimeUtc -lt $start){throw "Missing fresh town report $($c.label)"}
 $j=Get-Content $src -Raw|ConvertFrom-Json;Copy-Item $src (Join-Path $out ($c.label+'.json')) -Force;Copy-Item (Join-Path $b 'Flightline/Saved/Validation/city-review.png') (Join-Path $out ($c.label+'.png')) -Force
 if($j.catalogue_centers -ne 16095 -or $j.pending_tiles -ne 0 -or $j.rejected_tiles -ne 0 -or $j.rendered_building_parts -lt 50){throw "Incomplete town scene $($c.label)"}
 Write-Output "$($c.label) $($j.rendered_building_parts) mapped parts captured"
}

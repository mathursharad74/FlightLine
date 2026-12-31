$ErrorActionPreference='Stop'
$r=Split-Path $PSScriptRoot -Parent;$b=Join-Path $r 'WindowsBuild-Cities-Candidate';$out=Join-Path $r 'Saved/Validation/MajorCities-20261215/Menu'
New-Item -ItemType Directory -Path $out -Force|Out-Null
$start=[DateTime]::UtcNow;$exe=Join-Path $b 'Flightline/Binaries/Win64/Flightline.exe';$log=Join-Path $out 'runtime.log'
$p=Start-Process -FilePath $exe -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru -ArgumentList "-nohmd -FlightlineDesktop -FlightlineCityMenuValidation -RenderOffscreen -unattended -Windowed -ResX=1600 -ResY=900 -ForceRes -abslog=`"$log`""
if(!$p.WaitForExit(120000)){Stop-Process -Id $p.Id -Force;throw 'Menu test timed out'}
$src=Join-Path $b 'Flightline/Saved/Validation/city-menu.json'
if(!(Test-Path $src) -or (Get-Item $src).LastWriteTimeUtc -lt $start){throw 'No fresh menu evidence'}
Copy-Item $src $out -Force;Copy-Item (Join-Path $b 'Flightline/Saved/Validation/city-menu.png') $out -Force
$j=Get-Content $src -Raw|ConvertFrom-Json;if(!$j.passed){throw 'City menu safety failed'}
Write-Output 'City menu safety and real solver travel passed'

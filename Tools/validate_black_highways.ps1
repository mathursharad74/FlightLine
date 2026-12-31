param([string]$Scene='Washington',[string]$BuildDirectory='')
$ErrorActionPreference='Stop'
$r=Split-Path $PSScriptRoot -Parent
$b=if($BuildDirectory){$BuildDirectory}else{Join-Path $r 'WindowsBuild-VR-Candidate'}
$o=Join-Path $r 'Saved/Validation/BlackHighways-20261215'
$region=if($Scene -eq 'Stadium'){'Boston'}else{$Scene}
$extra=if($Scene -eq 'Stadium'){'-FlightlineLandmarkStadium'}else{''}
$p=Start-Process -FilePath (Join-Path $b 'Flightline/Binaries/Win64/Flightline.exe') -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineRegionalValidation -FlightlineHighwayValidation -FlightlineStartRegion=$region $extra -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$o/$Scene-runtime.log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(120000)){Stop-Process -Id $p.Id -Force;throw 'Owned label fixture timeout'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Label fixture failed'}
foreach($ext in @('png','json')){Copy-Item "$b/Flightline/Saved/Validation/region-$region.$ext" "$o/$Scene.$ext" -Force}
if(!(Select-String "$o/$Scene-runtime.log" -Pattern 'LANDMARK_LABELS loaded=' -Quiet)){throw 'Labels did not load'}
exit 0

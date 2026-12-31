param([string]$BuildDirectory=(Join-Path (Split-Path $PSScriptRoot -Parent) 'WindowsBuild-VR-Candidate'))
$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
$out=Join-Path $project 'Saved/Validation/Runways-20261215/Final'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe'
$start=[DateTime]::UtcNow
$log=Join-Path $out 'runtime.log'
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineRunwayLightValidation -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(110000)){Stop-Process -Id $p.Id -Force;throw 'Owned runway fixture timed out'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Runway fixture failed'}
foreach($name in @('runway-light-0.png','runway-light-1.png','runway-light-2.png','runway-light-3.png','unreal-runway-lighting.json')){
 $path=Join-Path $BuildDirectory ('Flightline/Saved/Validation/'+$name)
 if((Get-Item -LiteralPath $path).LastWriteTimeUtc -lt $start){throw "Stale fixture: $name"}
 Copy-Item -LiteralPath $path -Destination $out -Force
}
if(Select-String -LiteralPath $log -Pattern 'Fatal error:|Ensure condition failed:|Failed to compile Material' -Quiet){throw 'Runtime errors found'}
Write-Output 'Four fresh rendered views; visual review still required, desktop fixture does not prove headset comfort or every-airport coverage.'
exit 0

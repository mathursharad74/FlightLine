param([string]$BuildDirectory='')
$ErrorActionPreference='Stop'
$r=Split-Path $PSScriptRoot -Parent
if(!$BuildDirectory){$BuildDirectory=Join-Path $r 'WindowsBuild-VR-Candidate'}
$o=Join-Path $r 'Saved/Validation/ReliefCoastAsphalt-20261215/Rendered';New-Item -ItemType Directory -Path $o -Force | Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe';$start=[DateTime]::UtcNow
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineRegionalValidation -FlightlineSurfaceReview -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$o/runtime.log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(200000)){Stop-Process -Id $p.Id -Force;throw 'Owned bridge review timeout'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Bridge review failed'}
foreach($name in @('bridge-review-0.png','bridge-review-1.png','bridge-review-2.png','bridge-review-3.png','region-Boston.json')){$src=Join-Path $BuildDirectory ('Flightline/Saved/Validation/'+$name);if(!(Test-Path $src) -or (Get-Item $src).LastWriteTimeUtc -lt $start){throw "Missing fresh bridge evidence: $name"};Copy-Item -LiteralPath $src -Destination $o -Force}
if(Select-String "$o/runtime.log" -Pattern 'Fatal error:|Ensure condition failed:|Failed to compile Material' -Quiet){throw 'Bridge runtime/material failure'}
$j=Get-Content "$o/region-Boston.json" -Raw|ConvertFrom-Json;if($j.road_quads -lt 1000){throw 'Road generation did not publish'}
Write-Output 'Four packaged bridge/road views saved; visual inspection required.'
exit 0

param([string[]]$Regions=@('Boston','Greylock','Washington','Mansfield','Marcy','Catskills','Buffalo'),[string]$BuildDirectory=(Join-Path (Split-Path $PSScriptRoot -Parent) 'WindowsBuild-VR-Candidate'))
$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
$out=Join-Path $project 'Saved/Validation/ReliefCoastAsphalt-20261215/Rendered';New-Item -ItemType Directory -Path $out -Force | Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe'
foreach($region in $Regions){
 $start=[DateTime]::UtcNow;$log=Join-Path $out ($region+'-runtime.log')
 $p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineFreeFlight -FlightlineRegionalValidation -FlightlineStartRegion=$region -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
 if(!$p.WaitForExit(140000)){Stop-Process -Id $p.Id -Force;throw "Owned regional fixture timed out: $region"}
 $p.Refresh();if($p.ExitCode -ne 0){throw "Regional fixture failed: $region"}
 foreach($name in @("region-$region.png","region-$region.json")){
  $src=Join-Path $BuildDirectory ('Flightline/Saved/Validation/'+$name)
  if(!(Test-Path -LiteralPath $src) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw "No fresh evidence: $region $name"}
  Copy-Item -LiteralPath $src -Destination $out -Force
 }
 if(Select-String -LiteralPath $log -Pattern 'Fatal error:|Ensure condition failed:|Failed to compile Material' -Quiet){throw "Runtime/material problem: $region"}
 Write-Output "Fresh packaged $region capture; requires visual inspection."
}
exit 0

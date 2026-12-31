$ErrorActionPreference='Stop'
$exe=Join-Path $PWD 'WindowsBuild-VR-Candidate/Flightline/Binaries/Win64/Flightline.exe'
foreach($name in @('Off','HighSamples')){
 $out=Join-Path $PWD "Saved/Validation/CloudShimmer-20261214/$name";[IO.Directory]::CreateDirectory($out)|Out-Null
 $extra=if($name -eq 'Off'){'-FlightlineNoVolumetricClouds'}else{'-ExecCmds="r.VolumetricCloud.ViewRaySampleMaxCount 256,r.VolumetricCloud.SampleClampCount 128,r.VolumetricCloud.SampleMinCount 16,r.VolumetricCloud.DistanceToSampleMaxCount 2"'}
 $log=Join-Path $out 'runtime.log';$start=[DateTime]::UtcNow
 $p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineCapture -FlightlineHUDStability -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes $extra -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
 if(!$p.WaitForExit(90000)){Stop-Process -Id $p.Id -Force;throw 'Owned cloud test timed out'}
 $p.Refresh();if($p.ExitCode -ne 0){throw 'Cloud test renderer failed'}
 foreach($n in @('paused-repeat-0.png','paused-repeat-1.png','paused-repeat-2.png','unreal-capture-stability.json')){
  $src=Join-Path $PWD "WindowsBuild-VR-Candidate/Flightline/Saved/Validation/$n"
  if((Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw 'Stale cloud artifact'}
  Copy-Item -LiteralPath $src -Destination $out -Force
 }
 Write-Output "$name cloud captures complete"
}

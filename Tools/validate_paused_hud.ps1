$ErrorActionPreference='Stop'
$exe=Join-Path $PWD 'WindowsBuild-VR-Candidate/Flightline/Binaries/Win64/Flightline.exe'
$saved=Join-Path $PWD 'WindowsBuild-VR-Candidate/Flightline/Saved/Validation'
foreach($mode in @(4,2,1)){
 $out=Join-Path $PWD "Saved/Validation/PausedHUD/AA-$mode"
 [IO.Directory]::CreateDirectory($out)|Out-Null
 $log=Join-Path $out 'runtime.log'
 $args="-nohmd -FlightlineDesktop -FlightlineCapture -FlightlineHUDStability -FlightlineHUDCompareAA -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -ExecCmds=`"r.AntiAliasingMethod $mode`" -abslog=`"$log`""
 $start=[DateTime]::UtcNow
 $p=Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
 if(!$p.WaitForExit(90000)){Stop-Process -Id $p.Id -Force;throw 'Owned test timed out'}
 $p.Refresh();if($p.ExitCode -ne 0){throw 'Renderer failed'}
 foreach($file in @('paused-repeat-0.png','paused-repeat-1.png','paused-repeat-2.png','unreal-capture-stability.json')){
  $src=Join-Path $saved $file
  if((Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw 'Stale screenshot'}
  Copy-Item -LiteralPath $src -Destination $out -Force
 }
 Write-Output "AA mode $mode rendered and captured"
}

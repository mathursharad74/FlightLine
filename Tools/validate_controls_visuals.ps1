$ErrorActionPreference='Stop'
$exe=Join-Path $PWD 'WindowsBuild-VR-Candidate/Flightline/Binaries/Win64/Flightline.exe'
$out=Join-Path $PWD 'Saved/Validation/ControlsVisuals-20261214/Rendered';[IO.Directory]::CreateDirectory($out)|Out-Null
$log=Join-Path $out 'runtime.log';$start=[DateTime]::UtcNow
$p=Start-Process -FilePath $exe -ArgumentList "-nohmd -FlightlineDesktop -FlightlineCapture -FlightlineControlCapture -RenderOffscreen -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`"" -WorkingDirectory $env:TEMP -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(120000)){Stop-Process -Id $p.Id -Force;throw 'Owned control capture timed out'}
$p.Refresh();if($p.ExitCode -ne 0){throw 'Control capture renderer failed'}
$names=@('left-neutral','left-right-roll','right-right-roll','left-left-roll','right-left-roll','stick-neutral','stick-aft-right','stick-forward-left')|ForEach-Object{"controls-$_.png"}
foreach($name in @($names)+@('unreal-control-visuals.json')){
 $src=Join-Path $PWD "WindowsBuild-VR-Candidate/Flightline/Saved/Validation/$name"
 if(!(Test-Path -LiteralPath $src) -or (Get-Item -LiteralPath $src).LastWriteTimeUtc -lt $start){throw "Missing fresh control view: $name"}
 Copy-Item -LiteralPath $src -Destination $out -Force
}
Write-Output 'Eight fresh control visual captures saved; visual review required'

exit 0

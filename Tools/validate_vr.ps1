param([string]$BuildDirectory,[string]$ResultDirectory,[ValidateRange(15,3600)][int]$Seconds=60,[switch]$ExpectNoHeadset,[string]$ExtraArguments="",[switch]$RequireFocusedPerformance)
$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
if(!$BuildDirectory){$BuildDirectory=Join-Path $project 'WindowsBuild-VR-Candidate'}
$BuildDirectory=(Resolve-Path -LiteralPath $BuildDirectory).Path
if(!$ResultDirectory){$ResultDirectory=Join-Path $project ('Saved/Validation/VR-'+(Get-Date -Format yyyyMMdd-HHmmss))}
[IO.Directory]::CreateDirectory($ResultDirectory)|Out-Null
$exe=Join-Path $BuildDirectory 'Flightline/Binaries/Win64/Flightline.exe'
$saved=Join-Path $BuildDirectory 'Flightline/Saved/Validation'
if(!(Test-Path -LiteralPath $exe)){throw 'VR game binary missing'}
if(@(Get-Process Flightline -ErrorAction SilentlyContinue | Where-Object {$_.Path -and $_.Path.StartsWith($BuildDirectory+'\',[StringComparison]::OrdinalIgnoreCase)}).Count){throw 'Exit the existing test instance before running another'}
$log=Join-Path $ResultDirectory 'vr-runtime.log'
$args="-vr -FlightlineVRPanelValidation -FlightlineVRValidationSeconds=$Seconds -unattended -Windowed -ResX=1920 -ResY=1080 -ForceRes -abslog=`"$log`""
if($ExpectNoHeadset){$args+=' -nohmd -RenderOffscreen'}
if($ExtraArguments){$args+=' '+$ExtraArguments}
$start=[DateTime]::UtcNow
# A visible window is intentional: the user is testing the real headset/joystick.
$style=if($ExpectNoHeadset){'Hidden'}else{'Normal'}
$process=Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $env:TEMP -WindowStyle $style -PassThru
if(!$process.WaitForExit(1000*($Seconds+90))){Stop-Process -Id $process.Id -Force;throw 'Owned VR test timed out'}
$process.Refresh()
foreach($file in @('unreal-vr-session.json','vr-menu-panel.png','vr-desktop-mirror.png')){
 $path=Join-Path $saved $file
 if(!(Test-Path -LiteralPath $path) -or (Get-Item -LiteralPath $path).LastWriteTimeUtc -lt $start){throw "Missing fresh VR artifact $file, exit $($process.ExitCode)"}
 Copy-Item -LiteralPath $path -Destination $ResultDirectory -Force
}
$report=Get-Content -LiteralPath (Join-Path $ResultDirectory 'unreal-vr-session.json') -Raw | ConvertFrom-Json
if($process.ExitCode -ne 0 -or !$report.panel_pixels_saved){throw 'VR renderer/panel diagnostic failed'}
if($ExpectNoHeadset){if(!$report.no_headset_fallback_safe){throw 'No-headset fallback failed'}}
elseif($report.stereo_frames -le 0 -or $report.tracked_frames -le 0){throw 'No real tracked stereo session observed; this is not a physical-headset pass'}
if($RequireFocusedPerformance -and ($report.focused_wall_frame.samples -lt 100 -or ($report.PSObject.Properties.Name -contains "focused_unpaused_samples" -and $report.focused_unpaused_samples -lt 100) -or $report.paused -or !$report.tracked_focus_ready)){throw 'No focused moving-flight timing qualification; preserve artifacts and repeat with active wearer/focus'}
[PSCustomObject]@{executable=$exe;sha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash;seconds=$Seconds;exit_code=$process.ExitCode;expected_no_headset=[bool]$ExpectNoHeadset;native_stereo_observed=($report.stereo_frames -gt 0);physical_certification=$false;note='Requires wearer/USB/comfort/performance review; a session observation is not full VR acceptance.'} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $ResultDirectory 'manifest.json') -Encoding utf8
$report | ConvertTo-Json

exit 0

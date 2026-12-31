param([switch]$AuditOnly)
$ErrorActionPreference='Stop'
$administrator=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if(!$AuditOnly -and !$administrator){throw 'Windows administrator approval is required to install the prepared application-specific network block rules.'}
$root=(Resolve-Path -LiteralPath (Split-Path $PSScriptRoot -Parent)).Path
$group='Flightline Offline - Application Blocks'
$engine='C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64'
$programs=@()
$roots=@(Get-ChildItem -LiteralPath $root -Directory|Where-Object {$_.Name -like 'WindowsBuild*'}|ForEach-Object FullName)
$roots+=Join-Path $root 'Saved/StagedBuilds/Windows'
foreach($build in $roots){
 $outer=Join-Path $build 'Flightline.exe';if(Test-Path -LiteralPath $outer){$programs+=$outer}
 $bin=Join-Path $build 'Flightline/Binaries/Win64'
 if(Test-Path -LiteralPath $bin){$programs+=Get-ChildItem -LiteralPath $bin -File -Filter 'Flightline*.exe'|ForEach-Object FullName}
 $solver=Join-Path $build 'Flightline/FdmRuntime'
 if(Test-Path -LiteralPath $solver){$programs+=Get-ChildItem -LiteralPath $solver -File -Filter 'python.exe' -Recurse|ForEach-Object FullName}
}
$bin=Join-Path $root 'Binaries/Win64';if(Test-Path -LiteralPath $bin){$programs+=Get-ChildItem -LiteralPath $bin -File -Filter 'Flightline*.exe'|ForEach-Object FullName}
foreach($name in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','UnrealTraceServer.exe','UnrealInsights.exe','CrashReportClient.exe','CrashReportClientEditor.exe','UnrealCEFSubProcess.exe','zenserver.exe')){ $p=Join-Path $engine $name;if(Test-Path -LiteralPath $p){$programs+=$p} }
$programs+=Get-ChildItem -LiteralPath $engine -File -Filter 'UnrealEditor*.exe'|ForEach-Object FullName
$programs=@($programs|Sort-Object -Unique)
# Exclude loopback precisely; never create a blanket block that could break solver/Link IPC.
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$ranges=@(& $python -c "import ipaddress; print('\n'.join(str(n) for v,excluded in [('0.0.0.0/0','127.0.0.0/8'),('::/0','::1/128')] for n in ipaddress.ip_network(v).address_exclude(ipaddress.ip_network(excluded))))")
if($LASTEXITCODE -ne 0 -or $ranges.Count -lt 100){throw 'Non-loopback address partition failed'}
$records=@()
foreach($program in $programs){
 $hasher=[Security.Cryptography.SHA256]::Create();$identity=([BitConverter]::ToString($hasher.ComputeHash([Text.Encoding]::UTF8.GetBytes($program.ToLowerInvariant())))).Replace('-','').Substring(0,16);$hasher.Dispose()
 foreach($direction in @('Inbound','Outbound')){
  $name="Flightline-Offline-$identity-$direction"
  $rule=Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue
  if(!$AuditOnly){
   if(!$rule){$rule=New-NetFirewallRule -Name $name -DisplayName ("Offline: "+[IO.Path]::GetFileName($program)+" ($direction)") -Group $group -Program $program -Direction $direction -Action Block -Enabled True -Profile Any -RemoteAddress $ranges -PolicyStore PersistentStore -ErrorAction Stop}
   else {Set-NetFirewallRule -Name $name -Action Block -Enabled True -Profile Any -ErrorAction Stop|Out-Null;Get-NetFirewallRule -Name $name|Get-NetFirewallAddressFilter|Set-NetFirewallAddressFilter -RemoteAddress $ranges -ErrorAction Stop|Out-Null}
  }
  $records+=@{program=$program;direction=$direction;rule=$name;installed=[bool]$rule;scope='All non-loopback IPv4/IPv6; localhost excluded'}
 }
}
$out=Join-Path $root 'Saved/Validation/Offline';New-Item -ItemType Directory -Path $out -Force|Out-Null
@{group=$group;program_count=$programs.Count;rules=$records;address_ranges=$ranges;changed_global_firewall_notifications=$false}|ConvertTo-Json -Depth 7|Set-Content -LiteralPath (Join-Path $out 'firewall-policy.json') -Encoding UTF8
Write-Output "Offline application rules: $($programs.Count) programs, $($records.Count) directional blocks. Loopback retained."

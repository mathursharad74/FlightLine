# Requires Windows administrator consent. Opens only the explicitly requested LAN file service.
$ErrorActionPreference='Stop'
if(-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Administrator approval is required for this single scoped LAN firewall rule'}
$project=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$program=(Resolve-Path -LiteralPath (Join-Path $project 'WindowsBuild-Cloud/Flightline/FdmRuntime/python/python.exe')).Path
$ruleName='Flightline-LAN-Content-8766'
$address=Get-NetIPAddress -AddressFamily IPv4 -IPAddress '192.168.1.5' -ErrorAction Stop
if($address.PrefixLength -ne 24 -or $address.InterfaceAlias -ne 'Wi-Fi'){throw 'LAN address/subnet changed; review the rule before enabling access'}
$existing=Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
if($existing){
 $port=$existing|Get-NetFirewallPortFilter
 $scope=$existing|Get-NetFirewallAddressFilter
 $application=$existing|Get-NetFirewallApplicationFilter
 if($port.Protocol -ne 'TCP' -or $port.LocalPort -ne '8766' -or $scope.LocalAddress -notcontains '192.168.1.5' -or $scope.RemoteAddress -notcontains '192.168.1.0/255.255.255.0' -and $scope.RemoteAddress -notcontains '192.168.1.0/24' -or $application.Program -ne $program){throw 'Existing named rule differs; no broad replacement performed'}
 $existing|Enable-NetFirewallRule
}else{
 New-NetFirewallRule -Name $ruleName -DisplayName 'Flightline LAN content (local subnet only)' -Description 'Read-only installer/scenery TCP8766, bound to192.168.1.5, only192.168.1.0/24. No game inbound access or WAN publishing.' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8766 -LocalAddress '192.168.1.5' -RemoteAddress '192.168.1.0/24' -InterfaceAlias 'Wi-Fi' -Program $program -Profile Any | Out-Null
}
$verified=Get-NetFirewallRule -Name $ruleName -ErrorAction Stop
if(-not $verified -or $verified.Enabled -ne 'True'){throw 'Firewall rule was not enabled; no success record written'}
$evidence=Join-Path $project 'Saved/LANServer/firewall-status.json'
[ordered]@{rule=$ruleName;local_address='192.168.1.5';port=8766;remote_subnet='192.168.1.0/24';program=$program;profile_unchanged=$true;enabled=$true;recorded_utc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json|Set-Content -LiteralPath $evidence -Encoding utf8

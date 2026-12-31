# Creates only dedicated authenticated shares and narrowly scoped LAN rules.
$ErrorActionPreference='Stop'
$project=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $project 'Saved/DevelopmentStorage/sharing-status.json'
try {
 if(-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Windows administrator consent is required for SMB shares and firewall rules'}
 if($env:COMPUTERNAME -ine 'Bose-Lenovo-Tst'){throw 'This reviewed script is only for the storage host'}
 $account='Bose-Lenovo-Tst\Bose'
 $sid=([Security.Principal.NTAccount]$account).Translate([Security.Principal.SecurityIdentifier])
 $root='C:\Users\Bose\Documents\Codex\FlightlineShared'
 $marker=Get-Content -LiteralPath (Join-Path $root 'host-storage-id.json') -Raw | ConvertFrom-Json
 if($marker.id -ne 'Flightline-Development-Backup-v1' -or $marker.project -ne $project){throw 'Storage ownership marker mismatch'}
 $address=Get-NetIPAddress -AddressFamily IPv4 -IPAddress '192.168.1.5' -ErrorAction Stop
 if($address.PrefixLength -ne 24 -or $address.InterfaceAlias -ne 'Wi-Fi'){throw 'LAN address changed; review settings before activation'}
 if(-not (Get-SmbServerConfiguration).EnableSMB2Protocol){throw 'SMB2/3 is not available; SMB1 will not be enabled'}
 $acl=New-Object Security.AccessControl.DirectorySecurity
 $acl.SetAccessRuleProtection($true,$false);$acl.SetOwner($sid)
 foreach($identity in @($sid.Value,'S-1-5-18','S-1-5-32-544')){
  $entry=New-Object Security.AccessControl.FileSystemAccessRule([Security.Principal.SecurityIdentifier]$identity,'FullControl','ContainerInherit,ObjectInherit','None','Allow')
  $acl.AddAccessRule($entry)
 }
 Set-Acl -LiteralPath $root -AclObject $acl
 $definitions=@(
  @{Name='FlightlineSource';Path=(Join-Path $root 'SourceSeed');Right='Read'},
  @{Name='FlightlineBackups';Path=(Join-Path $root 'Backups');Right='Change'},
  @{Name='FlightlineAssets';Path=(Join-Path $project 'SourceAssets');Right='Read'}
 )
 # Validate all name collisions before creating any share.
 foreach($definition in $definitions){
  if(-not (Test-Path -LiteralPath $definition.Path -PathType Container)){throw 'Prepared folder is missing'}
  $existing=Get-SmbShare -Name $definition.Name -ErrorAction SilentlyContinue
  if($existing){
   $access=@(Get-SmbShareAccess -Name $definition.Name)
   if($existing.Path -ne $definition.Path -or -not $existing.EncryptData -or $access.Count -ne 1 -or $access[0].AccountName -ine $account -or $access[0].AccessRight -ne $definition.Right -or $access[0].AccessControlType -ne 'Allow'){throw ('Existing share differs; no replacement performed: '+$definition.Name)}
  }
 }
 foreach($definition in $definitions){
  if(-not (Get-SmbShare -Name $definition.Name -ErrorAction SilentlyContinue)){
   $args=@{Name=$definition.Name;Path=$definition.Path;EncryptData=$true;FolderEnumerationMode='AccessBased';CachingMode='None';Description='Flightline dedicated authenticated development storage';ErrorAction='Stop'}
   if($definition.Right -eq 'Read'){$args.ReadAccess=$account}else{$args.ChangeAccess=$account}
   New-SmbShare @args|Out-Null
  }
 }
 $name='Flightline-Development-SMB-445'
 $existing=Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue
 if($existing){
  $port=$existing|Get-NetFirewallPortFilter;$scope=$existing|Get-NetFirewallAddressFilter;$app=$existing|Get-NetFirewallApplicationFilter;$iface=$existing|Get-NetFirewallInterfaceFilter
  if($existing.Direction -ne 'Inbound' -or $existing.Action -ne 'Allow' -or $port.Protocol -ne 'TCP' -or $port.LocalPort -ne '445' -or $scope.LocalAddress -notcontains '192.168.1.5' -or ($scope.RemoteAddress -notcontains '192.168.1.0/24' -and $scope.RemoteAddress -notcontains '192.168.1.0/255.255.255.0') -or $app.Program -ne 'System' -or $iface.InterfaceAlias -notcontains 'Wi-Fi'){throw 'Existing named firewall rule differs; no broad replacement performed'}
  $existing|Enable-NetFirewallRule
 }else{
  New-NetFirewallRule -Name $name -DisplayName 'Flightline authenticated LAN storage' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 445 -LocalAddress '192.168.1.5' -RemoteAddress '192.168.1.0/24' -InterfaceAlias 'Wi-Fi' -Program System -Profile Any -ErrorAction Stop|Out-Null
 }
 # Activate the previously authorized, separately scoped scenery HTTP rule too.
 & (Join-Path $project 'Tools/CloudScenery/Allow-LAN-Server.ps1')
 $verified=@()
 foreach($definition in $definitions){
  $share=Get-SmbShare -Name $definition.Name -ErrorAction Stop;$access=@(Get-SmbShareAccess -Name $definition.Name -ErrorAction Stop)
  if(-not $share.EncryptData -or $share.Path -ne $definition.Path -or $access.Count -ne 1 -or $access[0].AccountName -ine $account -or $access[0].AccessRight -ne $definition.Right){throw 'Share readback did not match the intended account/rights'}
  $verified+=@{name=$share.Name;path=$share.Path;account=$access[0].AccountName;right=[string]$access[0].AccessRight;encrypted=[bool]$share.EncryptData}
 }
 if((Get-NetFirewallRule -Name $name -ErrorAction Stop).Enabled -ne 'True'){throw 'SMB firewall rule is not enabled'}
 [ordered]@{enabled=$true;shares=$verified;firewall_rule=$name;local_address='192.168.1.5';remote_subnet='192.168.1.0/24';network_profile_unchanged=$true;other_pc_tested=$false;time=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $evidence -Encoding utf8
} catch {
 [ordered]@{enabled=$false;status='ACTIVATION_FAILED_OR_ADMIN_REQUIRED';error=$_.Exception.Message;time=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json|Set-Content -LiteralPath $evidence -Encoding utf8
 throw
}

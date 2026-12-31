$ErrorActionPreference='Stop'
$shell=Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
$installer=Join-Path $PSScriptRoot 'install_offline_admin.ps1'
$p=Start-Process -FilePath $shell -Verb RunAs -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$installer+'"')) -PassThru -ErrorAction Stop
$p.WaitForExit()
if($p.ExitCode -ne 0){throw 'Offline rule installation did not complete; see Saved/Validation/Offline/admin-result.json'}

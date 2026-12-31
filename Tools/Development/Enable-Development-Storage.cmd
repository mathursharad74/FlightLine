@echo off
set "FLIGHTLINE_STORAGE_SCRIPT=%~dp0Enable-Development-Storage.ps1"
set "FLIGHTLINE_ADMIN_CONFIG=%~dp0admin-shell.json"
powershell.exe -NoProfile -Command "$core=(Get-Content -LiteralPath $env:FLIGHTLINE_ADMIN_CONFIG -Raw | ConvertFrom-Json).executable; if(-not (Test-Path -LiteralPath $core)){throw 'Configured PowerShell 7 runtime is missing; ask Codex to refresh admin-shell.json'}; $process=Start-Process -FilePath $core -Verb RunAs -ArgumentList @('-NoProfile','-File',([char]34+$env:FLIGHTLINE_STORAGE_SCRIPT+[char]34)) -WindowStyle Hidden -Wait -PassThru; exit $process.ExitCode"
if errorlevel 1 pause

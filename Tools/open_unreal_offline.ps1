$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Split-Path $PSScriptRoot -Parent)).Path
$project=Join-Path $root 'Flightline.uproject'
Start-Process -FilePath 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList @(('"'+$project+'"'),'-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-NoLiveCoding') -WindowStyle Normal

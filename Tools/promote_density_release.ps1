$ErrorActionPreference='Stop'
$r=(Resolve-Path -LiteralPath (Split-Path $PSScriptRoot -Parent)).Path
if(!(Get-Content (Join-Path $r 'Saved/Validation/Density-20261216/release.json') -Raw|ConvertFrom-Json).passed){throw 'Density acceptance missing'}
$current=Join-Path $r 'WindowsBuild-VR-Candidate'
$candidate=Join-Path $r 'WindowsBuild-Density-Candidate'
$rollback=Join-Path $r 'WindowsBuild-VR-Previous-Density-20261216'
$release=Get-Content (Join-Path $r 'Saved/Validation/Density-20261216/release.json') -Raw|ConvertFrom-Json
if((Get-FileHash -LiteralPath (Join-Path $current 'Flightline/Binaries/Win64/Flightline.exe') -Algorithm SHA256).Hash -ne $release.previous_build_sha256){throw 'Current canonical changed since density baseline'}
if((Get-FileHash -LiteralPath (Join-Path $candidate 'Flightline/Binaries/Win64/Flightline.exe') -Algorithm SHA256).Hash -ne $release.build_sha256){throw 'Candidate differs from accepted binary'}
foreach($p in @($current,$candidate,$rollback)){
 $full=[IO.Path]::GetFullPath($p)
 if(!$full.StartsWith($r+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw "Outside project: $full"}
 if(Test-Path -LiteralPath $p){if((Get-Item -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Reparse path: $p"}}
}
if(Test-Path -LiteralPath $rollback){throw 'Rollback already exists; will not replace it'}
$running=@(Get-Process -Name 'Flightline','Flightline-Win64-Development' -ErrorAction SilentlyContinue)
if($running.Count){throw 'Close active simulator before promotion'}
Copy-Item -LiteralPath (Join-Path $current 'UNLIMITED-FUEL.md') -Destination (Join-Path $candidate 'UNLIMITED-FUEL.md') -Force
$preferences=@('Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini')
$hashes=@{}
foreach($rel in $preferences){
 $source=Join-Path $current ('Flightline/Saved/'+$rel);$dest=Join-Path $candidate ('Flightline/Saved/'+$rel)
 if(!(Test-Path -LiteralPath $source)){throw "Missing preserved preference: $rel"}
 $hashes[$rel]=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
 New-Item -ItemType Directory -Path (Split-Path $dest -Parent) -Force | Out-Null
 Copy-Item -LiteralPath $source -Destination $dest -Force
 if((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -ne $hashes[$rel]){throw 'Preference copy mismatch'}
}
Move-Item -LiteralPath $current -Destination $rollback
try{Move-Item -LiteralPath $candidate -Destination $current}catch{Move-Item -LiteralPath $rollback -Destination $current;throw}
foreach($rel in $preferences){if((Get-FileHash -LiteralPath (Join-Path $current ('Flightline/Saved/'+$rel)) -Algorithm SHA256).Hash -ne $hashes[$rel]){throw 'Promoted preference mismatch'}}
$hashes | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $r 'Saved/Validation/Density-20261216/preserved-settings.json') -Encoding utf8
Write-Output 'Promoted tested package; rollback and preferences preserved; game remains closed.'




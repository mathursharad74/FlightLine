$ErrorActionPreference='Stop';$r=(Resolve-Path (Split-Path $PSScriptRoot -Parent)).Path;$b=Join-Path $r 'WindowsBuild-Towns-Candidate'
$src=Join-Path $r 'Binaries/Win64/Flightline.exe';$dst=Join-Path $b 'Flightline/Binaries/Win64/Flightline.exe'
if(!(Test-Path $dst)){throw 'Initial cooked Windows package is missing'}
$full=[IO.Path]::GetFullPath($b);if(!$full.StartsWith($r+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'Candidate outside project'}
if((Get-Item $b).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Candidate is reparse path'}
Copy-Item -LiteralPath $src -Destination $dst -Force
$pdb=Join-Path $r 'Binaries/Win64/Flightline.pdb';if(Test-Path $pdb){Copy-Item -LiteralPath $pdb -Destination (Join-Path $b 'Flightline/Binaries/Win64/Flightline.pdb') -Force}
$loose=@('FdmRuntime/geography.py','SceneryRuntime/RegionalCities/index.json','SceneryRuntime/RegionalCities/settlement-start-overrides.json','SceneryRuntime/RegionalCities/Ground/visuals-index.json')
foreach($rel in $loose){Copy-Item -LiteralPath (Join-Path $r $rel) -Destination (Join-Path $b ('Flightline/'+$rel)) -Force;if((Get-FileHash (Join-Path $r $rel)).Hash -ne (Get-FileHash (Join-Path $b ('Flightline/'+$rel))).Hash){throw 'Loose patch hash mismatch'}}
foreach($name in @('TOWNS.md','CREDITS.txt','REGIONAL-CITIES.md')){Copy-Item -LiteralPath (Join-Path $r $name) -Destination $b -Force}
$expected=(Get-FileHash $src).Hash;if((Get-FileHash $dst).Hash -ne $expected){throw 'Executable patch mismatch'}
[ordered]@{scope='Fresh compiled monolithic Development game executable plus loose geodesy/catalogue update applied to unchanged cooked art; native tests and actual packaged acceptance required';exe_sha256=$expected;baseline_cook_log='Saved/towns-package.log';final_game_build_log='Saved/towns-game-acceptance.log';recooked_art=$false}|ConvertTo-Json|Set-Content (Join-Path $r 'Saved/Validation/AllTowns-20261215/binary-update.json') -Encoding utf8
$preferences=@('Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini')
foreach($rel in $preferences){$from=Join-Path $r ('WindowsBuild-VR-Candidate/Flightline/Saved/'+$rel);$to=Join-Path $b ('Flightline/Saved/'+$rel);New-Item -ItemType Directory (Split-Path $to -Parent) -Force|Out-Null;Copy-Item -LiteralPath $from -Destination $to -Force}
Write-Output 'Cooked candidate updated; source/candidate executable and loose-data hashes match'


param([string]$Profile='SceneryProfiles/northeast-great-lakes.json')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath (Split-Path $PSScriptRoot -Parent)).Path
$cfg=Get-Content -LiteralPath (Join-Path $root $Profile) -Raw|ConvertFrom-Json
$work=Join-Path $root $cfg.staging_directory
$out=Join-Path $root $cfg.validation_directory
$auto=Get-Content -LiteralPath (Join-Path $out 'automated-results.json') -Raw|ConvertFrom-Json
$review=Get-Content -LiteralPath (Join-Path $out 'visual-review.json') -Raw|ConvertFrom-Json
$baseline=Get-Content -LiteralPath (Join-Path $work 'baseline.json') -Raw|ConvertFrom-Json
if(!$auto.passed -or !$review.passed){throw 'Automated and actual rendered visual acceptance must pass first'}
foreach($case in @('Baseline-Boston')+@($auto.flights|ForEach-Object {'Flight-'+$_.city})){
 $fixture=Get-Content -LiteralPath (Join-Path $out ($case+'/joystick-fixture.json')) -Raw|ConvertFrom-Json
 if(!$fixture.restored){throw "Benchmark calibration not restored: $case"}
 $inputChange=Join-Path $out ($case+'/input-change.json')
 if((Test-Path -LiteralPath $inputChange) -and !(Get-Content -LiteralPath $inputChange -Raw|ConvertFrom-Json).resolved){throw "Unresolved benchmark input change: $case"}
}
if($auto.build_sha256 -ne $review.build_sha256 -or $auto.manifest_sha256 -ne $review.manifest_sha256){throw 'Review identities do not match tested package/data'}
foreach($view in $auto.views){
 $match=@($review.views|Where-Object {$_.case -eq $view.case -and $_.image_sha256 -eq $view.image_sha256 -and $_.report_sha256 -eq $view.report_sha256})
 if($match.Count -ne 1){throw "Missing actual visual review: $($view.case)"}
 if((Get-FileHash -LiteralPath (Join-Path $out ($view.case+'/view.png')) -Algorithm SHA256).Hash -ne $view.image_sha256){throw 'Reviewed image changed'}
}
$current=Join-Path $root $cfg.canonical_build;$candidate=Join-Path $root $cfg.candidate_build;$rollback=Join-Path $root $cfg.rollback_build
foreach($path in @($current,$candidate,$rollback)){
 $full=[IO.Path]::GetFullPath($path)
 if(!$full.StartsWith($root+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw "Move target outside project: $full"}
 if((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "Move target is a junction/link: $path"}
}
if($current -eq $candidate -or $current -eq $rollback -or $candidate -eq $rollback){throw 'Release paths must differ'}
if(Test-Path -LiteralPath $rollback){throw 'Rollback already exists; it will not be overwritten'}
if((Get-FileHash -LiteralPath (Join-Path $current 'Flightline/Binaries/Win64/Flightline.exe') -Algorithm SHA256).Hash -ne $baseline.build_sha256){throw 'Playable baseline changed'}
if((Get-FileHash -LiteralPath (Join-Path $candidate 'Flightline/Binaries/Win64/Flightline.exe') -Algorithm SHA256).Hash -ne $auto.build_sha256){throw 'Candidate executable differs from acceptance'}
if((Get-FileHash -LiteralPath (Join-Path $work 'runtime-manifest.json') -Algorithm SHA256).Hash -ne $auto.manifest_sha256){throw 'Runtime manifest changed'}
foreach($p in @(Get-Process -Name Flightline,Flightline-Win64-Development -ErrorAction SilentlyContinue)){
 if(!$p.Path -or $p.Path.StartsWith($root,[StringComparison]::OrdinalIgnoreCase)){throw 'Close the active project simulator before promotion'}
}
$preferences=@{}
foreach($rel in @('Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini')){
 $src=Join-Path $current ('Flightline/Saved/'+$rel);$dst=Join-Path $candidate ('Flightline/Saved/'+$rel)
 New-Item -ItemType Directory -Path (Split-Path $dst -Parent) -Force|Out-Null
 Copy-Item -LiteralPath $src -Destination $dst -Force
 $preferences[$rel]=(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash
 if((Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash -ne $preferences[$rel]){throw 'Preference preservation failed'}
}
$release=@{passed=$true;build_sha256=$auto.build_sha256;previous_build_sha256=$baseline.build_sha256;manifest_sha256=$auto.manifest_sha256;preserved_preferences=$preferences;rollback=$cfg.rollback_build;physical_headset_tested=$false;scope='Regional scenery and airport desktop acceptance; no new physical Quest qualification';promoted_utc=[DateTime]::UtcNow.ToString('o')}
Move-Item -LiteralPath $current -Destination $rollback
try {Move-Item -LiteralPath $candidate -Destination $current} catch {Move-Item -LiteralPath $rollback -Destination $current;throw}
$release|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $out 'release.json') -Encoding UTF8
$release|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $work 'promoted.json') -Encoding UTF8
Write-Output "Promoted tested scenery package. Rollback: $rollback"

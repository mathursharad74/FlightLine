$ErrorActionPreference='Stop';$r=Split-Path $PSScriptRoot -Parent;$build=Join-Path $r 'WindowsBuild-Towns-Candidate';$report='Saved/Validation/AllTowns-20261215'
$cases=(Get-Content (Join-Path $r 'SourceAssets/RegionalTowns/acceptance-cases.json') -Raw|ConvertFrom-Json).cases
$far=($cases|Where-Object label -eq 'QC-Kangiqsujuaq').id
foreach($job in @(@{City='NewYork';Seconds=90;Minimum=2000},@{City='Montreal';Seconds=90;Minimum=2000},@{City='Boston';Seconds=60;Minimum=2000},@{City=[string]$far;Seconds=60;Minimum=50})){
 & (Join-Path $PSScriptRoot 'validate_city_flight.ps1') -City $job.City -Seconds $job.Seconds -BuildDirectory $build -ReportRoot $report -MinimumParts $job.Minimum
}

